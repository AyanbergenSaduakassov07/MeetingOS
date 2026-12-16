"""Chair mode API: list a meeting's decisions and поручения, confirm owner/deadline before closing."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import Meeting, UserRole
from ..meetings import chair, ledger
from ..meetings.audit import AccessEvent
from .scoping import actor_name, ensure_meeting_open, request_db

router = APIRouter(tags=["chair"])


class ConfirmIn(BaseModel):
    record_id: str = Field(min_length=1, max_length=200)
    owner_id: str | None = Field(default=None, max_length=200)
    deadline: datetime | None = None


@router.get("/api/meetings/{meeting_id}/chair")
def get_chair(meeting_id: str, require_confirmed: bool = False, db: Session = Depends(request_db)) -> dict:
    org_id = db.info["actor"].org_id
    items, truncated = chair.list_items(db, org_id, meeting_id)
    todo = chair.unconfirmed(db, org_id, meeting_id) if truncated else [i for i in items if not i.confirmed]
    pending = len(todo)
    if truncated:  # every visible slot stays actionable: unconfirmed first
        items = (todo + [i for i in items if i.confirmed])[: chair.CHAIR_MAX_ITEMS]
    if require_confirmed and pending:
        raise HTTPException(409, f"{pending} item(s) need the chair's owner/deadline confirmation")
    actor = db.info["actor"]
    meeting = db.get(Meeting, meeting_id)
    return {
        "items": [asdict(i) for i in items],
        "truncated": truncated,
        "unconfirmed": pending,
        "can_close": not pending,
        "can_force": _is_admin(actor),
        "closed_at": meeting.closed_at.isoformat() if meeting and meeting.closed_at else None,
    }


def _is_admin(actor) -> bool:
    return actor.user_id is None or actor.role == UserRole.ADMIN.value  # shared key acts as admin


def _may_confirm(db: Session, actor, meeting_id: str, record_id: str) -> bool:
    if actor.user_id is None or actor.role == UserRole.ADMIN.value:
        return True
    # action_item and poruchenie share a table but are looked up by their own kind
    for kind in ("decision", "action_item", "poruchenie", "commitment"):
        try:
            return ledger.may_confirm_vague(db, actor.org_id, kind, record_id, actor_name(db))
        except ledger.RecordNotFoundError:
            continue
    return False  # unknown record: a non-admin gets 403, which does not reveal whether the id exists


@router.post("/api/meetings/{meeting_id}/chair/confirm")
def confirm(meeting_id: str, body: ConfirmIn, db: Session = Depends(request_db)) -> dict:
    ensure_meeting_open(db, meeting_id)
    actor = db.info["actor"]
    if not _may_confirm(db, actor, meeting_id, body.record_id):
        raise HTTPException(403, "Only the chair (a named reviewer of the minutes) or an admin can confirm")
    try:
        item = chair.confirm(db, actor.org_id, meeting_id, body.record_id, body.owner_id, body.deadline, actor.user_id)
    except chair.ChairNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except chair.ChairError as exc:
        raise HTTPException(422, str(exc)) from exc
    return asdict(item)


class CloseIn(BaseModel):
    force: bool = False


@router.post("/api/meetings/{meeting_id}/close")
def close_meeting(meeting_id: str, request: Request, body: CloseIn | None = None, db: Session = Depends(request_db)):
    """Finalize a meeting. Meetings are already `completed` by processing, so this only stamps `closed_at`."""
    actor = db.info["actor"]
    force = bool(body and body.force)
    meeting = db.get(Meeting, meeting_id)
    is_admin = _is_admin(actor)
    if force and not is_admin:
        raise HTTPException(403, "Only an administrator can close a meeting with unconfirmed items")
    # A meeting with created_by_id NULL has no organiser, so only an admin can close it.
    if not is_admin and meeting.created_by_id != actor.user_id:
        raise HTTPException(403, "Only the organiser or an administrator can close this meeting")
    if meeting.closed_at is None:
        pending = chair.unconfirmed(db, actor.org_id, meeting_id)
        if pending and not force:
            body = {"detail": "chair_unconfirmed", "unconfirmed": [asdict(i) for i in pending]}
            return JSONResponse(jsonable_encoder(body), status_code=409)
        # Conditional update: of two concurrent closers only one stamps and audits.
        won = (
            db.query(Meeting)
            .filter(Meeting.id == meeting_id, Meeting.closed_at.is_(None))
            .update({"closed_at": datetime.now(UTC)}, synchronize_session=False)
            == 1
        )
        db.commit()
        db.refresh(meeting)
        if won:
            request.state.access_event = AccessEvent("close_forced" if pending else "close", "meeting", meeting_id)
    return {"meeting_id": meeting_id, "closed_at": meeting.closed_at.isoformat()}


@router.post("/api/meetings/{meeting_id}/reopen")
def reopen_meeting(meeting_id: str, request: Request, db: Session = Depends(request_db)):
    """Admin only: clear ``closed_at`` so records can change again. No-op when not closed."""
    meeting = db.get(Meeting, meeting_id)
    if not _is_admin(db.info["actor"]):
        raise HTTPException(403, "Only an administrator can reopen a meeting")
    if meeting.closed_at is not None:
        # Conditional update: of two concurrent reopeners only one audits.
        won = (
            db.query(Meeting)
            .filter(Meeting.id == meeting_id, Meeting.closed_at.is_not(None))
            .update({"closed_at": None}, synchronize_session=False)
            == 1
        )
        db.commit()
        if won:
            request.state.access_event = AccessEvent("reopen", "meeting", meeting_id)
    return {"meeting_id": meeting_id, "closed_at": None}
