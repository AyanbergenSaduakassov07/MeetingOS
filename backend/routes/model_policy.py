"""Org model routing policy: admins read and change it."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai import router as model_router
from .scoping import request_db as get_db, require_admin

router = APIRouter(tags=["model-policy"])


class PolicyIn(BaseModel):
    task: str
    policy: str
    model: str | None = None


class PolicyOut(BaseModel):
    task: str
    policy: str
    model: str | None = None


@router.get("/api/model-policy", response_model=list[PolicyOut])
async def get_policies(db: Session = Depends(get_db)) -> list[PolicyOut]:
    require_admin(db, "Only an administrator can view the model policy")
    policies = model_router.list_policies(db, db.info["actor"].org_id)
    return [PolicyOut(task=task, policy=r.policy, model=r.model) for task, r in policies.items()]


@router.put("/api/model-policy", response_model=PolicyOut)
async def put_policy(body: PolicyIn, db: Session = Depends(get_db)) -> PolicyOut:
    require_admin(db, "Only an administrator can change the model policy")
    try:
        r = model_router.set_policy(db, db.info["actor"].org_id, body.task, body.policy, body.model)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return PolicyOut(task=body.task, policy=r.policy, model=r.model)
