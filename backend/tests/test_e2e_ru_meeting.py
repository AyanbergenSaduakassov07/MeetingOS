# ruff: noqa: RUF001
"""One Russian board meeting through the whole secretariat loop.

Capture -> vague flag -> chair confirms -> minutes approved -> report, agenda, metrics, digest
-> instruction closed with a verifiable history.
"""

from datetime import UTC, datetime, timedelta

import pytest

from backend.database import ActionItem, Meeting, Organization, User
from backend.meetings import agenda, approvals, execution_report, ledger, pilot_metrics, weekly_digest


@pytest.fixture
def meeting_world(db):
    org = Organization(name="Правление", slug="board-ru")
    db.add(org)
    db.flush()
    owner = User(org_id=org.id, email="a@board.kz", full_name="Айгерим Сейтказы")
    db.add(owner)
    meeting = Meeting(org_id=org.id, title="Заседание правления", status="completed")
    db.add(meeting)
    db.flush()
    now = datetime.now(UTC)
    clear = ActionItem(
        org_id=org.id,
        meeting_id=meeting.id,
        kind="poruchenie",
        assignee_id=owner.id,
        title="Утвердить бюджет на 2027 год",
        due_date=now + timedelta(days=3),
    )
    vague = ActionItem(
        org_id=org.id, meeting_id=meeting.id, kind="poruchenie", title="Постараться решить вопрос с арендой"
    )
    db.add_all([clear, vague])
    db.commit()
    return org, meeting, clear, vague, now


def test_ru_meeting_full_loop(db, meeting_world):
    org, meeting, clear, vague, now = meeting_world

    flagged = [r for r in ledger.list_records(db, org.id, meeting_id=meeting.id) if r.vague]
    assert [r.id for r in flagged] == [vague.id]

    draft = approvals.save_draft(db, org.id, meeting.id, "Протокол заседания правления")
    approvals.submit_for_review(db, draft.id, ["Дана Ержанова"])
    with pytest.raises(approvals.ApprovalError, match="vague"):
        approvals.approve(db, draft.id, approver_name="Дана Ержанова")

    ledger.confirm_vague(db, org.id, "poruchenie", vague.id, actor_id=None)
    approved = approvals.approve(db, draft.id, approver_name="Дана Ержанова")
    assert approvals.verify(approved)

    report = execution_report.build_report(
        db, org.id, now - timedelta(days=1), now + timedelta(days=7), meeting_id=meeting.id
    )
    md = execution_report.render_markdown(report, "ru")
    assert "Утвердить бюджет на 2027 год" in md and approvals.DRAFT_LABEL in md

    due_soon = dict(agenda.build_agenda(db, org.id, now=now).sections)["due_soon"]
    assert [r.id for r in due_soon] == [clear.id]
    assert pilot_metrics.pilot_metrics(db, org.id).approved_minutes == 1

    ledger.update_status(db, org.id, "poruchenie", clear.id, "done", now=now)
    assert ledger.verify_history(db, org.id, "poruchenie", clear.id).valid
    digest = weekly_digest.build_digest(db, org.id, now=now)
    assert [r.id for r in digest.closed] == [clear.id]
