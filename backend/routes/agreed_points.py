"""Agreed points: authenticated management and the token-scoped guest page."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import new_session
from ..database.models import AgreedPointSet, UserRole
from ..meetings import agreed_points as svc
from ..meetings.accounts import OrgUser
from ..meetings.audit import AccessEvent
from .limits import limit_live_view
from .scoping import ensure_meeting_open, request_db

router = APIRouter(prefix="/api/meetings/{meeting_id}/agreed-points", tags=["agreed-points"])
guest_router = APIRouter(prefix="/api/guest/agreed", tags=["agreed-points"])


class PointIn(BaseModel):
    text: dict[Annotated[str, Field(max_length=10)], Annotated[str, Field(max_length=2000)]] = Field(max_length=3)


class SetIn(BaseModel):
    points: list[PointIn] = Field(min_length=1, max_length=50)


class ConfirmIn(BaseModel):
    point_id: str | None = Field(default=None, max_length=100)
    status: str = Field(max_length=20)
    comment: str | None = Field(default=None, max_length=2000)
    guest_name: str = Field(min_length=1, max_length=200)


def _confirmations(db: Session, set_id: str) -> list[dict]:
    return [
        {"point_id": c.point_id, "status": c.status, "comment": c.comment, "guest_name": c.guest_name, "at": c.created_at}
        for c in svc.confirmations(db, set_id)
    ]


@router.post("", status_code=201)
async def create_set(meeting_id: str, body: SetIn, db: Session = Depends(request_db)) -> dict:
    ensure_meeting_open(db, meeting_id)
    actor = db.info["actor"]
    try:
        row, token = svc.create_set(db, actor.org_id, meeting_id, [p.model_dump() for p in body.points], actor.user_id)
    except svc.AgreedPointsNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except svc.AgreedPointsError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"set_id": row.id, "guest_url": svc.guest_url(token), "expires_at": row.expires_at, "points": row.points}


@router.get("")
async def list_sets(meeting_id: str, db: Session = Depends(request_db)) -> list[dict]:
    rows = db.scalars(select(AgreedPointSet).where(AgreedPointSet.meeting_id == meeting_id).order_by(AgreedPointSet.created_at))
    return [
        {"set_id": r.id, "points": r.points, "expires_at": r.expires_at, "revoked_at": r.revoked_at, "confirmations": _confirmations(db, r.id)}
        for r in rows
    ]


@router.post("/{set_id}/revoke")
async def revoke_set(request: Request, meeting_id: str, set_id: str, db: Session = Depends(request_db)) -> dict:
    try:
        row = svc.revoke(db, db.info["actor"].org_id, meeting_id, set_id)
    except svc.AgreedPointsNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    request.state.access_event = AccessEvent("revoke", "agreed_points", set_id)
    return {"set_id": row.id, "revoked_at": row.revoked_at}


def _audit(request: Request, row: AgreedPointSet, action: str) -> None:
    """Record the link holder's access against the set's org. They are anonymous and read-only."""
    request.state.org_user = OrgUser(row.org_id, role=UserRole.AUDITOR.value)
    request.state.guest = True
    request.state.access_event = AccessEvent(action, "agreed_points", row.id)  # type: ignore[arg-type]


@guest_router.get("/{token}", dependencies=[Depends(limit_live_view)])
async def guest_view(request: Request, token: str) -> dict:
    with new_session() as db:
        try:
            row = svc.resolve(db, token)
        except svc.AgreedPointsNotFoundError as exc:
            raise HTTPException(404, "Link not found") from exc
        _audit(request, row, "view")
        return {"points": row.points, "expires_at": row.expires_at, "confirmations": _confirmations(db, row.id)}


@guest_router.post("/{token}/confirm", status_code=201, dependencies=[Depends(limit_live_view)])
async def guest_confirm(request: Request, token: str, body: ConfirmIn) -> dict:
    with new_session() as db:
        try:
            item = svc.confirm(db, token, body.point_id, body.status, body.comment, body.guest_name)
        except svc.AgreedPointsNotFoundError as exc:
            raise HTTPException(404, "Link not found") from exc
        except svc.ConfirmationLimitError as exc:
            raise HTTPException(429, "confirmation_limit") from exc
        except svc.AgreedPointsError as exc:
            raise HTTPException(422, str(exc)) from exc
        # Load by id: a revoke between confirm and here must not turn a stored confirmation into a 500.
        _audit(request, db.get(AgreedPointSet, item.set_id), "confirm")
        return {"status": item.status, "at": item.created_at}
