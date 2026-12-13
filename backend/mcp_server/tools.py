"""MeetingOS tools for MCP clients (Claude Code, Cursor, any MCP host).

Read-only by design: an agent can look things up and ask questions, never
create, edit, or delete. Each tool is a thin call into the same service layer
the REST API uses, so behaviour and safeguards match the web UI exactly.
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_request

from ..auth import current_org_user
from ..database import Meeting, new_session
from ..meetings.accounts import legacy_actor, teams_enabled
from ..meetings.audit import AccessEvent, record_access
from ..meetings.commitments import list_commitments
from ..meetings.scope import scoped_session
from ..memory.org_copilot import ask_corpus

MAX_MEETINGS = 100
MAX_COMMITMENTS = 200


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
