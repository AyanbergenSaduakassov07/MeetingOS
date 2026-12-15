"""Consent notice, participant consent log and off-the-record gaps."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from ..meetings import consent
from .scoping import request_db as get_db

router = APIRouter(tags=["consent"])


class NoticeOut(BaseModel):
    jurisdiction: str
    lang: str
    version: str
    text: str


class ConsentIn(BaseModel):
    notice_version: str = Field(min_length=1, max_length=64)
    granted: bool
    participant_name: str | None = Field(None, max_length=200)
    participant_email: str | None = Field(None, max_length=200)


class ConsentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str | None
    participant_name: str | None
    participant_email: str | None
    notice_version: str
    granted: bool
    created_at: datetime


class GapIn(BaseModel):
    start_s: float = Field(ge=0, allow_inf_nan=False)
    end_s: float = Field(gt=0, allow_inf_nan=False)
    reason: str | None = Field(None, max_length=200)


class GapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    start_s: float
    end_s: float
    reason: str | None
    created_by: str | None
    created_at: datetime


@router.get("/api/consent/notice", response_model=NoticeOut)
async def get_notice(jurisdiction: str = Query("default"), lang: str = Query("en")) -> dict[str, str]:
    return consent.notice_text(jurisdiction, lang)


@router.post("/api/meetings/{meeting_id}/consents", response_model=ConsentOut, status_code=201)
async def add_consent(meeting_id: str, body: ConsentIn, db: Session = Depends(get_db)):
    actor = db.info["actor"]
    try:
        return consent.record_consent(
            db,
            org_id=actor.org_id,
            meeting_id=meeting_id,
            recorded_by=actor.user_id,
            # Self-consent only: someone else's answer logged by the actor must not be attributed to the actor.
            user_id=None if body.participant_name or body.participant_email else actor.user_id,
            notice_version=body.notice_version,
            granted=body.granted,
            participant_name=body.participant_name,
            participant_email=body.participant_email,
        )
    except consent.ConsentError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/api/meetings/{meeting_id}/consents", response_model=list[ConsentOut])
async def get_consents(meeting_id: str, db: Session = Depends(get_db)):
    return consent.list_consents(db, meeting_id, db.info["actor"].org_id)


@router.post("/api/meetings/{meeting_id}/gaps", response_model=GapOut, status_code=201)
async def add_gap(meeting_id: str, body: GapIn, db: Session = Depends(get_db)):
    actor = db.info["actor"]
    try:
        return consent.add_gap(
            db,
            org_id=actor.org_id,
            meeting_id=meeting_id,
            start_s=body.start_s,
            end_s=body.end_s,
            reason=body.reason,
            created_by=actor.user_id,
        )
    except consent.ConsentError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/api/meetings/{meeting_id}/gaps", response_model=list[GapOut])
async def get_gaps(meeting_id: str, db: Session = Depends(get_db)):
    return consent.list_gaps(db, meeting_id, db.info["actor"].org_id)
