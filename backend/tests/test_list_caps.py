"""Bound list responses while preserving the chair's close gate."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import ActionItem, Commitment, Decision, Meeting, Organization, User, ensure_default_org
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


def test_truncated_chair_shows_unconfirmed_first(meeting_api, db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chair, "CHAIR_MAX_ITEMS", 2)
    monkeypatch.setattr(chair, "_confirmed_ids", lambda _db, _org, ids: {i for i in ids if i.startswith("ok")})
    client, meeting = meeting_api
    owner = User(org_id=meeting.org_id, email="o@x.kz", full_name="Olga")
    db.add(owner)
    db.flush()
    db.add_all(
        Decision(
            id=id_,
            org_id=meeting.org_id,
            meeting_id=meeting.id,
            title=id_,
            decision_maker_id=owner.id,
            created_at=NOW + timedelta(seconds=n),
        )
        for n, id_ in enumerate(("ok1", "ok2", "ok3", "todo1", "todo2"))
    )
    db.commit()

    body = client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()
    assert body["truncated"] is True
    assert [item["id"] for item in body["items"]] == ["todo1", "todo2"]
    assert body["unconfirmed"] == 2


def test_chair_cap_merges_tables_by_creation_time(meeting_api, db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chair, "CHAIR_MAX_ITEMS", 3)
    client, meeting = meeting_api
    common = {"org_id": meeting.org_id, "meeting_id": meeting.id}
    db.add_all(Decision(id=f"d{n}", title="d", created_at=NOW + timedelta(seconds=2 * n), **common) for n in range(4))
    db.add(ActionItem(id="a0", title="a", created_at=NOW + timedelta(seconds=1), **common))
    db.add(Commitment(id="m0", text="m", created_at=NOW + timedelta(seconds=3), **common))
    db.commit()

    body = client.get(f"/api/meetings/{meeting.id}/chair", headers=AUTH).json()
    assert [item["id"] for item in body["items"]] == ["d0", "a0", "d1"]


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
