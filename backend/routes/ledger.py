"""Ledger API: every typed record, status changes with history, supersession, dissent.

Routes only translate HTTP to ``backend.meetings.ledger`` calls.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import Organization, get_db
from ..meetings import ledger

router = APIRouter(prefix="/api/ledger", tags=["ledger"])


class RecordOut(BaseModel):
    id: str
    kind: str
    text: str
    status: str
    priority: str | None = None
    owner_id: str | None = None
    owner_name: str | None = None
    counterparty: str | None = None
    due_date: str | None = None
    overdue: bool = False
    meeting_id: str | None = None
    meeting_title: str | None = None
    evidence_id: str | None = None
    quote: str | None = None
    quote_translation: str | None = None
    quote_translation_language: str | None = None
    verification_status: str | None = None
    start_ms: int | None = None
    supersedes_id: str | None = None
    dissent: list[dict] = []
    created_at: str | None = None


class RecordListOut(BaseModel):
    items: list[RecordOut] = []
    total: int = 0
    overdue_count: int = 0


class EventOut(BaseModel):
    id: str
    from_status: str | None = None
    to_status: str | None = None
    reason: str | None = None
    actor_id: str | None = None
    segment_id: str | None = None
    occurred_at: datetime


class StatusIn(BaseModel):
    status: str = Field(min_length=1, max_length=40)
    reason: str | None = Field(default=None, max_length=2000)
    segment_id: str | None = None


class SupersedeIn(BaseModel):
    new_id: str = Field(min_length=1)
    reason: str | None = Field(default=None, max_length=2000)


class DissentIn(BaseModel):
    speaker: str = Field(min_length=1, max_length=200)
    position: str = Field(min_length=1, max_length=4000)
    segment_id: str | None = None


def _org_id(db: Session, org_id: str | None) -> str:
    """Explicit org, else the single org. Replaced by caller identity once auth scoping lands (prompt 03)."""
    if org_id:
        if db.query(Organization).filter(Organization.id == org_id).first() is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
        return org_id
    orgs = db.query(Organization).limit(2).all()
    if len(orgs) != 1:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="org_id is required")
    return orgs[0].id


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ledger.RecordNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ledger.LedgerError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.get("", response_model=RecordListOut)
async def list_records(
    kind: list[str] | None = Query(None, description="Repeatable; any RecordKind value."),
    status_filter: str | None = Query(None, alias="status"),
    owner: str | None = Query(None),
    meeting_id: str | None = Query(None),
    counterparty: str | None = Query(None, max_length=200),
    overdue: bool | None = Query(None),
    org_id: str | None = Query(None),
    limit: int = Query(ledger.DEFAULT_LIMIT, ge=1, le=ledger.MAX_LIMIT),
    db: Session = Depends(get_db),
) -> RecordListOut:
    items = _call(
        ledger.list_records,
        db,
        _org_id(db, org_id),
        kinds=tuple(kind) if kind else None,
        status=status_filter,
        owner_id=owner,
        meeting_id=meeting_id,
        counterparty=counterparty,
        overdue=overdue,
        limit=limit,
    )
    return RecordListOut(
        items=[RecordOut(**vars(item)) for item in items],
        total=len(items),
        overdue_count=sum(1 for item in items if item.overdue),
    )


@router.get("/{kind}/{record_id}/events", response_model=list[EventOut])
async def record_events(
    kind: str, record_id: str, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> list[EventOut]:
    events = _call(ledger.record_history, db, _org_id(db, org_id), kind, record_id)
    return [EventOut.model_validate(event, from_attributes=True) for event in events]


@router.post("/{kind}/{record_id}/status", response_model=RecordOut)
async def change_status(
    kind: str, record_id: str, body: StatusIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    view = _call(
        ledger.update_status,
        db,
        _org_id(db, org_id),
        kind,
        record_id,
        body.status,
        reason=body.reason,
        segment_id=body.segment_id,
    )
    return RecordOut(**vars(view))


@router.post("/decision/{record_id}/supersede", response_model=RecordOut)
async def supersede_decision(
    record_id: str, body: SupersedeIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    view = _call(ledger.supersede, db, _org_id(db, org_id), record_id, body.new_id, reason=body.reason)
    return RecordOut(**vars(view))


@router.post("/decision/{record_id}/dissent", response_model=RecordOut)
async def add_dissent(
    record_id: str, body: DissentIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    view = _call(
        ledger.add_dissent,
        db,
        _org_id(db, org_id),
        record_id,
        body.speaker,
        body.position,
        segment_id=body.segment_id,
    )
    return RecordOut(**vars(view))
