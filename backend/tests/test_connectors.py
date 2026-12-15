"""Bitrix24 connector against recorded fixtures: no network, no credentials."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import httpx
import pytest

from backend.connectors.base import ConnectorError, PushInProgressError, TaskPayload
from backend.connectors.bitrix24 import Bitrix24
from backend.connectors.service import push_record
from backend.database import ActionItem, Organization, User
from backend.database.models import ExternalLink

HOOK = "https://b24.example/rest/1/secret/"


def _client(replies, calls):
    queue = iter(replies)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.url.path.rsplit("/", 1)[-1].removesuffix(".json"), json.loads(request.content)))
        return next(queue)

    return Bitrix24(HOOK, transport=httpx.MockTransport(handler), sleep=lambda _s: None)


def _ok(result):
    return httpx.Response(200, json={"result": result})


ADDED = _ok({"task": {"id": "77"}})
USER = _ok([{"ID": "5"}])
ADDED2 = _ok({"task": {"id": "78"}})


@pytest.fixture
def record(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    user = User(org_id=org.id, email="a@acme.kz", full_name="Aigerim", role="employee")
    db.add(user)
    db.flush()
    item = ActionItem(
        org_id=org.id, title="Send the report", assignee_id=user.id, due_date=datetime(2027, 1, 5, tzinfo=UTC)
    )
    db.add(item)
    db.commit()
    return org.id, item.id


def test_push_creates_task_once_then_updates(db, record):
    org_id, item_id = record
    calls: list = []
    connector = _client([USER, ADDED, USER, _ok(True)], calls)
    first = push_record(db, org_id, "action_item", item_id, connector)
    second = push_record(db, org_id, "action_item", item_id, connector)
    assert first.external_id == second.external_id == "77"
    assert [name for name, _ in calls] == ["user.get", "tasks.task.add", "user.get", "tasks.task.update"]
    fields = calls[1][1]["fields"]
    assert fields["TITLE"] == "Send the report" and fields["RESPONSIBLE_ID"] == "5"
    assert fields["DEADLINE"].startswith("2027-01-05")
    assert calls[3][1]["taskId"] == "77"
    assert db.query(ExternalLink).count() == 1


def test_rate_limit_is_retried_for_a_create(db, record):
    org_id, item_id = record
    limited = httpx.Response(503, json={"error": "QUERY_LIMIT_EXCEEDED"})
    calls: list = []
    connector = _client([USER, limited, httpx.Response(429), ADDED], calls)
    assert push_record(db, org_id, "action_item", item_id, connector).external_id == "77"
    assert [name for name, _ in calls].count("tasks.task.add") == 3


def test_ambiguous_create_failure_keeps_a_reservation_and_blocks_a_duplicate(db, record):
    org_id, item_id = record
    calls: list = []
    connector = _client([USER, httpx.Response(502)], calls)
    with pytest.raises(ConnectorError) as failed:
        push_record(db, org_id, "action_item", item_id, connector)
    assert failed.value.ambiguous and [n for n, _ in calls].count("tasks.task.add") == 1
    with pytest.raises(PushInProgressError):
        push_record(db, org_id, "action_item", item_id, _client([], []))


def test_refused_create_frees_the_reservation(db, record):
    org_id, item_id = record
    connector = _client([USER, httpx.Response(401)], [])
    with pytest.raises(ConnectorError):
        push_record(db, org_id, "action_item", item_id, connector)
    assert db.query(ExternalLink).count() == 0


def test_idempotent_calls_retry_5xx(db, record):
    org_id, item_id = record
    connector = _client([httpx.Response(500), USER, ADDED], [])
    assert push_record(db, org_id, "action_item", item_id, connector).external_id == "77"


def test_forbidden_user_lookup_does_not_block_the_push(db, record):
    org_id, item_id = record
    calls: list = []
    connector = _client([httpx.Response(403), ADDED], calls)
    push_record(db, org_id, "action_item", item_id, connector)
    assert "RESPONSIBLE_ID" not in calls[1][1]["fields"]


def test_non_json_answer_is_a_connector_error():
    connector = _client([httpx.Response(200, text="<html>login</html>")], [])
    with pytest.raises(ConnectorError, match="non-JSON"):
        connector.push_task(TaskPayload("t", "d"))


def test_webhook_secret_never_reaches_the_logs(db, record, caplog):
    org_id, item_id = record
    caplog.set_level(logging.DEBUG)
    push_record(db, org_id, "action_item", item_id, _client([USER, ADDED], []))
    assert "secret" not in caplog.text


def test_deadline_carries_an_explicit_offset(db, record):
    org_id, item_id = record
    calls: list = []
    push_record(db, org_id, "action_item", item_id, _client([USER, ADDED], calls))
    assert calls[1][1]["fields"]["DEADLINE"].endswith("+00:00")


def test_unmapped_user_still_pushes_without_responsible(db, record):
    org_id, item_id = record
    calls: list = []
    connector = _client([_ok([]), ADDED], calls)
    push_record(db, org_id, "action_item", item_id, connector)
    assert "RESPONSIBLE_ID" not in calls[1][1]["fields"]


def test_client_error_is_not_retried():
    calls: list = []
    connector = _client([httpx.Response(401)], calls)
    with pytest.raises(ConnectorError, match="401"):
        connector.push_task(TaskPayload("t", "d"))
    assert len(calls) == 1


def test_route_requires_webhook_config(monkeypatch, data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    monkeypatch.delenv("BITRIX24_WEBHOOK_URL", raising=False)
    with TestClient(create_app()) as client:
        response = client.post("/api/ledger/action_item/x/push")
    assert response.status_code == 503 and "BITRIX24_WEBHOOK_URL" in response.text


def test_org_webhook_wins_over_env(monkeypatch):
    monkeypatch.setenv("BITRIX24_WEBHOOK_URL", "https://env.example/rest/1/aaa/")
    assert Bitrix24.for_org({"bitrix24_webhook_url": "https://org.example/rest/1/bbb/"})._base.startswith("https://org")
    assert Bitrix24.for_org({})._base.startswith("https://env")
    assert Bitrix24.for_org(None)._base.startswith("https://env")


def test_webhook_settings_never_return_the_secret_and_push_is_audited(monkeypatch, data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app
    from backend.database import new_session
    from backend.database.models import AuditLog

    monkeypatch.delenv("BITRIX24_WEBHOOK_URL", raising=False)
    with TestClient(create_app()) as client:
        assert client.get("/api/integrations/bitrix24").json() == {"configured": False, "source": "env"}
        put = client.put("/api/integrations/bitrix24", json={"webhook_url": "https://b24.example/rest/1/SECRET/"})
        assert put.json() == {"configured": True, "source": "org"} and "SECRET" not in put.text
        assert client.put("/api/integrations/bitrix24", json={"webhook_url": "not a url"}).status_code == 422
        assert client.post("/api/ledger/action_item/missing/push").status_code == 404  # org connector built, no record
        assert client.delete("/api/integrations/bitrix24").json()["source"] == "env"
    with new_session() as s:
        assert s.query(AuditLog).filter_by(action="push").count() == 0  # failed pushes are not audited
        assert s.query(AuditLog).filter_by(action="configure").count() == 2  # set and clear


def test_successful_push_writes_an_audit_event(monkeypatch, data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app
    from backend.database import Organization, new_session
    from backend.database.models import AuditLog
    from backend.routes.connectors import get_connector

    app = create_app()
    with TestClient(app) as client:
        with new_session() as s:
            org_id = s.query(Organization).first().id
            item = ActionItem(org_id=org_id, title="Send the report")
            s.add(item)
            s.commit()
            item_id = item.id
        app.dependency_overrides[get_connector] = lambda: _client([ADDED], [])
        response = client.post(f"/api/ledger/action_item/{item_id}/push")
    assert response.status_code == 200, response.text
    with new_session() as s:
        event = s.query(AuditLog).filter_by(action="push").one()
        assert (event.object_type, event.object_id) == ("action_item", item_id)


@pytest.mark.parametrize(
    ("role", "expected"),
    [("employee", 403), ("auditor", 403), ("admin", 200)],
)
def test_only_admins_manage_the_webhook(monkeypatch, data_dir, role, expected):
    from fastapi.testclient import TestClient

    from backend import auth
    from backend.app import create_app
    from backend.database import new_session
    from backend.meetings.accounts import OrgUser

    monkeypatch.delenv("BITRIX24_WEBHOOK_URL", raising=False)
    app = create_app()
    with TestClient(app) as client:
        with new_session() as s:
            org_id = s.query(Organization).first().id
        actor = OrgUser(org_id, user_id="u1", role=role)
        app.dependency_overrides[auth.current_org_user] = lambda: actor
        body = {"webhook_url": "https://b24.example/rest/1/x/"}
        assert client.get("/api/integrations/bitrix24").status_code == (200 if role == "admin" else 403)
        assert client.put("/api/integrations/bitrix24", json=body).status_code == expected
        assert client.delete("/api/integrations/bitrix24").status_code == expected


def test_teams_mode_rejects_private_and_plain_http_hosts(monkeypatch):
    from backend.connectors.bitrix24 import check_webhook_host

    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    monkeypatch.delenv("BITRIX24_ALLOWED_HOSTS", raising=False)
    for url in ("http://203.0.113.9/rest/", "https://127.0.0.1/rest/", "https://10.0.0.5/rest/"):
        with pytest.raises(ConnectorError):
            check_webhook_host(url)
    monkeypatch.setenv("BITRIX24_ALLOWED_HOSTS", "10.0.0.5")
    check_webhook_host("https://10.0.0.5/rest/")  # operator allowlisted LAN portal
    monkeypatch.delenv("SAIDKEEP_TEAMS")
    check_webhook_host("http://127.0.0.1/rest/")  # single-tenant stays permissive


def test_update_of_a_task_deleted_in_bitrix_creates_a_new_one(db, record):
    org_id, item_id = record
    calls: list = []
    gone = httpx.Response(400, json={"error": "ERROR_CORE", "error_description": "Task not found or not accessible"})
    connector = _client([USER, ADDED, USER, gone, ADDED2], calls)
    first_id = push_record(db, org_id, "action_item", item_id, connector).external_id  # same row, so read it now
    second_id = push_record(db, org_id, "action_item", item_id, connector).external_id
    assert (first_id, second_id) == ("77", "78")
    assert [n for n, _ in calls][-2:] == ["tasks.task.update", "tasks.task.add"]


def test_other_update_errors_still_raise(db, record):
    org_id, item_id = record
    connector = _client([USER, ADDED, USER, httpx.Response(403, json={"error": "ACCESS_DENIED"})], [])
    push_record(db, org_id, "action_item", item_id, connector)
    with pytest.raises(ConnectorError):
        push_record(db, org_id, "action_item", item_id, connector)
