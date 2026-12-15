"""Account sessions, one-time sign-in links, and personal API tokens."""

from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from ..auth import LoginRequest, current_org_user, session_cookie
from ..database import new_session
from ..database.models import UserRole
from ..meetings.accounts import (
    OrgUser,
    credential_actor,
    issue_credential,
    list_tokens,
    password_actor,
    revoke_credential,
    teams_enabled,
)
from ..meetings.audit import AuditAction, list_access
from ..meetings.magic_links import magic_link_configured, send_magic_link
from ..meetings.telegram_bot import new_link_code, unlink_user
from .limits import limit_login

router = APIRouter(tags=["accounts"])


def _open_session(payload: LoginRequest | str) -> str | None:
    with new_session() as db:
        if isinstance(payload, str):
            actor = credential_actor(db, payload, "magic")
        else:
            actor = password_actor(db, payload.organization, payload.email, payload.password)
        if actor is None:
            return None
        _, token = issue_credential(db, actor.org_id, actor.user_id, "session")
        db.commit()
        return token


async def password_login(payload: LoginRequest, request: Request) -> Response:
    await limit_login(request)
    if not (payload.organization and payload.email and payload.password):
        raise HTTPException(422, "Organization, email and password are required.")
    token = await run_in_threadpool(_open_session, payload)
    if token is None:
        raise HTTPException(401, "Invalid sign-in details.")
    return session_cookie(request, token)


class MagicRequest(BaseModel):
    organization: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)


class MagicConsume(BaseModel):
    token: str = Field(min_length=1, max_length=128)


@router.post("/api/session/magic", status_code=202)
async def request_magic_link(payload: MagicRequest, tasks: BackgroundTasks, request: Request) -> Response:
    await limit_login(request)
    if not teams_enabled() or not magic_link_configured():
        raise HTTPException(503, "Email sign-in is unavailable.")
    tasks.add_task(send_magic_link, payload.organization, payload.email)
    return Response(status_code=202)


@router.post("/api/session/magic/consume", status_code=204)
async def consume_magic_link(payload: MagicConsume, request: Request) -> Response:
    await limit_login(request)
    if not teams_enabled():
        raise HTTPException(404, "Account sign-in is unavailable.")
    token = await run_in_threadpool(_open_session, payload.token)
    if token is None:
        raise HTTPException(401, "Sign-in link is invalid or expired.")
    return session_cookie(request, token)


def account(actor: OrgUser = Depends(current_org_user)) -> OrgUser:
    if actor.user_id is None:
        raise HTTPException(404, "Account tokens are available in Teams mode.")
    return actor


@router.get("/api/session/tokens", response_model=list[str])
def get_tokens(actor: OrgUser = Depends(account)) -> list[str]:
    with new_session() as db:
        return list_tokens(db, actor)


@router.post("/api/session/tokens", status_code=201)
def new_token(request: Request, actor: OrgUser = Depends(account)) -> dict[str, str]:
    if "authorization" in request.headers:
        raise HTTPException(403, "Use a browser session to issue an API token.")
    with new_session() as db:
        identifier, token = issue_credential(db, actor.org_id, actor.user_id, "api")
        db.commit()
    return {"id": identifier, "token": token}


@router.post("/api/session/telegram-link", status_code=201)
def telegram_link(request: Request, actor: OrgUser = Depends(account)) -> dict[str, str]:
    """One-time code (15 min) to send to the bot as ``/start <code>``; browser sessions only."""
    if "authorization" in request.headers:
        raise HTTPException(403, "Use a browser session to link Telegram.")
    return {"code": new_link_code(actor)}


@router.delete("/api/session/telegram-link", status_code=204)
def telegram_unlink(request: Request, actor: OrgUser = Depends(account)) -> Response:
    if "authorization" in request.headers:
        raise HTTPException(403, "Use a browser session to unlink Telegram.")
    unlink_user(actor.user_id)
    return Response(status_code=204)


@router.delete("/api/session/tokens/{token_id}", status_code=204)
def delete_token(token_id: str, actor: OrgUser = Depends(account)) -> Response:
    with new_session() as db:
        if not revoke_credential(db, actor, token_id, "api"):
            raise HTTPException(404, "Token not found.")
        db.commit()
    return Response(status_code=204)


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str | None
    actor: str
    object_type: str
    object_id: str | None
    action: AuditAction
    ip: str | None
    at: datetime


@router.get("/api/audit", response_model=list[AuditOut])
def get_audit(
    action: AuditAction | None = None,
    object_id: str | None = Query(None, max_length=200),
    user_id: str | None = Query(None, max_length=200),
    since: datetime | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    actor: OrgUser = Depends(current_org_user),
):
    if actor.role != UserRole.ADMIN.value:
        raise HTTPException(403, "Administrator access required.")
    return list_access(
        actor.org_id, action=action, object_id=object_id, user_id=user_id, since=since, offset=offset, limit=limit
    )
