"""A closed meeting is read-only for record mutations; admins can reopen it."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database import ActionItem, Commitment, Decision, Meeting, Organization, Speaker, User
from backend.database.models import AuditLog


@pytest.fixture
def env(db, monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    from backend.meetings.accounts import issue_credential

    org = Organization(name="Alpha", slug="alpha")
    db.add(org)
    db.flush()
    admin = User(org_id=org.id, email="admin@x.kz", full_name="Admin", role="admin")
    organiser = User(org_id=org.id, email="org@x.kz", full_name="Organiser")
    db.add_all([admin, organiser])
    db.flush()
    meeting = Meeting(org_id=org.id, title="Board", status="completed", visibility="org", created_by_id=organiser.id)
    other = Meeting(org_id=org.id, title="Other", status="completed", visibility="org", created_by_id=organiser.id)
    db.add_all([meeting, other])
    db.flush()
    speaker = Speaker(meeting_id=meeting.id, display_label="Speaker 1")
    db.add(speaker)
    rows = {
        "speaker": speaker,
        "decision": Decision(org_id=org.id, meeting_id=meeting.id, title="D1"),
        "new": Decision(org_id=org.id, meeting_id=meeting.id, title="D2"),
        "poruchenie": ActionItem(org_id=org.id, meeting_id=meeting.id, title="P", kind="poruchenie"),
        "action_item": ActionItem(org_id=org.id, meeting_id=meeting.id, title="A", kind="action_item"),
        "commitment": Commitment(org_id=org.id, meeting_id=meeting.id, text="C"),
        "open_decision": Decision(org_id=org.id, meeting_id=other.id, title="Open"),
    }
    db.add_all(rows.values())
    db.flush()
    hdr = {u: {"Authorization": f"Bearer {issue_credential(db, u.org_id, u.id, 'api')[1]}"} for u in (admin, organiser)}
    db.commit()
    with TestClient(create_app()) as client:
        yield client, meeting, other, hdr[admin], hdr[organiser], rows


def _close(db, meeting):
    meeting.closed_at = datetime.now(UTC)
    db.commit()


def _is_closed(r):
    return r.status_code == 409 and r.json()["detail"] == "meeting_closed"


def test_mutations_blocked_after_close(env, db):
    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    mid = meeting.id
    checks = [
        client.post(f"/api/meetings/{mid}/chair/confirm", json={"record_id": rows["decision"].id}, headers=admin),
        client.post(f"/api/ledger/decision/{rows['decision'].id}/status", json={"status": "agreed"}, headers=admin),
        client.post(
            f"/api/ledger/decision/{rows['decision'].id}/supersede", json={"new_id": rows["new"].id}, headers=admin
        ),
        client.patch(f"/api/meetings/{mid}", json={"title": "New"}, headers=admin),
        client.patch(
            f"/api/meetings/{mid}/speakers/{rows['speaker'].id}?org_id={meeting.org_id}", json={"display_label": "X"}, headers=admin
        ),
        client.post(f"/api/meetings/{mid}/agreed-points", json={"points": [{"text": {"en": "x"}}]}, headers=admin),
    ]
    assert all(_is_closed(r) for r in checks), [(r.status_code, r.text) for r in checks]
    db.expire_all()
    assert db.get(Meeting, mid).title == "Board"


def test_non_decision_status_allowed_after_close(env, db):
    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    for kind, key, st in [("poruchenie", "poruchenie", "done"), ("action_item", "action_item", "done"),
                          ("commitment", "commitment", "kept")]:
        r = client.post(f"/api/ledger/{kind}/{rows[key].id}/status", json={"status": st}, headers=admin)
        assert r.status_code == 200, (kind, r.status_code, r.text)


def test_supersede_guards_the_new_decision_meeting(env, db):
    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    url = f"/api/ledger/decision/{rows['decision'].id}/supersede"
    assert client.post(url, json={"new_id": rows["open_decision"].id}, headers=admin).status_code == 200
    r = client.post(
        f"/api/ledger/decision/{rows['open_decision'].id}/supersede", json={"new_id": rows["new"].id}, headers=admin
    )
    assert _is_closed(r)


def test_other_meeting_and_reads_unaffected(env, db):
    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    r = client.post(f"/api/ledger/decision/{rows['open_decision'].id}/status", json={"status": "agreed"}, headers=admin)
    assert r.status_code == 200
    assert client.get(f"/api/meetings/{meeting.id}/chair", headers=admin).status_code == 200
    assert client.get(f"/api/meetings/{meeting.id}/agreed-points", headers=admin).status_code == 200


def test_reopen_admin_only_idempotent_audited(env, db):
    client, meeting, other, admin, organiser, rows = env
    url = f"/api/meetings/{meeting.id}/reopen"
    assert client.post(url, headers=admin).status_code == 200  # not closed: no-op
    _close(db, meeting)
    assert client.post(url, headers=organiser).status_code == 403
    r = client.post(url, headers=admin)
    assert r.status_code == 200 and r.json()["closed_at"] is None
    assert client.post(url, headers=admin).status_code == 200
    db.expire_all()
    assert db.get(Meeting, meeting.id).closed_at is None
    actions = [a.action for a in db.query(AuditLog).filter_by(object_id=meeting.id)]
    assert actions.count("reopen") == 1
    r = client.post(f"/api/ledger/decision/{rows['decision'].id}/status", json={"status": "agreed"}, headers=admin)
    assert r.status_code == 200


def test_reopen_race_loser_writes_no_audit(env, db, monkeypatch):
    from sqlalchemy.orm import Session

    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    real_get, calls = Session.get, []

    def get_then_lose_race(self, entity, ident, *a, **k):  # a concurrent reopen lands right after we load the meeting
        row = real_get(self, entity, ident, *a, **k)
        calls.append(1)
        if entity is Meeting and self is not db and len(calls) == 2:  # 1st get is the scope check
            db.query(Meeting).filter_by(id=ident).update({"closed_at": None})
            db.commit()
        return row

    monkeypatch.setattr(Session, "get", get_then_lose_race)
    assert client.post(f"/api/meetings/{meeting.id}/reopen", headers=admin).status_code == 200
    assert [a for a in db.query(AuditLog).filter_by(object_id=meeting.id) if a.action == "reopen"] == []


def test_meeting_detail_exposes_closed_at(env, db):
    client, meeting, other, admin, organiser, rows = env
    assert client.get(f"/api/meetings/{meeting.id}", headers=admin).json()["closed_at"] is None
    _close(db, meeting)
    assert client.get(f"/api/meetings/{meeting.id}", headers=admin).json()["closed_at"] is not None
