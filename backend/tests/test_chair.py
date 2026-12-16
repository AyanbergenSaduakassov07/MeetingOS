"""Chair mode: list detected decisions/поручения, confirm owner/deadline before closing."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import ActionItem, Decision, Evidence, EvidenceCitation, Meeting, OffRecordGap, Organization
from backend.database import TranscriptSegment, User, ensure_default_org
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
    texts = lambda: [i["text"] for i in client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()["items"]]
    assert "Leaked promise" in texts()
    db.add(OffRecordGap(org_id=org.id, meeting_id=meeting.id, start_s=0.5, end_s=3.0))
    db.commit()
    assert "Leaked promise" not in texts() and "Approve budget" in texts()
