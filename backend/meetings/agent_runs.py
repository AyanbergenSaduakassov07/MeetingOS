"""Audit trail of automated actions: which agent did what, because of which record, for whom."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..database.models import AgentRun


def record_run(
    db: Session,
    org_id: str,
    agent: str,
    action: str,
    *,
    trigger_kind: str | None = None,
    trigger_id: str | None = None,
    target_user_id: str | None = None,
    approver_id: str | None = None,
) -> AgentRun:
    """Append one run. Commits with the caller's transaction, so a failed action leaves no row."""
    row = AgentRun(
        org_id=org_id,
        agent=agent,
        action=action,
        trigger_kind=trigger_kind,
        trigger_id=trigger_id,
        target_user_id=target_user_id,
        approver_id=approver_id,
    )
    db.add(row)
    return row


def list_runs(db: Session, org_id: str, *, agent: str | None = None, limit: int = 100) -> list[AgentRun]:
    query = db.query(AgentRun).filter(AgentRun.org_id == org_id)
    if agent:
        query = query.filter(AgentRun.agent == agent)
    return query.order_by(AgentRun.created_at.desc()).limit(max(1, min(limit, 500))).all()
