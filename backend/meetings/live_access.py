"""Authorize live host and guest access against the meeting policy."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import new_session
from ..database.models import LiveSession, Meeting, UserRole, Visibility
from ..live import access
from .accounts import OrgUser
from .scope import require_owner, require_record, scoped_session


def live_host(db: Session, actor: OrgUser, session_id: str) -> LiveSession:
    live = require_record(db, LiveSession, session_id)
    meeting = require_record(db, Meeting, live.meeting_id)
    require_owner(actor, meeting.created_by_id)
    return live


def guest_org(session_id: str, token: str | None) -> OrgUser:
    with new_session() as db:
        if not access.token_valid(db, session_id, token):
            raise HTTPException(401, "This viewer link is invalid, expired or revoked.")
        org_id = db.scalar(
            select(LiveSession.org_id)
            .join(Meeting, (Meeting.id == LiveSession.meeting_id) & (Meeting.org_id == LiveSession.org_id))
            .where(
                LiveSession.id == session_id,
                Meeting.visibility != Visibility.PRIVATE.value,
                Meeting.source_acl_user_ids.is_(None),
            )
        )
    if org_id is None:
        raise HTTPException(404, "Live session not found")
    # A link holder is anonymous: read-only, never the admin default.
    return OrgUser(org_id, role=UserRole.AUDITOR.value)


def viewer_still_allowed(actor: OrgUser, session_id: str, token: str | None, guest: bool) -> bool:
    try:
        if guest:
            return guest_org(session_id, token).org_id == actor.org_id
        with scoped_session(actor) as db:
            return db.get(LiveSession, session_id) is not None
    except HTTPException:
        return False
