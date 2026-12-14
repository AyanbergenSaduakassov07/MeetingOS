"""Legal hold: a held meeting survives retention until the hold is released."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database import Meeting, MeetingStatus, Organization
from backend.meetings import legal_hold, retention


@pytest.fixture
def aged(db) -> Meeting:
    org = Organization(name="Org", slug="org", retention_days=30)
    db.add(org)
    db.flush()
    meeting = Meeting(
        org_id=org.id,
        title="Board",
        status=MeetingStatus.COMPLETED.value,
        created_at=datetime.now(UTC) - timedelta(days=90),
    )
    db.add(meeting)
    db.commit()
    return meeting


def test_held_meeting_survives_retention_until_released(data_dir, db, aged):
    legal_hold.place(db, aged, reason="Litigation 2026-17", placed_by="Dana")
    report = retention.purge_expired(db, commit=True)
    assert (report.meetings, report.held) == (0, 1)
    assert db.query(Meeting).count() == 1, "retention deleted a meeting under legal hold"

    legal_hold.release(db, aged)
    assert retention.purge_expired(db, commit=True).meetings == 1
    assert db.query(Meeting).count() == 0


def test_hold_needs_a_reason_and_a_name(db, aged):
    for reason, by in (("", "Dana"), ("Case", "  ")):
        with pytest.raises(legal_hold.LegalHoldError):
            legal_hold.place(db, aged, reason=reason, placed_by=by)


def test_hold_api_places_shows_and_releases(data_dir, db, aged):
    with TestClient(create_app()) as client:
        path = f"/api/meetings/{aged.id}/legal-hold"
        held = client.put(path, json={"reason": "Audit", "placed_by": "Dana"})
        assert held.status_code == 200, held.text
        assert held.json()["held"] is True and held.json()["reason"] == "Audit"
        assert client.get(path).json()["held"] is True
        assert client.delete(path).json()["held"] is False
        assert client.put("/api/meetings/missing/legal-hold", json={"reason": "a", "placed_by": "b"}).status_code == 404
