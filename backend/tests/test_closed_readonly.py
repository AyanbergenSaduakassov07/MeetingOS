"""A closed meeting is read-only for record mutations; admins can reopen it."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database import ActionItem, Commitment, Decision, Meeting, Organization, User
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
    rows = {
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
        client.post(f"/api/ledger/decision/{rows['decision'].id}/status", json={"status": "approved"}, headers=admin),
        client.post(f"/api/ledger/poruchenie/{rows['poruchenie'].id}/status", json={"status": "done"}, headers=admin),
        client.post(f"/api/ledger/action_item/{rows['action_item'].id}/status", json={"status": "done"}, headers=admin),
        client.post(f"/api/ledger/commitment/{rows['commitment'].id}/status", json={"status": "kept"}, headers=admin),
        client.post(
            f"/api/ledger/decision/{rows['decision'].id}/supersede", json={"new_id": rows["new"].id}, headers=admin
        ),
        client.patch(f"/api/meetings/{mid}", json={"title": "New"}, headers=admin),
        client.post(f"/api/meetings/{mid}/agreed-points", json={"points": [{"text": {"en": "x"}}]}, headers=admin),
    ]
    assert all(_is_closed(r) for r in checks), [(r.status_code, r.text) for r in checks]
    db.expire_all()
    assert db.get(Meeting, mid).title == "Board"


def test_other_meeting_and_reads_unaffected(env, db):
    client, meeting, other, admin, organiser, rows = env
    _close(db, meeting)
    r = client.post(
        f"/api/ledger/decision/{rows['open_decision'].id}/status", json={"status": "approved"}, headers=admin
    )
    assert not _is_closed(r)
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
    r = client.post(f"/api/ledger/decision/{rows['decision'].id}/status", json={"status": "approved"}, headers=admin)
    assert not _is_closed(r)
