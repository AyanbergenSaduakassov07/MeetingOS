"""My work home and global search. Routes only translate HTTP to ``backend.meetings.my_work``."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..meetings import my_work
from .ledger import RecordOut
from .scoping import request_db as get_db

router = APIRouter(tags=["my-work"])


class PersonOut(BaseModel):
    id: str
    name: str | None = None
    is_active: bool = True


class ApprovalPendingOut(BaseModel):
    id: str
    meeting_id: str
    meeting_title: str | None = None
    language: str
    version: int
    created_at: str | None = None


class TodayMeetingOut(BaseModel):
    id: str
    title: str
    starts_at: str | None = None


class MyWorkOut(BaseModel):
    person: PersonOut | None = None
    people: list[PersonOut] = []
    owe: list[RecordOut] = []
    waiting: list[RecordOut] = []
    approvals: list[ApprovalPendingOut] = []
    today: list[TodayMeetingOut] = []


class SearchHitOut(BaseModel):
    type: str
    id: str
    label: str
    kind: str | None = None
    meeting_id: str | None = None


@router.get("/api/my-work", response_model=MyWorkOut)
async def get_my_work(
    owner: str | None = Query(None, description="Person id; defaults to the signed-in user."),
    db: Session = Depends(get_db),
) -> MyWorkOut:
    actor = db.info["actor"]
    result = my_work.my_work(db, actor.org_id, owner or actor.user_id)
    return MyWorkOut(
        person=PersonOut(**vars(result.person)) if result.person else None,
        people=[PersonOut(**vars(p)) for p in result.people],
        owe=[RecordOut(**vars(r)) for r in result.owe],
        waiting=[RecordOut(**vars(r)) for r in result.waiting],
        approvals=[ApprovalPendingOut(**vars(a)) for a in result.approvals],
        today=[TodayMeetingOut(**vars(m)) for m in result.today],
    )


@router.get("/api/search", response_model=list[SearchHitOut])
async def global_search(
    q: str = Query(..., max_length=200),
    db: Session = Depends(get_db),
) -> list[SearchHitOut]:
    return [SearchHitOut(**vars(hit)) for hit in my_work.search(db, db.info["actor"].org_id, q)]
