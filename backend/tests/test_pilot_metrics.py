"""Pilot metrics: completeness, overdue share, time to approved minutes, tenant isolation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from backend.database import ActionItem, Meeting, Organization, User
from backend.meetings import approvals
from backend.meetings.pilot_metrics import pilot_metrics


def _org(db, slug):
    org = Organization(name=slug, slug=slug)
    db.add(org)
    db.flush()
    return org


def test_empty_org_has_no_percentages(db):
    org = _org(db, "empty")
    result = pilot_metrics(db, org.id)
    assert (result.instructions, result.overdue_of_open_pct, result.median_hours_to_approved_minutes) == (0, None, None)


def test_completeness_overdue_and_minutes_time(db):
    org, other = _org(db, "a"), _org(db, "b")
    user = User(org_id=org.id, email="a@a.kz", full_name="Aigerim")
    db.add(user)
    db.flush()
    now = datetime.now(UTC)
    db.add_all(
        [
            ActionItem(
                org_id=org.id, title="ok", kind="poruchenie", assignee_id=user.id, due_date=now + timedelta(days=3)
            ),
            ActionItem(
                org_id=org.id, title="late", kind="poruchenie", assignee_id=user.id, due_date=now - timedelta(days=2)
            ),
            ActionItem(org_id=org.id, title="bare", kind="action_item"),
            ActionItem(org_id=other.id, title="foreign", kind="poruchenie"),
        ]
    )
    meeting = Meeting(org_id=org.id, title="Board", status="completed")
    db.add(meeting)
    db.commit()
    meeting.created_at = now - timedelta(hours=10)
    draft = approvals.save_draft(db, org.id, meeting.id, "text")
    approvals.submit_for_review(db, draft.id, ["Dana"])
    # the bare item is flagged vague, so the chair confirms it first
    from backend.meetings import ledger

    for record in ledger.list_records(db, org.id, meeting_id=meeting.id):
        if record.vague:
            ledger.confirm_vague(db, org.id, record.kind, record.id)
    approvals.approve(db, draft.id, approver_name="Dana")
    row = db.get(approvals.Approval, draft.id)
    row.approved_at = now
    db.commit()

    result = pilot_metrics(db, org.id)
    assert result.instructions == 3 and result.with_owner_and_deadline_pct == 67
    assert result.overdue_of_open_pct == 33 and result.approved_minutes == 1
    assert result.median_hours_to_approved_minutes == 10.0


def test_route(data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    with TestClient(create_app()) as client:
        assert client.get("/api/metrics/pilot").json()["instructions"] == 0
