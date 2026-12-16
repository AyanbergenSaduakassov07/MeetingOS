"""Bound list responses while preserving the chair's close gate."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import Decision, Meeting, Organization, ensure_default_org
from backend.database.models import AgreedPointSet
from backend.meetings import agreed_points, chair

KEY = "test-key-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {KEY}"}
NOW = datetime(2026, 12, 16, tzinfo=UTC)


@pytest.fixture
def meeting_api(monkeypatch: pytest.MonkeyPatch, data_dir, db: Session):
    monkeypatch.setenv(API_KEY_ENV, KEY)
    ensure_default_org()
    org = db.query(Organization).first()
    meeting = Meeting(org_id=org.id, title="Board", status="completed")
    db.add(meeting)
    db.commit()
    with TestClient(create_app()) as client:
        yield client, meeting


def _add_decisions(db: Session, meeting: Meeting) -> None:
    db.add_all(
        Decision(id=id_, org_id=meeting.org_id, meeting_id=meeting.id, title=id_, created_at=NOW)
        for id_ in ("c", "b", "a")
    )
    db.commit()


@pytest.mark.parametrize("cap,truncated,ids", [(2, True, ["a", "b"]), (3, False, ["a", "b", "c"])])
def test_chair_list_cap(
    meeting_api, db: Session, monkeypatch: pytest.MonkeyPatch, cap: int, truncated: bool, ids: list[str]
) -> None:
    monkeypatch.setattr(chair, "CHAIR_MAX_ITEMS", cap)
    client, meeting = meeting_api
    _add_decisions(db, meeting)

    response = client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == ids
    assert body["truncated"] is truncated
    assert body["unconfirmed"] == 3
    assert body["can_close"] is False


def test_close_gate_returns_every_unconfirmed_item(meeting_api, db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chair, "CHAIR_MAX_ITEMS", 1)
    client, meeting = meeting_api
    _add_decisions(db, meeting)

    response = client.post(f"/api/meetings/{meeting.id}/close", headers=AUTH)
    assert response.status_code == 409
    body = response.json()
    assert body["detail"] == "chair_unconfirmed"
    assert {item["id"] for item in body["unconfirmed"]} == {"a", "b", "c"}


@pytest.mark.parametrize("cap,truncated,ids", [(2, True, ["b", "a"]), (3, False, ["b", "a", "z"])])
def test_agreed_sets_list_cap(
    meeting_api, db: Session, monkeypatch: pytest.MonkeyPatch, cap: int, truncated: bool, ids: list[str]
) -> None:
    monkeypatch.setattr(agreed_points, "AGREED_MAX_SETS", cap)
    client, meeting = meeting_api
    db.add_all(
        AgreedPointSet(
            id=id_,
            org_id=meeting.org_id,
            meeting_id=meeting.id,
            points=[],
            token_hash=id_,
            created_at=created_at,
            expires_at=NOW + timedelta(days=1),
        )
        for id_, created_at in (("a", NOW), ("z", NOW - timedelta(days=1)), ("b", NOW))
    )
    db.commit()

    response = client.get(f"/api/meetings/{meeting.id}/agreed-points", headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert [row["set_id"] for row in body["sets"]] == ids
    assert body["truncated"] is truncated
