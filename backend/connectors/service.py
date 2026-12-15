"""Push a ledger record into an external system, once."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database.models import ExternalLink, User
from ..meetings import ledger
from .base import Connector, ConnectorError, PushInProgressError, TaskPayload

PENDING_TTL = timedelta(minutes=5)  # shortcut: a reservation older than this is treated as a crashed push


def _description(view: ledger.RecordView) -> str:
    parts = [view.text]
    if view.quote:
        parts.append(f"Quote: «{view.quote}»")
    base = os.environ.get("SAIDKEEP_PUBLIC_URL", "").rstrip("/")
    if base and view.meeting_id:
        parts.append(f"Source: {base}/meetings/{view.meeting_id}")
    return "\n\n".join(parts)


def _deadline(iso: str | None) -> str | None:
    """An explicit UTC offset: SQLite hands datetimes back naive, and Bitrix would read them in the portal zone."""
    if not iso:
        return None
    parsed = datetime.fromisoformat(iso)
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).isoformat()


def _reserve(db: Session, org_id: str, system: str, kind: str, record_id: str) -> ExternalLink:
    """The one row per record is the lock: a concurrent push loses the insert and is refused, not duplicated."""
    link = (
        db.query(ExternalLink)
        .filter_by(org_id=org_id, system=system, record_kind=kind, record_id=record_id)
        .one_or_none()
    )
    if link is not None:
        last = link.last_sync if link.last_sync.tzinfo else link.last_sync.replace(tzinfo=UTC)
        if link.external_id is None and datetime.now(UTC) - last < PENDING_TTL:
            raise PushInProgressError("A push for this record is already running; try again shortly.")
        return link
    link = ExternalLink(org_id=org_id, system=system, record_kind=kind, record_id=record_id)
    db.add(link)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise PushInProgressError("A push for this record is already running; try again shortly.") from exc
    return link


def push_record(db: Session, org_id: str, kind: str, record_id: str, connector: Connector) -> ExternalLink:
    """Create the external task, or update it if this record was pushed before."""
    view = ledger.get_record(db, org_id, kind, record_id)
    owner = db.get(User, view.owner_id) if view.owner_id else None
    task = TaskPayload(
        title=view.text[:200],
        description=_description(view),
        deadline=_deadline(view.due_date),
        responsible_email=owner.email if owner else None,
    )
    link = _reserve(db, org_id, connector.system, kind, record_id)
    fresh = link.external_id is None
    try:
        external_id = connector.push_task(task, link.external_id)
    except ConnectorError as exc:
        # A refused or never-delivered create is safe to retry, so free the reservation; an ambiguous one may exist.
        if fresh and not exc.ambiguous:
            db.delete(link)
        else:
            link.error = str(exc)[:500]
        db.commit()
        raise
    link.external_id, link.error, link.last_sync = external_id, None, datetime.now(UTC)
    db.commit()
    return link
