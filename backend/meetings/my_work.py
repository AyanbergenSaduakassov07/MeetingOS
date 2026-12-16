""" "My work" home and global search: read-only views over the ledger.

My work answers three questions for one person: what do I owe, what is owed to
me, and what waits for my approval. Search finds records, meetings, people and
counterparties by text. Both are scoped to one org; callers pass the org id.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from ..database import (
    NOTE_KINDS,
    ActionItem,
    Approval,
    ApprovalState,
    Commitment,
    Meeting,
    RecordKind,
    User,
)
from . import glossary, ledger

# Kinds a person can owe: tasks, поручения, promises and the open notes.
OWED_KINDS: tuple[str, ...] = (
    RecordKind.PORUCHENIE.value,
    RecordKind.ACTION_ITEM.value,
    RecordKind.COMMITMENT.value,
    *NOTE_KINDS,
)
SEARCH_LIMIT = 8
MIN_QUERY = 2


@dataclass
class Person:
    id: str
    name: str | None
    is_active: bool = True


@dataclass
class PendingApproval:
    id: str
    meeting_id: str
    meeting_title: str | None
    language: str
    version: int
    created_at: str | None


@dataclass
class TodayMeeting:
    id: str
    title: str
    starts_at: str | None


@dataclass
class MyWork:
    person: Person | None
    people: list[Person]
    owe: list[ledger.RecordView] = field(default_factory=list)
    waiting: list[ledger.RecordView] = field(default_factory=list)
    approvals: list[PendingApproval] = field(default_factory=list)
    today: list[TodayMeeting] = field(default_factory=list)


def _due_key(record: ledger.RecordView) -> tuple[bool, str]:
    """Overdue first, then nearest due date, undated last."""
    return (not record.overdue, record.due_date or "9999")


def _open(records: list[ledger.RecordView]) -> list[ledger.RecordView]:
    return sorted((r for r in records if r.status in ledger.OPEN_STATUSES[r.kind]), key=_due_key)


def _waiting(db: Session, org_id: str, person_id: str, now: datetime) -> list[ledger.RecordView]:
    """Поручения I issued to someone else, and promises made to me."""
    users = {u.id: u for u in db.query(User).filter(User.org_id == org_id).all()}
    meetings = {m.id: m for m in db.query(Meeting).filter(Meeting.org_id == org_id).all()}
    issued = (
        db.query(ActionItem)
        .options(selectinload(ActionItem.evidence))
        .filter(
            ActionItem.org_id == org_id,
            ActionItem.assigned_by_id == person_id,
            or_(ActionItem.assignee_id.is_(None), ActionItem.assignee_id != person_id),
        )
        .all()
    )
    promised = (
        db.query(Commitment)
        .options(selectinload(Commitment.evidence))
        .filter(Commitment.org_id == org_id, Commitment.committed_to_id == person_id)
        .all()
    )
    views = [ledger._view(row, row.kind, users, meetings, now) for row in issued]
    views += [ledger._view(row, RecordKind.COMMITMENT.value, users, meetings, now) for row in promised]
    return _open(views)


def _approvals(db: Session, org_id: str, person: User | None) -> list[PendingApproval]:
    """Minutes in review where this person is a reviewer, or no reviewer was named."""
    rows = (
        db.query(Approval)
        .filter(
            Approval.org_id == org_id,
            Approval.artifact_type == "minutes",
            Approval.state == ApprovalState.IN_REVIEW.value,
        )
        .order_by(Approval.created_at.desc())
        .all()
    )
    mine = {person.id, person.full_name, person.email} - {None} if person else set()
    rows = [r for r in rows if not r.reviewers or (mine & set(r.reviewers))]
    titles = dict(
        db.query(Meeting.id, Meeting.title)
        .filter(Meeting.org_id == org_id, Meeting.id.in_([r.artifact_id for r in rows]))
        .all()
    )
    return [
        PendingApproval(
            id=r.id,
            meeting_id=r.artifact_id,
            meeting_title=titles.get(r.artifact_id),
            language=r.language,
            version=r.version,
            created_at=ledger._iso(r.created_at),
        )
        for r in rows
    ]


def _today(db: Session, org_id: str, now: datetime) -> list[TodayMeeting]:
    # shortcut: "today" is the server's UTC day; use the viewer's timezone once accounts carry one.
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    rows = (
        db.query(Meeting)
        .filter(Meeting.org_id == org_id, Meeting.scheduled_start >= start, Meeting.scheduled_start < end)
        .order_by(Meeting.scheduled_start)
        .all()
    )
    return [TodayMeeting(id=m.id, title=m.title, starts_at=ledger._iso(m.scheduled_start)) for m in rows]


def my_work(db: Session, org_id: str, person_id: str | None, *, now: datetime | None = None) -> MyWork:
    """Everything one person owes, waits on and must approve. No person → only shared sections."""
    now = now or datetime.now(UTC)
    people = [
        Person(id=u.id, name=u.full_name, is_active=u.is_active is not False)
        for u in db.query(User).filter(User.org_id == org_id).order_by(User.full_name).all()
    ]
    person = db.query(User).filter(User.org_id == org_id, User.id == person_id).first() if person_id else None
    result = MyWork(
        person=Person(id=person.id, name=person.full_name) if person else None,
        people=people,
        approvals=_approvals(db, org_id, person),
        today=_today(db, org_id, now),
    )
    if person is None:
        return result
    owned = ledger.list_records(db, org_id, kinds=OWED_KINDS, owner_id=person.id, limit=ledger.MAX_LIMIT, now=now)
    result.owe = _open(owned)
    result.waiting = _waiting(db, org_id, person.id, now)
    return result


# ── search ────────────────────────────────────────────────────────────────


@dataclass
class SearchHit:
    type: str  # record | meeting | person | counterparty
    id: str
    label: str
    kind: str | None = None
    meeting_id: str | None = None


def search(db: Session, org_id: str, query: str, *, limit: int = SEARCH_LIMIT) -> list[SearchHit]:
    """Text search over one org's meetings, people, counterparties and records.

    Matching is Unicode casefold in Python: SQLite LIKE only folds ASCII, so "айгер" would miss "Айгерим".
    shortcut: loads the org's rows per search; move to FTS5 with a unicode61 tokenizer past ~10k records.
    """
    needle = query.strip().casefold()
    if len(needle) < MIN_QUERY:
        return []

    needles = glossary.expand_query(db, org_id, query)

    def hit(text: str | None) -> bool:
        return bool(text) and any(n in text.casefold() for n in needles)

    meetings = db.query(Meeting).filter(Meeting.org_id == org_id).order_by(Meeting.created_at.desc()).all()
    users = db.query(User).filter(User.org_id == org_id).order_by(User.full_name).all()
    records = ledger.list_records(db, org_id, limit=ledger.MAX_LIMIT)
    counterparties = sorted({r.counterparty for r in records if hit(r.counterparty)})
    return [
        *[
            SearchHit(type="record", id=r.id, label=r.text, kind=r.kind, meeting_id=r.meeting_id)
            for r in records
            if hit(r.text)
        ][:limit],
        *[SearchHit(type="meeting", id=m.id, label=m.title) for m in meetings if hit(m.title)][:limit],
        *[SearchHit(type="person", id=u.id, label=u.full_name) for u in users if hit(u.full_name) or hit(u.email)][
            :limit
        ],
        *[SearchHit(type="counterparty", id=name, label=name) for name in counterparties][:limit],
    ]
