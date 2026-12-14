"""Approval API: save edited minutes, send for review, approve, sign.

Routes only translate HTTP to ``backend.meetings.approvals`` calls.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import Meeting
from ..meetings import approvals
from ..meetings.audit import AccessEvent
from ..meetings.board import render_minutes, to_markdown
from .scoping import actor_name, request_db as get_db, require_admin

router = APIRouter(tags=["approvals"])

MAX_TEXT = 200_000


class ApprovalOut(BaseModel):
    id: str
    artifact_type: str
    artifact_id: str
    language: str
    version: int
    state: str
    text: str
    ai_draft: str
    reviewers: list[str] = []
    approver_name: str | None = None
    comment: str | None = None
    approved_at: datetime | None = None
    approved_sha256: str | None = None
    translation_of_id: str | None = None
    label: str = ""

    @classmethod
    def of(cls, row) -> ApprovalOut:
        out = cls.model_validate(row, from_attributes=True)
        out.reviewers = list(row.reviewers or [])
        out.label = approvals.label(row)
        return out


class DraftIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    language: str = Field(default=approvals.ORIGINAL, max_length=20)
    translation_of_id: str | None = None


class ReviewIn(BaseModel):
    reviewers: list[str] = Field(min_length=1, max_length=20)


class ApproveIn(BaseModel):
    approver_name: str = Field(min_length=1, max_length=200)
    comment: str | None = Field(default=None, max_length=4000)


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except approvals.ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except approvals.ApprovalError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


def _meeting(db: Session, meeting_id: str) -> Meeting:
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if meeting is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Meeting {meeting_id} not found")
    return meeting


@router.put("/api/meetings/{meeting_id}/minutes/draft", response_model=ApprovalOut)
async def save_minutes_draft(meeting_id: str, body: DraftIn, db: Session = Depends(get_db)) -> ApprovalOut:
    meeting = _meeting(db, meeting_id)
    ai_text = to_markdown(render_minutes(db, meeting.id)) if body.language == approvals.ORIGINAL else None
    row = _call(
        approvals.save_draft,
        db,
        meeting.org_id,
        meeting.id,
        body.text,
        language=body.language,
        translation_of_id=body.translation_of_id,
        ai_draft=ai_text,
    )
    return ApprovalOut.of(row)


@router.get("/api/meetings/{meeting_id}/minutes/versions", response_model=list[ApprovalOut])
async def minutes_versions(meeting_id: str, db: Session = Depends(get_db)) -> list[ApprovalOut]:
    _meeting(db, meeting_id)
    rows = approvals.versions(db, meeting_id)
    return [ApprovalOut.of(row) for row in rows]


@router.post("/api/approvals/{approval_id}/review", response_model=ApprovalOut)
async def send_for_review(approval_id: str, body: ReviewIn, db: Session = Depends(get_db)) -> ApprovalOut:
    return ApprovalOut.of(_call(approvals.submit_for_review, db, approval_id, body.reviewers))


@router.post("/api/approvals/{approval_id}/approve", response_model=ApprovalOut)
async def approve(approval_id: str, body: ApproveIn, request: Request, db: Session = Depends(get_db)) -> ApprovalOut:
    # A signed-in user approves as themselves, never under a typed name.
    name = actor_name(db) or body.approver_name
    actor_id = db.info["actor"].user_id
    row = _call(approvals.approve, db, approval_id, approver_name=name, approver_id=actor_id, comment=body.comment)
    request.state.access_event = AccessEvent("approve", "approval", approval_id)
    return ApprovalOut.of(row)


@router.post("/api/approvals/{approval_id}/sign", response_model=ApprovalOut)
async def sign(approval_id: str, request: Request, db: Session = Depends(get_db)) -> ApprovalOut:
    require_admin(db, "Only an administrator can sign minutes")
    row = _call(approvals.sign, db, approval_id)
    request.state.access_event = AccessEvent("sign", "approval", approval_id)
    return ApprovalOut.of(row)
