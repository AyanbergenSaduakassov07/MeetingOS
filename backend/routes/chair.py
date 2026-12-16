"""Chair mode API: list a meeting's decisions and поручения, confirm owner/deadline before closing."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..meetings import chair
from .scoping import request_db

router = APIRouter(tags=["chair"])


class ConfirmIn(BaseModel):
    record_id: str = Field(min_length=1, max_length=200)
    owner_id: str | None = Field(default=None, max_length=200)
    deadline: datetime | None = None


@router.get("/api/meetings/{meeting_id}/chair")
def get_chair(meeting_id: str, require_confirmed: bool = False, db: Session = Depends(request_db)) -> dict:
    org_id = db.info["actor"].org_id
    items = chair.list_items(db, org_id, meeting_id)
    pending = [i for i in items if not i.confirmed]
    if require_confirmed and pending:
        raise HTTPException(409, f"{len(pending)} item(s) need the chair's owner/deadline confirmation")
    return {"items": [asdict(i) for i in items], "unconfirmed": len(pending), "can_close": not pending}


@router.post("/api/meetings/{meeting_id}/chair/confirm")
def confirm(meeting_id: str, body: ConfirmIn, db: Session = Depends(request_db)) -> dict:
    actor = db.info["actor"]
    try:
        item = chair.confirm(db, actor.org_id, meeting_id, body.record_id, body.owner_id, body.deadline, actor.user_id)
    except chair.ChairNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except chair.ChairError as exc:
        raise HTTPException(422, str(exc)) from exc
    return asdict(item)
