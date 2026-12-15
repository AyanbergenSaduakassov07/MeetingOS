"""Push a ledger record into an external system, once."""

from __future__ import annotations

import os
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ..database.models import ExternalLink, User
from ..meetings import ledger
from .base import Connector, ConnectorError, TaskPayload


def _description(view: ledger.RecordView) -> str:
    parts = [view.text]
    if view.quote:
        parts.append(f"Quote: «{view.quote}»")
    base = os.environ.get("SAIDKEEP_PUBLIC_URL", "").rstrip("/")
    if base and view.meeting_id:
        parts.append(f"Source: {base}/meetings/{view.meeting_id}")
    return "\n\n".join(parts)


def push_record(db: Session, org_id: str, kind: str, record_id: str, connector: Connector) -> ExternalLink:
    """Create the external task, or update it if this record was pushed before."""
    view = ledger.get_record(db, org_id, kind, record_id)
    owner = db.get(User, view.owner_id) if view.owner_id else None
    task = TaskPayload(
        title=view.text[:200],
        description=_description(view),
        deadline=view.due_date,
        responsible_email=owner.email if owner else None,
    )
    link = (
        db.query(ExternalLink)
        .filter_by(org_id=org_id, system=connector.system, record_kind=kind, record_id=record_id)
        .one_or_none()
    )
    try:
        external_id = connector.push_task(task, link.external_id if link else None)
    except ConnectorError as exc:
        if link:
            link.error = str(exc)[:500]
            db.commit()
        raise
    if link is None:
        link = ExternalLink(
            org_id=org_id, system=connector.system, record_kind=kind, record_id=record_id, external_id=external_id
        )
        db.add(link)
    link.external_id, link.error, link.last_sync = external_id, None, datetime.now(UTC)
    db.commit()
    return link
