"""Handover pack: what a person leaves open, and moving it to someone else in one action."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from ..database import User
from . import ledger


class HandoverError(ValueError):
    """The hand-over target is not valid."""


@dataclass(frozen=True)
class HandoverPack:
    person_id: str
    person_name: str
    open_records: list[ledger.RecordView]
    counterparties: list[str] = field(default_factory=list)
    key_quotes: list[str] = field(default_factory=list)


MAX_QUOTES = 10


def _person(db: Session, org_id: str, user_id: str) -> User:
    user = db.query(User).filter(User.id == user_id, User.org_id == org_id).one_or_none()
    if user is None:
        raise HandoverError("Person not found in this organisation")
    return user


def _open_records(db: Session, org_id: str, user_id: str) -> list[ledger.RecordView]:
    """Filter on status inside the query: the ledger cap applies after filtering, so closed records cannot hide open ones."""
    found: list[ledger.RecordView] = []
    for kind in ledger.ALL_KINDS:
        for status in sorted(ledger.OPEN_STATUSES[kind]):
            views = ledger.list_records(
                db, org_id, kinds=(kind,), status=status, owner_id=user_id, limit=ledger.MAX_LIMIT
            )
            if (
                len(views) >= ledger.MAX_LIMIT
            ):  # shortcut: refuse rather than move part of a huge pack; page in SQL if it happens
                raise HandoverError(f"More than {ledger.MAX_LIMIT} open {kind} records: split the handover")
            found.extend(views)
    return found


def build_pack(db: Session, org_id: str, user_id: str) -> HandoverPack:
    person = _person(db, org_id, user_id)
    records = _open_records(db, org_id, user_id)
    counterparties = sorted({v.counterparty for v in records if v.counterparty})
    quotes = [v.quote for v in records if v.quote][:MAX_QUOTES]
    return HandoverPack(user_id, person.full_name or person.email, records, counterparties, quotes)


def reassign(db: Session, org_id: str, from_user_id: str, to_user_id: str, *, actor_id: str | None = None) -> int:
    """Move every open record of one person to another in a single transaction; returns how many moved."""
    if from_user_id == to_user_id:
        raise HandoverError("Choose a different person to hand over to")
    source, target = _person(db, org_id, from_user_id), _person(db, org_id, to_user_id)
    if not target.is_active:
        raise HandoverError("The new owner's account is not active")
    records = _open_records(db, org_id, from_user_id)
    reason = f"handover {source.id} -> {target.id} ({source.full_name or source.email} -> {target.full_name or target.email})"
    try:
        for record in records:
            ledger.set_owner(
                db, org_id, record.kind, record.id, to_user_id, actor_id=actor_id, reason=reason, commit=False
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(records)
