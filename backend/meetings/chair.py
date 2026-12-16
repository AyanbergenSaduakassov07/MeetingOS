"""Chair mode: the decisions and поручения detected in a meeting, and the owner/deadline step before it closes.

No new table: the owner and deadline live on the record, and "confirmed" is a hash-chained
``RecordEvent`` (reason ``CHAIR_CONFIRMED``), so the confirmation is audited like any ledger edit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from ..database import ActionItem, Commitment, Decision, EvidenceCitation, Meeting, RecordEvent, TranscriptSegment, User
from . import consent, ledger

CHAIR_CONFIRMED = "chair_confirmed"
# model -> (kind, owner column, deadline column or None, text column)
_TRACKED = (
    (Decision, "decision", "decision_maker_id", None, "title"),
    (ActionItem, None, "assignee_id", "due_date", "title"),  # kind is the row's own: action_item / poruchenie
    (Commitment, "commitment", "committer_id", "due_date", "text"),
)


class ChairError(ValueError):
    """The confirmation is not valid (unknown owner, still incomplete)."""


class ChairNotFoundError(LookupError):
    pass


@dataclass
class ChairItem:
    id: str
    kind: str
    text: str
    owner_id: str | None
    deadline: datetime | None
    confirmed: bool
    missing: list[str] = field(default_factory=list)


def _gapped_evidence_ids(db: Session, meeting_id: str) -> set[str]:
    gaps = consent.list_gaps(db, meeting_id, db.query(Meeting.org_id).filter_by(id=meeting_id).scalar())
    if not gaps:
        return set()
    segments = [s for s in db.query(TranscriptSegment).filter_by(meeting_id=meeting_id) if consent.overlaps(gaps, s)]
    if not segments:
        return set()
    rows = db.query(EvidenceCitation.evidence_id).filter(EvidenceCitation.segment_id.in_([s.id for s in segments]))
    return {r.evidence_id for r in rows}


def _confirmed_ids(db: Session, org_id: str) -> set[str]:
    rows = db.query(RecordEvent.record_id).filter_by(org_id=org_id, reason=CHAIR_CONFIRMED)
    return {r.record_id for r in rows}


def _item(row, kind, owner_col, due_col, text_col, confirmed: set[str]) -> ChairItem:
    owner, due = getattr(row, owner_col), getattr(row, due_col) if due_col else None
    missing = [name for name, value, needed in (("owner", owner, True), ("deadline", due, bool(due_col))) if needed and not value]
    return ChairItem(row.id, kind or row.kind, getattr(row, text_col) or "", owner, due, row.id in confirmed, missing)


def list_items(db: Session, org_id: str, meeting_id: str) -> list[ChairItem]:
    hidden, confirmed = _gapped_evidence_ids(db, meeting_id), _confirmed_ids(db, org_id)
    items = []
    for model, kind, owner_col, due_col, text_col in _TRACKED:
        for row in db.query(model).filter_by(org_id=org_id, meeting_id=meeting_id).order_by(model.created_at):
            if row.evidence_id not in hidden:  # off-the-record material is never shown
                items.append(_item(row, kind, owner_col, due_col, text_col, confirmed))
    return items


def unconfirmed(db: Session, org_id: str, meeting_id: str) -> list[ChairItem]:
    """Items the chair has not confirmed yet; the close step must refuse or warn while this is non-empty."""
    return [i for i in list_items(db, org_id, meeting_id) if not i.confirmed]


def confirm(
    db: Session,
    org_id: str,
    meeting_id: str,
    record_id: str,
    owner_id: str | None,
    deadline: datetime | None,
    actor_id: str | None,
) -> ChairItem:
    """Set owner/deadline (either may be omitted if already set) and mark the record confirmed."""
    for model, kind, owner_col, due_col, text_col in _TRACKED:
        row = db.query(model).filter_by(id=record_id, org_id=org_id, meeting_id=meeting_id).first()
        if row is not None:
            break
    else:
        raise ChairNotFoundError(f"No decision or commitment {record_id} in this meeting")
    kind = kind or row.kind
    if owner_id and not db.query(User.id).filter_by(id=owner_id, org_id=org_id).first():
        raise ChairError("Unknown owner")
    if deadline is not None and not due_col:
        raise ChairError("A decision has no deadline")
    if owner_id:
        ledger.set_owner(db, org_id, kind, record_id, owner_id, actor_id=actor_id, reason="chair", commit=False)
    if deadline is not None:
        setattr(row, due_col, deadline)
    item = _item(row, kind, owner_col, due_col, text_col, {record_id})
    if item.missing:
        db.rollback()
        raise ChairError(f"Still missing: {', '.join(item.missing)}")
    ledger._log(db, org_id, kind, record_id, actor_id=actor_id, from_status=row.status, to_status=row.status, reason=CHAIR_CONFIRMED)
    db.commit()
    return item
