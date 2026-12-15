"""Saidkeep tools for MCP clients (Claude Code, Cursor, any MCP host).

Reads are open to any authenticated user. The one write, `update_record_status`,
needs a role that can write and is recorded in the hash-chained record history
under the caller. Nothing creates or deletes. Each tool is a thin call into the same service layer
the REST API uses, so behaviour and safeguards match the web UI exactly.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_request

from ..auth import current_org_user
from ..database import Meeting, new_session
from ..meetings import ledger
from ..meetings.accounts import legacy_actor, teams_enabled
from ..meetings.audit import AccessEvent, record_access
from ..meetings.commitments import list_commitments
from ..meetings.prepare import assemble_brief
from ..meetings.scope import scoped_session
from ..memory.org_copilot import ask_corpus

MAX_MEETINGS = 100
MAX_COMMITMENTS = 200
MAX_RECORDS = 200


def _direct_actor():
    if teams_enabled():
        raise ValueError("Teams MCP needs an authenticated HTTP request.")
    with new_session() as db:
        return legacy_actor(db)


def list_meetings_tool(limit: int = 20, status: str | None = None, *, actor=None) -> list[dict[str, Any]]:
    """Recent meetings, newest first."""
    actor = actor or _direct_actor()
    with scoped_session(actor) as db:
        query = db.query(Meeting).filter(Meeting.org_id == actor.org_id)
        if status:
            query = query.filter(Meeting.status == status)
        rows = query.order_by(Meeting.created_at.desc()).limit(max(1, min(limit, MAX_MEETINGS))).all()
        return [
            {
                "id": m.id,
                "title": m.title,
                "status": m.status,
                "language": m.language,
                "date": (m.actual_start or m.scheduled_start or m.created_at).isoformat()
                if (m.actual_start or m.scheduled_start or m.created_at)
                else None,
            }
            for m in rows
        ]


def list_commitments_tool(overdue: bool | None = None, limit: int = 50, *, actor=None) -> list[dict[str, Any]]:
    """Commitments and action items across all meetings, most overdue first."""
    actor = actor or _direct_actor()
    with scoped_session(actor) as db:
        items = list_commitments(db, org_id=actor.org_id, overdue=overdue, limit=max(1, min(limit, MAX_COMMITMENTS)))
        return [vars(item) for item in items]


async def ask_tool(question: str, answer_language: str | None = None, *, actor=None) -> dict[str, Any]:
    """Answer from every meeting and document, with citations back to the source."""
    actor = actor or _direct_actor()
    with scoped_session(actor) as db:
        result = await ask_corpus(question[:1000], org_id=actor.org_id, answer_language=answer_language, db=db)
        return {
            "answer": result.answer,
            "not_discussed": result.not_discussed,
            "citations": [vars(c) for c in result.citations],
        }


async def prepare_brief_tool(project: str, *, actor=None) -> dict[str, Any]:
    """Open commitments, unresolved decisions and recent changes for a project, each with its source."""
    actor = actor or _direct_actor()
    project = project.strip()[:200]
    if not project:
        raise ValueError("Provide a project name.")
    with scoped_session(actor) as db:
        brief = await assemble_brief(db, org_id=actor.org_id, project=project)
        return {**dataclasses.asdict(brief), "is_empty": brief.is_empty, "item_count": brief.item_count}


def _ledger_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (ledger.LedgerError, ledger.RecordNotFoundError) as exc:
        raise ValueError(str(exc)) from exc


def list_records_tool(
    kind: str | None = None,
    status: str | None = None,
    overdue: bool | None = None,
    counterparty: str | None = None,
    limit: int = 50,
    *,
    actor=None,
) -> list[dict[str, Any]]:
    """Ledger records (decisions, action items, commitments, ...), overdue first."""
    actor = actor or _direct_actor()
    with scoped_session(actor) as db:
        items = _ledger_call(
            ledger.list_records,
            db,
            actor.org_id,
            kinds=(kind,) if kind else None,
            status=status,
            counterparty=counterparty,
            overdue=overdue,
            limit=max(1, min(limit, MAX_RECORDS)),
        )
        return [vars(item) for item in items]


def get_record_tool(kind: str, record_id: str, *, actor=None) -> dict[str, Any]:
    """One record with its status history (evidence appears as quotes on the record)."""
    actor = actor or _direct_actor()
    with scoped_session(actor) as db:
        record = _ledger_call(ledger.get_record, db, actor.org_id, kind, record_id)
        history = _ledger_call(ledger.record_history, db, actor.org_id, kind, record_id)
        return {
            "record": vars(record),
            "history": [
                {
                    "from": e.from_status,
                    "to": e.to_status,
                    "reason": e.reason,
                    "actor_id": e.actor_id,
                    "at": e.occurred_at.isoformat(),
                }
                for e in history
            ],
        }


def update_record_status_tool(
    kind: str, record_id: str, status: str, reason: str | None = None, *, actor=None
) -> dict[str, Any]:
    """Change a record's status; recorded in its history under the caller."""
    actor = actor or _direct_actor()
    if not actor.can_write:
        raise PermissionError("This role cannot change records.")
    with scoped_session(actor) as db:
        view = _ledger_call(
            ledger.update_status, db, actor.org_id, kind, record_id, status, actor_id=actor.user_id, reason=reason
        )
        return vars(view)


