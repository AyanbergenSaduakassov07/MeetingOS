"""Agent run log. GET only; admins and auditors read it (the shared-key actor counts as admin)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import UserRole
from ..meetings import agent_runs
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/agent-runs", tags=["agents"])
READERS = {UserRole.ADMIN.value, UserRole.AUDITOR.value}


@router.get("")
async def list_agent_runs(
    agent: str | None = None, limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)
) -> list[dict]:
    actor = db.info["actor"]
    if actor.user_id is not None and actor.role not in READERS:
        raise HTTPException(403, "Only administrators and auditors can read the agent log")
    rows = agent_runs.list_runs(db, actor.org_id, agent=agent, limit=limit)
    return [
        {
            "id": r.id,
            "agent": r.agent,
            "action": r.action,
            "trigger_kind": r.trigger_kind,
            "trigger_id": r.trigger_id,
            "target_user_id": r.target_user_id,
            "approver_id": r.approver_id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
