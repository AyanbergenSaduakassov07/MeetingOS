"""Ledger API: every typed record, status changes with history, supersession, dissent.

Routes only translate HTTP to ``backend.meetings.ledger`` calls.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import UserRole
from ..meetings import ledger
from .scoping import actor_name, ensure_record_open, request_db as get_db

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
    vague: list[str] = []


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
    """The caller's org. ``request_db`` already rejects an ``org_id`` query naming another org."""
    return db.info["actor"].org_id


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


@router.get("/{kind}/{record_id}/details", response_model=ledger.RecordDetails)
async def record_details(kind: str, record_id: str, db: Session = Depends(get_db)) -> ledger.RecordDetails:
    return _call(ledger.record_details, db, _org_id(db, None), kind, record_id)


class ChainEventOut(EventOut):
    seq: int | None = None
    hash: str | None = None


class ChainOut(BaseModel):
    """Evidence certificate for one record: its full history and whether the hash chain holds."""

    record_kind: str
    record_id: str
    valid: bool
    broken_at: int | None = None
    algorithm: str = "sha256"
    events: list[ChainEventOut]


@router.get("/{kind}/{record_id}/verify", response_model=ChainOut)
async def verify_record(
    kind: str, record_id: str, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> ChainOut:
    check = _call(ledger.verify_history, db, _org_id(db, org_id), kind, record_id)
    return ChainOut(
        record_kind=kind,
        record_id=record_id,
        valid=check.valid,
        broken_at=check.broken_at,
        events=[ChainEventOut.model_validate(e, from_attributes=True) for e in check.events],
    )


@router.post("/{kind}/{record_id}/status", response_model=RecordOut)
async def change_status(
    kind: str, record_id: str, body: StatusIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    if kind == "decision":  # assignees must still be able to mark work done after close
        ensure_record_open(db, kind, record_id)
    view = _call(
        ledger.update_status,
        db,
        _org_id(db, org_id),
        kind,
        record_id,
        body.status,
        actor_id=db.info["actor"].user_id,
        reason=body.reason,
        segment_id=body.segment_id,
    )
    return RecordOut(**vars(view))


@router.post("/{kind}/{record_id}/confirm-vague", response_model=RecordOut)
async def confirm_vague(
    kind: str, record_id: str, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    ensure_record_open(db, kind, record_id)
    org = _org_id(db, org_id)
    actor = db.info["actor"]
    is_admin = actor.user_id is None or actor.role == UserRole.ADMIN.value
    if not is_admin and not _call(ledger.may_confirm_vague, db, org, kind, record_id, actor_name(db)):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Only the chair (a named reviewer of the minutes) or an admin can confirm"
        )
    view = _call(ledger.confirm_vague, db, org, kind, record_id, actor_id=actor.user_id)
    return RecordOut(**vars(view))


@router.post("/decision/{record_id}/supersede", response_model=RecordOut)
async def supersede_decision(
    record_id: str, body: SupersedeIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    ensure_record_open(db, "decision", body.new_id)  # the superseding decision's meeting must be open
    view = _call(
        ledger.supersede,
        db,
        _org_id(db, org_id),
        record_id,
        body.new_id,
        actor_id=db.info["actor"].user_id,
        reason=body.reason,
    )
    return RecordOut(**vars(view))


@router.post("/decision/{record_id}/dissent", response_model=RecordOut)
async def add_dissent(
    record_id: str, body: DissentIn, org_id: str | None = Query(None), db: Session = Depends(get_db)
) -> RecordOut:
    ensure_record_open(db, "decision", record_id)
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
