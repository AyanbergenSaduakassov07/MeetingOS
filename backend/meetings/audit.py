"""Append access events and query the organization audit trail."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.engine import Engine

from ..database import new_session
from ..database.models import AuditLog
from .accounts import OrgUser

AuditAction = Literal["view", "listen", "export", "approve", "sign", "push", "configure", "handover", "confirm", "revoke", "close", "close_forced", "reopen"]


@dataclass(frozen=True)
class AccessEvent:
    action: AuditAction
    object_type: str
    object_id: str | None = None


def install_audit_guards(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TRIGGER IF NOT EXISTS audit_log_no_update BEFORE UPDATE ON audit_log "
            "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER IF NOT EXISTS audit_log_no_delete BEFORE DELETE ON audit_log "
            "BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END"
        )


def record_access(actor: OrgUser, event: AccessEvent, ip: str | None, *, guest: bool = False) -> None:
    with new_session() as db:
        db.add(
            AuditLog(
                org_id=actor.org_id,
                user_id=actor.user_id,
                actor="guest" if guest else "account" if actor.user_id else "shared-key",
                object_type=event.object_type,
                object_id=event.object_id,
                action=event.action,
                ip=ip,
            )
        )
        db.commit()


def list_access(
    org_id: str,
    *,
    action: AuditAction | None,
    object_id: str | None,
    user_id: str | None,
    since: datetime | None,
    offset: int,
    limit: int,
) -> list[AuditLog]:
    with new_session() as db:
        query = select(AuditLog).where(AuditLog.org_id == org_id)
        if action:
            query = query.where(AuditLog.action == action)
        if object_id:
            query = query.where(AuditLog.object_id == object_id)
        if user_id:
            query = query.where(AuditLog.user_id == user_id)
        if since:
            query = query.where(AuditLog.at >= since)
        return list(db.scalars(query.order_by(AuditLog.at.desc(), AuditLog.id.desc()).offset(offset).limit(limit)))
