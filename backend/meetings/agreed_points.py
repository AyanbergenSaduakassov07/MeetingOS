"""Agreed points of a negotiation and the counterparty's token-scoped confirmation."""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database.models import AgreedPointConfirmation, AgreedPointSet, Meeting

TOKEN_TTL = timedelta(days=14)
MAX_CONFIRMATIONS = 20
AGREED_MAX_SETS = 200
STATUSES = ("confirmed", "commented")


class AgreedPointsError(ValueError):
    """The request is not valid."""


class AgreedPointsNotFoundError(LookupError):
    """Unknown or expired token, or an unknown meeting. Deliberately one error: no hint which."""


class ConfirmationLimitError(RuntimeError):
    """The set already holds the maximum number of confirmations."""


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def guest_url(token: str) -> str:
    return f"{os.environ.get('SAIDKEEP_PUBLIC_URL', '').rstrip('/')}/guest/agreed/{token}"


def _clean_points(points: list[dict]) -> list[dict]:
    if not points:
        raise AgreedPointsError("Add at least one agreed point")
    out = []
    for point in points:
        text = {lang: t.strip() for lang, t in (point.get("text") or {}).items() if isinstance(t, str) and t.strip()}
        if len(text) < 2:
            raise AgreedPointsError("Each point needs text in at least two languages")
        out.append({"id": str(uuid.uuid4()), "text": text})
    return out


def create_set(
    db: Session, org_id: str, meeting_id: str, points: list[dict], created_by: str | None
) -> tuple[AgreedPointSet, str]:
    """Create a set and return it with the raw token. The token is not stored and cannot be shown again."""
    if db.scalar(select(Meeting.id).where(Meeting.id == meeting_id, Meeting.org_id == org_id)) is None:
        raise AgreedPointsNotFoundError("Meeting not found")
    token = secrets.token_urlsafe(32)
    row = AgreedPointSet(
        org_id=org_id,
        meeting_id=meeting_id,
        points=_clean_points(points),
        token_hash=_hash(token),
        expires_at=datetime.now(UTC) + TOKEN_TTL,
        created_by=created_by,
    )
    db.add(row)
    db.commit()
    return row, token


def list_sets(db: Session, org_id: str, meeting_id: str) -> tuple[list[AgreedPointSet], bool]:
    query = (
        select(AgreedPointSet)
        .where(AgreedPointSet.org_id == org_id, AgreedPointSet.meeting_id == meeting_id)
        .order_by(AgreedPointSet.created_at.desc(), AgreedPointSet.id.desc())
        .limit(AGREED_MAX_SETS + 1)
    )
    rows = list(db.scalars(query))
    return rows[:AGREED_MAX_SETS], len(rows) > AGREED_MAX_SETS


def resolve(db: Session, token: str) -> AgreedPointSet:
    row = db.scalar(select(AgreedPointSet).where(AgreedPointSet.token_hash == _hash(token)))
    if row is None or row.revoked_at is not None or _aware(row.expires_at) <= datetime.now(UTC):
        raise AgreedPointsNotFoundError("Link not found")
    return row


def revoke(db: Session, org_id: str, meeting_id: str, set_id: str) -> AgreedPointSet:
    """Kill the guest link. Idempotent; confirmations stay readable to staff."""
    row = db.scalar(
        select(AgreedPointSet).where(
            AgreedPointSet.id == set_id, AgreedPointSet.meeting_id == meeting_id, AgreedPointSet.org_id == org_id
        )
    )
    if row is None:
        raise AgreedPointsNotFoundError("Set not found")
    if row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)
        db.commit()
    return row


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)  # SQLite returns naive datetimes


def confirmations(db: Session, set_id: str) -> list[AgreedPointConfirmation]:
    query = select(AgreedPointConfirmation).where(AgreedPointConfirmation.set_id == set_id)
    return list(db.scalars(query.order_by(AgreedPointConfirmation.created_at)))


def confirm(
    db: Session, token: str, point_id: str | None, status: str, comment: str | None, guest_name: str
) -> AgreedPointConfirmation:
    row = resolve(db, token)
    if status not in STATUSES:
        raise AgreedPointsError("Status must be confirmed or commented")
    if point_id is not None and point_id not in {p["id"] for p in row.points}:
        raise AgreedPointsError("Unknown point")
    if status == "commented" and not (comment or "").strip():
        raise AgreedPointsError("A comment needs text")
    name = guest_name.strip()
    if not name:
        raise AgreedPointsError("Name is required")
    if status == "confirmed":  # a repeat confirm (double click) must not use up the cap
        again = db.scalar(
            select(AgreedPointConfirmation).where(
                AgreedPointConfirmation.set_id == row.id,
                AgreedPointConfirmation.point_id.is_(point_id) if point_id is None else AgreedPointConfirmation.point_id == point_id,
                AgreedPointConfirmation.guest_name == name,
                AgreedPointConfirmation.status == "confirmed",
            )
        )
        if again is not None:
            return again
    count = db.scalar(select(func.count()).select_from(AgreedPointConfirmation).where(AgreedPointConfirmation.set_id == row.id))
    if count >= max(MAX_CONFIRMATIONS, len(row.points)):
        raise ConfirmationLimitError("Confirmation limit reached")
    item = AgreedPointConfirmation(
        set_id=row.id, point_id=point_id, status=status, comment=(comment or None), guest_name=name
    )
    db.add(item)
    db.commit()
    return item
