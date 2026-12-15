# ruff: noqa: RUF002
"""Execution report (справка об исполнении). GET only; routes translate HTTP to the service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from ..meetings import execution_report as report
from ..meetings.ledger import LedgerError
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/reports", tags=["reports"])
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _day(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
        return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    except ValueError as exc:
        raise HTTPException(422, f"{value!r} is not an ISO date") from exc


@router.get("/execution")
async def execution(
    start: str,
    end: str,
    language: str = Query("en", pattern="^(en|ru|kk)$"),
    fmt: str = Query("md", pattern="^(md|docx)$"),
    meeting_id: str | None = None,
    db: Session = Depends(get_db),
) -> Response:
    try:
        built = report.build_report(
            db, db.info["actor"].org_id, _day(start), _day(end) + timedelta(days=1), meeting_id=meeting_id
        )
    except LedgerError as exc:
        raise HTTPException(422, str(exc)) from exc
    if fmt == "docx":
        headers = {"Content-Disposition": 'attachment; filename="execution-report.docx"'}
        return Response(report.render_docx(built, language), media_type=DOCX, headers=headers)
    return Response(report.render_markdown(built, language), media_type="text/markdown; charset=utf-8")