def counterparty_history_tool(counterparty: str, limit: int = 50, *, actor=None) -> list[dict[str, Any]]:
    """Every commitment and concession involving a counterparty, newest first."""
    return list_records_tool(counterparty=counterparty, limit=limit, actor=actor)


def register_tools(mcp: FastMCP) -> None:
    async def actor_for(tool: str):
        try:
            request = get_http_request()
        except RuntimeError:
            return _direct_actor()
        actor = await current_org_user(request)
        record_access(actor, AccessEvent("view", tool), request.client.host if request.client else None)
        return actor

    @mcp.tool
    async def list_meetings(limit: int = 20, status: str | None = None) -> list[dict[str, Any]]:
        """List visible meetings, newest first."""
        return list_meetings_tool(limit, status, actor=await actor_for("meetings"))

    @mcp.tool
    async def list_commitments(overdue: bool | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """List visible commitments and action items. Use overdue=true for late items."""
        return list_commitments_tool(overdue, limit, actor=await actor_for("commitments"))

    @mcp.tool
    async def ask(question: str, answer_language: str | None = None) -> dict[str, Any]:
        """Answer from visible meetings and documents with citations."""
        return await ask_tool(question, answer_language, actor=await actor_for("copilot"))

    @mcp.tool
    async def prepare_brief(project: str) -> dict[str, Any]:
        """Pre-meeting brief for a project: open commitments, unresolved decisions, recent changes, with sources."""
        return await prepare_brief_tool(project, actor=await actor_for("brief"))

    @mcp.tool
    async def list_records(
        kind: str | None = None,
        status: str | None = None,
        overdue: bool | None = None,
        counterparty: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List ledger records. kind: decision, action_item, commitment, ... Overdue ones come first."""
        return list_records_tool(kind, status, overdue, counterparty, limit, actor=await actor_for("records"))

    @mcp.tool
    async def get_record(kind: str, record_id: str) -> dict[str, Any]:
        """One ledger record with its full status history."""
        return get_record_tool(kind, record_id, actor=await actor_for("records"))

    @mcp.tool
    async def update_record_status(kind: str, record_id: str, status: str, reason: str | None = None) -> dict[str, Any]:
        """Change a record's status (needs write role). The change and reason are kept in its history."""
        return update_record_status_tool(
            kind, record_id, status, reason, actor=await actor_for("records.update_status")
        )

    @mcp.tool
    async def counterparty_history(counterparty: str, limit: int = 50) -> list[dict[str, Any]]:
        """All records that name a counterparty (partial, case-insensitive match)."""
        return counterparty_history_tool(counterparty, limit, actor=await actor_for("records"))
