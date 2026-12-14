"""Legal hold API. Routes translate HTTP to ``backend.meetings.legal_hold``."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import Meeting, UserRole
from ..meetings import legal_hold
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/meetings", tags=["legal-hold"])


class HoldIn(BaseModel):
    reason: str = Field(min_length=1, max_length=500)
    placed_by: str = Field(min_length=1, max_length=200)


class HoldOut(BaseModel):
    held: bool
    reason: str | None = None
    placed_by: str | None = None
    placed_at: datetime | None = None


def _out(meeting: Meeting) -> HoldOut:
    return HoldOut(
        held=meeting.legal_hold_at is not None,
        reason=meeting.legal_hold_reason,
        placed_by=meeting.legal_hold_by,
        placed_at=meeting.legal_hold_at,
    )


def _meeting(db: Session, meeting_id: str, *, admin: bool = False) -> Meeting:
    actor = db.info["actor"]
    if admin and actor.user_id is not None and actor.role != UserRole.ADMIN.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an administrator can place or release a legal hold")
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Meeting {meeting_id} not found")
    return meeting


@router.get("/{meeting_id}/legal-hold", response_model=HoldOut)
async def get_hold(meeting_id: str, db: Session = Depends(get_db)) -> HoldOut:
    return _out(_meeting(db, meeting_id))


@router.put("/{meeting_id}/legal-hold", response_model=HoldOut)
async def place_hold(meeting_id: str, body: HoldIn, db: Session = Depends(get_db)) -> HoldOut:
    try:
        return _out(
            legal_hold.place(db, _meeting(db, meeting_id, admin=True), reason=body.reason, placed_by=body.placed_by)
        )
    except legal_hold.LegalHoldError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc


@router.delete("/{meeting_id}/legal-hold", response_model=HoldOut)
async def release_hold(meeting_id: str, db: Session = Depends(get_db)) -> HoldOut:
    return _out(legal_hold.release(db, _meeting(db, meeting_id, admin=True)))
