"""Agreed points: hash-only token, no-account guest confirmation, expiry, cap, org scoping."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import Meeting, Organization, ensure_default_org
from backend.database.models import AgreedPointConfirmation, AgreedPointSet
from backend.meetings import agreed_points as svc

KEY = "test-key-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {KEY}"}
POINTS = [{"text": {"en": "Delivery in Q3", "ru": "Поставка в 3 квартале"}}]


@pytest.fixture
def env(monkeypatch, data_dir, db):
    monkeypatch.setenv(API_KEY_ENV, KEY)
    ensure_default_org()
    org = db.query(Organization).first()
    meeting = Meeting(org_id=org.id, title="Talks", status="ended")
    db.add(meeting)
    db.commit()
    with TestClient(create_app()) as client:
        yield client, meeting, org


def _create(client, meeting):
    r = client.post(f"/api/meetings/{meeting.id}/agreed-points", json={"points": POINTS}, headers=AUTH)
    assert r.status_code == 201, r.text
    return r.json(), r.json()["guest_url"].rsplit("/", 1)[1]


def test_create_stores_only_hash_and_guest_works_without_key(env, db):
    client, meeting, _ = env
    body, token = _create(client, meeting)
    row = db.get(AgreedPointSet, body["set_id"])
    assert token not in (row.token_hash, str(row.points)) and len(row.token_hash) == 64
    page = client.get(f"/api/guest/agreed/{token}")  # no Authorization header
    assert page.status_code == 200 and page.json()["points"][0]["text"]["en"] == "Delivery in Q3"
    point_id = page.json()["points"][0]["id"]
    ok = client.post(f"/api/guest/agreed/{token}/confirm", json={"point_id": point_id, "status": "confirmed", "guest_name": "Ivan"})
    assert ok.status_code == 201 and ok.json()["at"]
    assert client.get(f"/api/guest/agreed/{token}").json()["confirmations"][0]["guest_name"] == "Ivan"
    listed = client.get(f"/api/meetings/{meeting.id}/agreed-points", headers=AUTH).json()
    assert listed["sets"][0]["confirmations"][0]["at"] and token not in str(listed)


def test_authenticated_routes_still_need_the_key(env):
    client, meeting, _ = env
    assert client.post(f"/api/meetings/{meeting.id}/agreed-points", json={"points": POINTS}).status_code == 401


def test_wrong_and_expired_token_are_both_404(env, db):
    client, meeting, _ = env
    body, token = _create(client, meeting)
    assert client.get("/api/guest/agreed/nope").status_code == 404
    row = db.get(AgreedPointSet, body["set_id"])
    row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert client.get(f"/api/guest/agreed/{token}").status_code == 404
    assert client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "x"}).status_code == 404


def test_twenty_first_confirmation_is_429(env):
    client, meeting, _ = env
    _, token = _create(client, meeting)
    for i in range(20):
        assert client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": f"g{i}"}).status_code == 201
    assert client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "g20"}).status_code == 429


def test_token_for_one_set_cannot_touch_another(env, db):
    client, meeting, _ = env
    a, token_a = _create(client, meeting)
    b, token_b = _create(client, meeting)
    point_a = client.get(f"/api/guest/agreed/{token_a}").json()["points"][0]["id"]
    r = client.post(f"/api/guest/agreed/{token_b}/confirm", json={"point_id": point_a, "status": "confirmed", "guest_name": "x"})
    assert r.status_code == 422  # point ids belong to their own set
    client.post(f"/api/guest/agreed/{token_a}/confirm", json={"status": "confirmed", "guest_name": "x"})
    assert client.get(f"/api/guest/agreed/{token_b}").json()["confirmations"] == []
    assert db.query(AgreedPointConfirmation).filter_by(set_id=b["set_id"]).count() == 0


def test_commented_needs_text_and_points_need_two_languages(env):
    client, meeting, _ = env
    _, token = _create(client, meeting)
    assert client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "commented", "guest_name": "x"}).status_code == 422
    bad = client.post(f"/api/meetings/{meeting.id}/agreed-points", json={"points": [{"text": {"en": "only"}}]}, headers=AUTH)
    assert bad.status_code == 422


def test_org_cannot_create_for_another_orgs_meeting(db):
    mine = Organization(name="A", slug="a")
    other = Organization(name="B", slug="b")
    db.add(mine)
    db.add(other)
    db.flush()
    foreign = Meeting(org_id=other.id, title="Theirs", status="ended")
    db.add(foreign)
    db.commit()
    with pytest.raises(svc.AgreedPointsNotFoundError):
        svc.create_set(db, mine.id, foreign.id, POINTS, None)


def test_repeat_confirm_is_idempotent_and_blank_name_rejected(env):
    client, meeting, _ = env
    _, token = _create(client, meeting)
    body = {"status": "confirmed", "guest_name": "Ivan"}
    for _ in range(25):
        assert client.post(f"/api/guest/agreed/{token}/confirm", json=body).status_code == 201
    assert len(client.get(f"/api/guest/agreed/{token}").json()["confirmations"]) == 1
    assert client.post(f"/api/guest/agreed/{token}/confirm", json={**body, "guest_name": "   "}).status_code == 422


def test_guest_access_is_audited_without_a_key(env, db):
    from backend.database.models import AuditLog

    client, meeting, org = env
    _, token = _create(client, meeting)
    client.get(f"/api/guest/agreed/{token}")
    client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "Ivan"})
    rows = db.query(AuditLog).filter(AuditLog.object_type == "agreed_points").all()
    assert sorted(r.action for r in rows) == ["confirm", "view"] and all(r.org_id == org.id for r in rows)


def _revoke(client, meeting_id, set_id):
    return client.post(f"/api/meetings/{meeting_id}/agreed-points/{set_id}/revoke", headers=AUTH)


def test_revoke_makes_guest_link_404_but_staff_still_sees_confirmations(env, db):
    from backend.database.models import AuditLog

    client, meeting, org = env
    body, token = _create(client, meeting)
    client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "Ivan"})
    assert _revoke(client, meeting.id, body["set_id"]).status_code == 200
    assert client.get(f"/api/guest/agreed/{token}").status_code == 404
    assert client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "Olga"}).status_code == 404
    listed = client.get(f"/api/meetings/{meeting.id}/agreed-points", headers=AUTH).json()
    assert listed["sets"][0]["confirmations"][0]["guest_name"] == "Ivan" and listed["sets"][0]["revoked_at"]
    assert db.query(AuditLog).filter_by(object_type="agreed_points", action="revoke", org_id=org.id).count() == 1


def test_teams_user_who_cannot_see_private_meeting_gets_404_on_revoke(env, db, monkeypatch):
    from backend.database.models import User
    from backend.meetings.accounts import issue_credential

    client, meeting, org = env
    body, _ = _create(client, meeting)
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    outsider = User(org_id=org.id, email="o@x.kz", full_name="Olga", role="employee")
    db.add(outsider)
    db.flush()
    meeting.visibility = "private"
    headers = {"Authorization": f"Bearer {issue_credential(db, org.id, outsider.id, 'api')[1]}"}
    db.commit()
    url = f"/api/meetings/{meeting.id}/agreed-points/{body['set_id']}/revoke"
    assert client.post(url, headers=headers).status_code == 404
    db.expire_all()
    assert db.get(AgreedPointSet, body["set_id"]).revoked_at is None


def test_revoke_is_idempotent(env, db):
    client, meeting, _ = env
    body, _ = _create(client, meeting)
    first = _revoke(client, meeting.id, body["set_id"]).json()["revoked_at"]
    second = _revoke(client, meeting.id, body["set_id"])
    assert second.status_code == 200 and second.json()["revoked_at"] == first


def test_revoke_unknown_set_other_meeting_or_no_key(env, db):
    client, meeting, org = env
    body, token = _create(client, meeting)
    other = Meeting(org_id=org.id, title="Other", status="ended")
    db.add(other)
    db.commit()
    assert _revoke(client, meeting.id, "nope").status_code == 404
    assert _revoke(client, other.id, body["set_id"]).status_code == 404  # set belongs to another meeting
    assert client.post(f"/api/meetings/{meeting.id}/agreed-points/{body['set_id']}/revoke").status_code == 401
    assert client.get(f"/api/guest/agreed/{token}").status_code == 200  # nothing was revoked


def test_other_org_cannot_revoke(env, db):
    client, meeting, _ = env
    body, token = _create(client, meeting)
    other_org = Organization(name="B", slug="b")
    db.add(other_org)
    db.flush()
    foreign = Meeting(org_id=other_org.id, title="Theirs", status="ended")
    db.add(foreign)
    db.commit()
    with pytest.raises(svc.AgreedPointsNotFoundError):
        svc.revoke(db, other_org.id, meeting.id, body["set_id"])
    with pytest.raises(svc.AgreedPointsNotFoundError):
        svc.revoke(db, other_org.id, foreign.id, body["set_id"])
    assert client.get(f"/api/guest/agreed/{token}").status_code == 200


def test_confirmation_cap_has_distinct_detail_from_rate_limit(env):
    client, meeting, _ = env
    _, token = _create(client, meeting)
    for i in range(20):
        client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": f"g{i}"})
    r = client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "g20"})
    assert r.status_code == 429 and r.json()["detail"] == "confirmation_limit" and "Retry-After" not in r.headers


def test_revoke_between_confirm_and_audit_still_returns_201_and_audits(env, db, monkeypatch):
    from datetime import UTC, datetime

    from backend.database.models import AuditLog
    from backend.meetings import agreed_points as svc

    client, meeting, _ = env
    body, token = _create(client, meeting)
    real = svc.confirm

    def confirm_then_revoke(session, *args):
        item = real(session, *args)
        session.get(AgreedPointSet, body["set_id"]).revoked_at = datetime.now(UTC)
        session.commit()
        return item

    monkeypatch.setattr(svc, "confirm", confirm_then_revoke)
    r = client.post(f"/api/guest/agreed/{token}/confirm", json={"status": "confirmed", "guest_name": "Ivan"})
    assert r.status_code == 201
    assert db.query(AuditLog).filter_by(object_type="agreed_points", action="confirm").count() == 1
