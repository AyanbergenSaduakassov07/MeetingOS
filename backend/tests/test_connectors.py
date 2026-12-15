"""Bitrix24 connector against recorded fixtures: no network, no credentials."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from backend.connectors.base import ConnectorError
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


def test_retry_then_success(db, record):
    org_id, item_id = record
    calls: list = []
    connector = _client([USER, httpx.Response(503), httpx.Response(429), ADDED], calls)
    assert push_record(db, org_id, "action_item", item_id, connector).external_id == "77"
    assert [name for name, _ in calls].count("tasks.task.add") == 3


def test_persistent_5xx_raises_and_leaves_no_link(db, record):
    org_id, item_id = record
    connector = _client([USER, *[httpx.Response(500)] * 3], [])
    with pytest.raises(ConnectorError):
        push_record(db, org_id, "action_item", item_id, connector)
    assert db.query(ExternalLink).count() == 0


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
        connector.push_task(__import__("backend.connectors.base", fromlist=["TaskPayload"]).TaskPayload("t", "d"))
    assert len(calls) == 1


def test_route_requires_webhook_config(monkeypatch, data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    monkeypatch.delenv("BITRIX24_WEBHOOK_URL", raising=False)
    with TestClient(create_app()) as client:
        response = client.post("/api/records/action_item/x/push")
    assert response.status_code == 503 and "BITRIX24_WEBHOOK_URL" in response.text
