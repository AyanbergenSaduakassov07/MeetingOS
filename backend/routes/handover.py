"""Handover pack for a departing person, admin only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..meetings import handover
from ..meetings.audit import AccessEvent
from .scoping import request_db as get_db, require_admin

router = APIRouter(tags=["handover"])


class ReassignIn(BaseModel):
    to_user_id: str


@router.get("/api/people/{person_id}/handover")
async def pack(person_id: str, db: Session = Depends(get_db)) -> dict:
    require_admin(db, "Only an administrator can open a handover pack")
    try:
        built = handover.build_pack(db, db.info["actor"].org_id, person_id)
    except handover.HandoverError as exc:
        raise HTTPException(404, str(exc)) from exc
    return {
        "person_id": built.person_id,
        "person_name": built.person_name,
        "open_records": [vars(record) for record in built.open_records],
        "counterparties": built.counterparties,
        "key_quotes": built.key_quotes,
    }


@router.post("/api/people/{person_id}/handover")
async def reassign(person_id: str, body: ReassignIn, request: Request, db: Session = Depends(get_db)) -> dict:
    require_admin(db, "Only an administrator can hand over a person's work")
    actor = db.info["actor"]
    try:
        moved = handover.reassign(db, actor.org_id, person_id, body.to_user_id, actor_id=actor.user_id)
    except handover.HandoverError as exc:
        raise HTTPException(422, str(exc)) from exc
    request.state.access_event = AccessEvent("handover", "person", person_id)
    return {"moved": moved}
