"""Meeting close step: chair gate, admin force override, audit trail, idempotence."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database import ActionItem, Decision, Meeting, Organization, User
from backend.database.models import AuditLog


@pytest.fixture
def env(db, monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    from backend.meetings.accounts import issue_credential

    a, b = Organization(name="Alpha", slug="alpha"), Organization(name="Beta", slug="beta")
    db.add_all([a, b])
    db.flush()
    admin = User(org_id=a.id, email="admin@x.kz", full_name="Admin", role="admin")
    organiser = User(org_id=a.id, email="org@x.kz", full_name="Organiser")
    peer = User(org_id=a.id, email="peer@x.kz", full_name="Peer")
    outsider = User(org_id=b.id, email="out@x.kz", full_name="Out", role="admin")
    db.add_all([admin, organiser, peer, outsider])
    db.flush()
    meeting = Meeting(org_id=a.id, title="Board", status="completed", visibility="org", created_by_id=organiser.id)
    db.add(meeting)
    db.flush()
    decision = Decision(org_id=a.id, meeting_id=meeting.id, title="Approve budget")
    task = ActionItem(org_id=a.id, meeting_id=meeting.id, title="Prepare report", kind="poruchenie")
    db.add_all([decision, task])
    db.flush()
    hdr = {u: {"Authorization": f"Bearer {issue_credential(db, u.org_id, u.id, 'api')[1]}"} for u in (admin, organiser, peer, outsider)}
    db.commit()
    with TestClient(create_app()) as client:
        yield client, meeting, hdr, (admin, organiser, peer, outsider), decision, task


def _close(client, meeting, headers, **body):
    return client.post(f"/api/meetings/{meeting.id}/close", json=body, headers=headers)


def _audit(db, meeting_id):
    db.expire_all()
    return [r.action for r in db.query(AuditLog).filter_by(object_id=meeting_id).order_by(AuditLog.at)]


def test_unconfirmed_blocks_close_with_items(env, db):
    client, meeting, hdr, (_, organiser, *_), *_ = env
    r = _close(client, meeting, hdr[organiser])
    assert r.status_code == 409
    body = r.json()
    assert body["detail"] == "chair_unconfirmed" and len(body["unconfirmed"]) == 2
    db.expire_all()
    assert db.get(Meeting, meeting.id).closed_at is None


def test_close_after_confirmations_is_idempotent(env, db):
    client, meeting, hdr, (admin, organiser, *_), decision, task = env
    url = f"/api/meetings/{meeting.id}/chair/confirm"
    client.post(url, json={"record_id": decision.id, "owner_id": admin.id}, headers=hdr[admin])
    client.post(url, json={"record_id": task.id, "owner_id": admin.id, "deadline": "2027-01-15T00:00:00Z"}, headers=hdr[admin])
    first = _close(client, meeting, hdr[organiser])
    assert first.status_code == 200 and first.json()["closed_at"]
    again = _close(client, meeting, hdr[organiser])
    assert again.status_code == 200 and again.json()["closed_at"] == first.json()["closed_at"]
    assert _audit(db, meeting.id) == ["close"]


def test_admin_force_is_audited(env, db):
    client, meeting, hdr, (admin, *_), *_ = env
    r = _close(client, meeting, hdr[admin], force=True)
    assert r.status_code == 200 and r.json()["closed_at"]
    assert _audit(db, meeting.id) == ["close_forced"]


def test_force_by_non_admin_is_403(env):
    client, meeting, hdr, (_, organiser, *_), *_ = env
    assert _close(client, meeting, hdr[organiser], force=True).status_code == 403


def test_non_organiser_non_admin_is_403(env):
    client, meeting, hdr, (_, _, peer, _), *_ = env
    assert _close(client, meeting, hdr[peer]).status_code == 403


def test_user_without_access_is_404(env):
    client, meeting, hdr, (*_, outsider), *_ = env
    assert _close(client, meeting, hdr[outsider]).status_code == 404


def test_409_serializes_pending_deadline(env, db):
    from datetime import UTC, datetime

    client, meeting, hdr, (_, organiser, *_), _, task = env
    db.get(ActionItem, task.id).due_date = datetime(2027, 1, 1, tzinfo=UTC)
    db.commit()
    r = _close(client, meeting, hdr[organiser])
    assert r.status_code == 409
    deadlines = [i["deadline"] for i in r.json()["unconfirmed"] if i["deadline"]]
    assert deadlines and deadlines[0].startswith("2027-01-01")


def test_close_race_loser_keeps_winner_stamp_and_single_audit(env, db, monkeypatch):
    from datetime import UTC, datetime

    from backend.routes import chair as chair_route

    client, meeting, hdr, (admin, *_), *_ = env
    stamp = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)

    def winner_first(*_a, **_k):  # a concurrent request closes the meeting between our check and update
        db.query(Meeting).filter_by(id=meeting.id).update({"closed_at": stamp})
        db.commit()
        return []

    monkeypatch.setattr(chair_route.chair, "unconfirmed", winner_first)
    r = _close(client, meeting, hdr[admin])
    assert r.status_code == 200 and r.json()["closed_at"].startswith("2026-12-01T09:00")
    assert _audit(db, meeting.id) == []  # the loser writes no audit row; the winner's request logs its own


def test_chair_reports_can_force_and_closed_at(env, db):
    client, meeting, hdr, (admin, organiser, *_), *_ = env
    url = f"/api/meetings/{meeting.id}/chair"
    a = client.get(url, headers=hdr[admin]).json()
    o = client.get(url, headers=hdr[organiser]).json()
    assert a["can_force"] is True and o["can_force"] is False
    assert a["closed_at"] is None
    _close(client, meeting, hdr[admin], force=True)
    assert client.get(url, headers=hdr[organiser]).json()["closed_at"]
