"""Chair mode: list detected decisions/поручения, confirm owner/deadline before closing."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import (
    ActionItem,
    Decision,
    Evidence,
    EvidenceCitation,
    Meeting,
    OffRecordGap,
    Organization,
    TranscriptSegment,
    User,
    ensure_default_org,
)
from backend.database.models import Commitment

KEY = "test-key-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {KEY}"}


@pytest.fixture
def env(monkeypatch, data_dir, db):
    monkeypatch.setenv(API_KEY_ENV, KEY)
    ensure_default_org()
    org = db.query(Organization).first()
    meeting = Meeting(org_id=org.id, title="Board", status="completed")
    owner = User(org_id=org.id, email="a@x.kz", full_name="Aigerim")
    db.add_all([meeting, owner])
    db.flush()
    decision = Decision(org_id=org.id, meeting_id=meeting.id, title="Approve budget")
    task = ActionItem(org_id=org.id, meeting_id=meeting.id, title="Prepare report", kind="poruchenie")
    db.add_all([decision, task])
    db.commit()
    with TestClient(create_app()) as client:
        yield client, meeting, owner, decision, task, org


def test_list_shows_records_with_what_is_missing(env):
    client, meeting, *_ = env
    body = client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()
    by_kind = {i["kind"]: i for i in body["items"]}
    assert by_kind["decision"]["missing"] == ["owner"]
    assert by_kind["poruchenie"]["missing"] == ["owner", "deadline"]
    assert body["unconfirmed"] == 2 and body["can_close"] is False


def test_confirm_sets_owner_deadline_and_unblocks_close(env, db):
    client, meeting, owner, decision, task, _ = env
    url = f"/api/meetings/{meeting.id}/chair/confirm"
    assert client.post(url, json={"record_id": task.id, "owner_id": owner.id}, headers=AUTH).status_code == 422
    ok = client.post(
        url, json={"record_id": task.id, "owner_id": owner.id, "deadline": "2027-01-15T00:00:00Z"}, headers=AUTH
    )
    assert ok.status_code == 200 and ok.json()["confirmed"] and ok.json()["missing"] == []
    db.expire_all()
    assert db.get(ActionItem, task.id).assignee_id == owner.id and db.get(ActionItem, task.id).due_date
    gate = f"/api/meetings/{meeting.id}/chair?require_confirmed=1"
    assert client.get(gate, headers=AUTH).status_code == 409
    client.post(url, json={"record_id": decision.id, "owner_id": owner.id}, headers=AUTH)
    assert client.get(gate, headers=AUTH).json()["can_close"] is True


def test_unknown_record_and_unknown_owner(env):
    client, meeting, owner, _, task, _ = env
    url = f"/api/meetings/{meeting.id}/chair/confirm"
    assert client.post(url, json={"record_id": "nope", "owner_id": owner.id}, headers=AUTH).status_code == 404
    assert client.post(url, json={"record_id": task.id, "owner_id": "ghost"}, headers=AUTH).status_code == 422


def test_other_orgs_meeting_is_404(env, db, monkeypatch):
    client, *_, org = env
    monkeypatch.setenv("SAIDKEEP_ORG_ID", org.id)
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.flush()
    foreign = Meeting(org_id=other.id, title="Secret", status="completed")
    db.add(foreign)
    db.commit()
    assert client.get(f"/api/meetings/{foreign.id}/chair", headers=AUTH).status_code == 404
    body = {"record_id": "x", "owner_id": "y"}
    assert client.post(f"/api/meetings/{foreign.id}/chair/confirm", json=body, headers=AUTH).status_code == 404


def test_off_record_content_is_not_listed(env, db):
    client, meeting, _, _, _, org = env
    seg = TranscriptSegment(meeting_id=meeting.id, sequence=0, start_ms=1000, end_ms=2000, text="secret")
    db.add(seg)
    db.flush()
    evidence = Evidence(org_id=org.id, meeting_id=meeting.id, quote="secret")
    db.add(evidence)
    db.flush()
    db.add(EvidenceCitation(evidence_id=evidence.id, segment_id=seg.id))
    db.add(Commitment(org_id=org.id, meeting_id=meeting.id, text="Leaked promise", evidence_id=evidence.id))
    db.commit()

    def texts():
        return [i["text"] for i in client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()["items"]]

    assert "Leaked promise" in texts()
    db.add(OffRecordGap(org_id=org.id, meeting_id=meeting.id, start_s=0.5, end_s=3.0))
    db.commit()
    assert "Leaked promise" not in texts() and "Approve budget" in texts()


def _confirm(client, meeting, record_id, **body):
    return client.post(f"/api/meetings/{meeting.id}/chair/confirm", json={"record_id": record_id, **body}, headers=AUTH)


def test_confirm_with_owner_change_keeps_hash_chain_valid(env, db):
    from backend.meetings import ledger

    client, meeting, owner, _, task, org = env
    assert _confirm(client, meeting, task.id, owner_id=owner.id, deadline="2027-01-15T00:00:00Z").status_code == 200
    check = ledger.verify_history(db, org.id, "poruchenie", task.id)
    assert check.valid and [e.seq for e in check.events] == [0, 1]
    assert "deadline" in check.events[-1].reason  # old -> new deadline is audited


def test_chair_reason_cannot_be_spoofed_through_ledger_routes(env, db):
    client, meeting, owner, decision, task, org = env
    for path, body in (
        (f"/api/ledger/poruchenie/{task.id}/status", {"status": "in_progress", "reason": "chair_confirmed"}),
        (f"/api/ledger/poruchenie/{task.id}/status", {"status": "in_progress", "reason": "chair_confirmed: x"}),
    ):
        assert client.post(path, json=body, headers=AUTH).status_code == 422
    other = Decision(org_id=org.id, meeting_id=meeting.id, title="Other")
    db.add(other)
    db.commit()
    r = client.post(
        f"/api/ledger/decision/{other.id}/supersede",
        json={"new_id": decision.id, "reason": "chair_confirmed"},
        headers=AUTH,
    )
    assert r.status_code == 422
    assert client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()["unconfirmed"] == 3


def test_confirmation_goes_stale_after_reassign(env, db):
    from backend.meetings import ledger

    client, meeting, owner, decision, _, org = env
    other = User(org_id=org.id, email="b@x.kz", full_name="Bota")
    db.add(other)
    db.commit()
    assert _confirm(client, meeting, decision.id, owner_id=owner.id).json()["confirmed"]
    ledger.set_owner(db, org.id, "decision", decision.id, other.id, reason="handover")
    items = client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()["items"]
    assert not next(i for i in items if i["id"] == decision.id)["confirmed"]


def test_deadline_is_normalized_to_utc(env, db):
    client, meeting, owner, _, task, _ = env
    r = _confirm(client, meeting, task.id, owner_id=owner.id, deadline="2027-01-15T05:00:00+05:00")
    assert r.status_code == 200
    db.expire_all()
    assert db.get(ActionItem, task.id).due_date.replace(tzinfo=None).isoformat() == "2027-01-15T00:00:00"


def test_inactive_owner_rejected(env, db):
    client, meeting, owner, decision, *_ = env
    owner.is_active = False
    db.commit()
    assert _confirm(client, meeting, decision.id, owner_id=owner.id).status_code == 422


def test_member_who_is_not_reviewer_gets_403(env, db, monkeypatch):
    from backend.meetings import approvals
    from backend.meetings.accounts import issue_credential

    client, meeting, owner, decision, task, org = env
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    member = User(org_id=org.id, email="m@x.kz", full_name="Mira", role="employee")
    reviewer = User(org_id=org.id, email="r@x.kz", full_name="Rena", role="employee")
    db.add_all([member, reviewer])
    db.flush()
    headers = {
        u.id: {"Authorization": f"Bearer {issue_credential(db, org.id, u.id, 'api')[1]}"} for u in (member, reviewer)
    }
    meeting.visibility = "org"
    draft = approvals.save_draft(db, org.id, meeting.id, "AI text")
    approvals.submit_for_review(db, draft.id, ["Rena"])
    db.commit()
    url = f"/api/meetings/{meeting.id}/chair/confirm"
    body = {"record_id": decision.id, "owner_id": owner.id}
    assert client.post(url, json=body, headers=headers[member.id]).status_code == 403
    assert client.post(url, json=body, headers=headers[reviewer.id]).status_code == 200
    task_body = {"record_id": task.id, "owner_id": owner.id, "deadline": "2027-01-15T00:00:00+00:00"}
    assert client.post(url, json=task_body, headers=headers[member.id]).status_code == 403
    assert client.post(url, json=task_body, headers=headers[reviewer.id]).status_code == 200
