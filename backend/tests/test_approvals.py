"""Approval workflow: AI drafts stay labelled until a named person approves them."""

import hashlib

import pytest
from fastapi.testclient import TestClient

from backend.database import Meeting, MeetingStatus, Organization
from backend.meetings import approvals


@pytest.fixture
def org(db) -> Organization:
    organization = Organization(name="Test Org", slug="test-org")
    db.add(organization)
    db.commit()
    return organization


@pytest.fixture
def meeting(db, org) -> Meeting:
    meeting = Meeting(org_id=org.id, title="Board", status=MeetingStatus.COMPLETED.value)
    db.add(meeting)
    db.commit()
    return meeting


def test_draft_review_approve_freezes_text_and_hash(db, meeting):
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    assert (draft.version, draft.state) == (1, "draft")
    assert approvals.label(draft).startswith("AI-drafted, not approved")

    edited = approvals.save_draft(db, meeting.org_id, meeting.id, "Human text")
    assert edited.id == draft.id and edited.text == "Human text" and edited.ai_draft == "AI text"

    approvals.submit_for_review(db, draft.id, ["Dana"])
    approved = approvals.approve(db, draft.id, approver_name="Dana", comment="ok")
    assert approved.state == "approved"
    assert approved.approved_sha256 == hashlib.sha256(b"Human text").hexdigest()
    assert approvals.label(approved).startswith("AI-assisted, approved by Dana on ")

    with pytest.raises(approvals.ApprovalError):
        approvals.approve(db, draft.id, approver_name="Dana")

    newer = approvals.save_draft(db, meeting.org_id, meeting.id, "Changed after approval")
    assert (newer.version, newer.state) == (2, "draft")
    db.refresh(approved)
    assert approved.text == "Human text"
    assert approvals.verify(approved)


def test_approve_requires_review_and_a_name(db, meeting):
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    with pytest.raises(approvals.ApprovalError):
        approvals.approve(db, draft.id, approver_name="Dana")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    with pytest.raises(approvals.ApprovalError):
        approvals.approve(db, draft.id, approver_name="  ")
    with pytest.raises(approvals.ApprovalError):
        approvals.sign(db, draft.id)


def test_tampered_approved_text_fails_verification(db, meeting):
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    approved = approvals.approve(db, draft.id, approver_name="Dana")
    approved.text = "quietly changed"
    assert not approvals.verify(approved)


def test_translation_is_its_own_versioned_line(db, meeting):
    source = approvals.save_draft(db, meeting.org_id, meeting.id, "Minutes")
    kk = approvals.save_draft(db, meeting.org_id, meeting.id, "Хаттама", language="kk", translation_of_id=source.id)
    assert (kk.version, kk.language, kk.translation_of_id) == (1, "kk", source.id)
    assert approvals.latest(db, meeting.id).id == source.id
    assert approvals.latest(db, meeting.id, language="kk").id == kk.id


def test_minutes_api_and_export_carry_the_label(db, meeting, data_dir):
    from backend.app import app

    with TestClient(app) as client:
        path = f"/api/meetings/{meeting.id}/minutes"
        body = client.post(path).json()
        assert body["ai_label"].startswith("AI-drafted, not approved")
        assert body["markdown"].startswith("> AI-drafted, not approved")

        saved = client.put(f"{path}/draft", json={"text": "Edited minutes"}).json()
        client.post(f"/api/approvals/{saved['id']}/review", json={"reviewers": ["Dana"]})
        approved = client.post(f"/api/approvals/{saved['id']}/approve", json={"approver_name": "Dana"})
        assert approved.status_code == 200, approved.text

        body = client.post(path).json()
        assert body["ai_label"].startswith("AI-assisted, approved by Dana")
        assert body["approval"]["state"] == "approved"
        assert body["markdown"].startswith("> AI-assisted, approved by Dana")
        assert "Edited minutes" in body["markdown"]
        assert client.put(f"{path}/draft", json={"text": "x"}).json()["version"] == 2
        assert client.post("/api/approvals/missing/approve", json={"approver_name": "Dana"}).status_code == 404


def test_retention_purge_removes_minutes_versions(db):
    from datetime import UTC, datetime, timedelta

    from backend.database import Approval
    from backend.meetings import retention

    org = Organization(name="Old", slug="old", retention_days=30)
    db.add(org)
    db.flush()
    old = Meeting(org_id=org.id, title="old", status="completed", created_at=datetime.now(UTC) - timedelta(days=90))
    db.add(old)
    db.commit()
    source = approvals.save_draft(db, org.id, old.id, "Minutes")
    approvals.save_draft(db, org.id, old.id, "Хаттама", language="kk", translation_of_id=source.id)

    retention.purge_expired(db, commit=True)
    assert db.query(Approval).count() == 0


def test_translation_must_point_at_this_meetings_original(db, org, meeting):
    other = Meeting(org_id=org.id, title="Other", status=MeetingStatus.COMPLETED.value)
    db.add(other)
    db.commit()
    foreign = approvals.save_draft(db, org.id, other.id, "Other minutes")
    for bad in ("missing", foreign.id):
        with pytest.raises(approvals.ApprovalError):
            approvals.save_draft(db, org.id, meeting.id, "Хаттама", language="kk", translation_of_id=bad)


def test_first_save_keeps_the_ai_text_not_the_human_edit(db, meeting):
    row = approvals.save_draft(db, meeting.org_id, meeting.id, "Human edit", ai_draft="AI output")
    assert (row.ai_draft, row.text) == ("AI output", "Human edit")


def test_tampered_approval_loses_the_approved_label(db, meeting):
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    approved = approvals.approve(db, draft.id, approver_name="Dana")
    approved.text = "quietly changed"
    assert not approvals.label(approved).startswith("AI-assisted, approved")


def test_only_a_named_reviewer_can_approve(db, meeting):
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    with pytest.raises(approvals.ApprovalError):
        approvals.approve(db, draft.id, approver_name="Somebody Else")
    assert approvals.approve(db, draft.id, approver_name=" dana ").state == "approved"


def test_draft_route_seeds_ai_draft_and_rejects_bad_translation(db, meeting, data_dir):
    from backend.app import app

    with TestClient(app) as client:
        path = f"/api/meetings/{meeting.id}/minutes/draft"
        saved = client.put(path, json={"text": "Human edit"}).json()
        assert saved["ai_draft"] != "Human edit"
        bad = client.put(path, json={"text": "x", "language": "kk", "translation_of_id": "missing"})
        assert bad.status_code == 404


def test_vague_commitments_block_approval_until_chair_confirms(db, meeting):
    from backend.database import ActionItem
    from backend.meetings import ledger

    item = ActionItem(org_id=meeting.org_id, meeting_id=meeting.id, title="Проработать вопрос")
    db.add(item)
    db.commit()
    draft = approvals.save_draft(db, meeting.org_id, meeting.id, "AI text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    with pytest.raises(approvals.ApprovalError, match="vague"):
        approvals.approve(db, draft.id, approver_name="Dana")
    ledger.confirm_vague(db, meeting.org_id, "action_item", item.id)
    assert approvals.approve(db, draft.id, approver_name="Dana").state == "approved"
