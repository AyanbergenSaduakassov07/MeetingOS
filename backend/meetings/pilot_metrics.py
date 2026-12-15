"""Pilot metrics for a secretariat: how complete and how timely the follow-up loop is."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from statistics import median

from sqlalchemy.orm import Session

from ..database import Approval, ApprovalState, Meeting
from . import approvals, ledger

KINDS = ("poruchenie", "action_item")
FINAL = (ApprovalState.APPROVED.value, ApprovalState.SIGNED.value)


@dataclass(frozen=True)
class PilotMetrics:
    instructions: int
    with_owner_and_deadline_pct: int | None
    overdue_of_open_pct: int | None
    median_hours_to_approved_minutes: float | None
    approved_minutes: int


def _pct(part: int, whole: int) -> int | None:
    return round(100 * part / whole) if whole else None


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def pilot_metrics(db: Session, org_id: str) -> PilotMetrics:
    # shortcut: owner/deadline completeness is read from current state; a per-field edit history
    # (to measure "within 24 h of the meeting") arrives with the record edit feature.
    # shortcut: numbers cover the newest MAX_LIMIT records and what the viewer may see; org-wide KPI needs an admin-only query
    records = ledger.list_records(db, org_id, kinds=KINDS, limit=ledger.MAX_LIMIT)
    open_records = [r for r in records if r.status in ledger.OPEN_STATUSES[r.kind]]
    complete = sum(bool(r.owner_name) and bool(r.due_date) for r in records)
    rows = (
        db.query(Approval, Meeting)
        .join(Meeting, Meeting.id == Approval.artifact_id)
        .filter(
            Approval.org_id == org_id,
            Approval.artifact_type == approvals.MINUTES,
            Approval.language == approvals.ORIGINAL,
            Approval.state.in_(FINAL),
            Approval.approved_at.isnot(None),
        )
        .all()
    )
    first: dict[str, float] = {}  # earliest approval per meeting, so re-approvals do not count twice
    for a, m in sorted(rows, key=lambda r: r[0].approved_at):
        start = m.actual_end or m.scheduled_end or m.created_at
        if start:
            first.setdefault(m.id, (_utc(a.approved_at) - _utc(start)).total_seconds() / 3600)
    hours = list(first.values())
    return PilotMetrics(
        instructions=len(records),
        with_owner_and_deadline_pct=_pct(complete, len(records)),
        overdue_of_open_pct=_pct(sum(r.overdue for r in open_records), len(open_records)),
        median_hours_to_approved_minutes=round(median(hours), 1) if hours else None,
        approved_minutes=len(hours),
    )
