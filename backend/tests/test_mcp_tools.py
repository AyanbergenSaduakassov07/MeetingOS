"""MCP tools are scoped to one organisation and never guess between several."""

from __future__ import annotations

import pytest

from backend.database import Meeting, Organization
from backend.mcp_server.tools import list_commitments_tool, list_meetings_tool


def _org(db, slug: str) -> Organization:
    org = Organization(name=slug.upper(), slug=slug)
    db.add(org)
    db.commit()
    return org


def test_list_meetings_returns_only_the_single_orgs_meetings(db):
    org = _org(db, "kmg")
    db.add(Meeting(org_id=org.id, title="Board", status="completed", source="upload"))
    db.commit()

    meetings = list_meetings_tool()

    assert [m["title"] for m in meetings] == ["Board"]
    assert meetings[0]["date"] is not None


def test_refuses_to_guess_between_organisations(db, monkeypatch):
    monkeypatch.delenv("SAIDKEEP_ORG_ID", raising=False)
    _org(db, "a")
    _org(db, "b")

    with pytest.raises(ValueError, match="SAIDKEEP_ORG_ID"):
        list_meetings_tool()


def test_pinned_org_scopes_results(db, monkeypatch):
    a, b = _org(db, "a"), _org(db, "b")
    db.add_all(
        [
            Meeting(org_id=a.id, title="A sync", status="completed", source="upload"),
            Meeting(org_id=b.id, title="B sync", status="completed", source="upload"),
        ]
    )
    db.commit()
    monkeypatch.setenv("SAIDKEEP_ORG_ID", b.id)

    assert [m["title"] for m in list_meetings_tool()] == ["B sync"]
    assert list_commitments_tool() == []


def _commitment(db, org, counterparty="Acme Bank"):
    from backend.database import Commitment

    row = Commitment(org_id=org.id, text="Send numbers", counterparty=counterparty)
    db.add(row)
    db.commit()
    return row


def test_ledger_tools_list_get_and_change_status_with_history(db):
    from backend.mcp_server.tools import (
        counterparty_history_tool,
        get_record_tool,
        list_records_tool,
        update_record_status_tool,
    )

    row = _commitment(db, _org(db, "kmg"))

    assert [r["id"] for r in list_records_tool(kind="commitment")] == [row.id]
    assert [r["id"] for r in counterparty_history_tool("acme")] == [row.id]
    assert update_record_status_tool("commitment", row.id, "kept", "done on call")["status"] == "kept"
    detail = get_record_tool("commitment", row.id)
    assert detail["history"][-1]["to"] == "kept" and detail["history"][-1]["reason"] == "done on call"


def test_status_change_needs_write_role_and_valid_status(db):
    from backend.mcp_server.tools import update_record_status_tool
    from backend.meetings.accounts import OrgUser

    org = _org(db, "kmg")
    row = _commitment(db, org)

    with pytest.raises(PermissionError):
        update_record_status_tool("commitment", row.id, "kept", actor=OrgUser(org_id=org.id, role="auditor"))
    with pytest.raises(ValueError, match="not a status"):
        update_record_status_tool("commitment", row.id, "bogus")


def test_prepare_brief_tool_returns_serialisable_brief_and_rejects_blank_project(db):
    import asyncio
    import json

    from backend.mcp_server.tools import prepare_brief_tool

    _org(db, "kmg")
    brief = asyncio.run(prepare_brief_tool("Apollo"))
    json.dumps(brief, default=str)
    assert brief["project"] == "Apollo" and brief["is_empty"] is True
    with pytest.raises(ValueError, match="project name"):
        asyncio.run(prepare_brief_tool("  "))
