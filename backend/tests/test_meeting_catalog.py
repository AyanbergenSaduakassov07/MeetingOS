"""The meetings endpoint powers the catalog and preserves its existing filters."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app import create_app
from backend.database import ActionItem, Commitment, Decision, Meeting, Organization, Risk


def test_catalog_returns_record_metadata_and_counts_for_that_meeting(db: Session) -> None:
    org = Organization(name="Design office", slug="catalog-metadata")
    db.add(org)
    db.flush()
    meeting = Meeting(
        org_id=org.id,
        title="Site review",
        language="kk",
        audio_duration_seconds=95,
        summary="Review the\n  permit status.",
        status="completed",
    )
    other = Meeting(org_id=org.id, title="Other meeting")
    db.add_all([meeting, other])
    db.flush()
    db.add_all(
        [
            Decision(org_id=org.id, meeting_id=meeting.id, title="Proceed with filing"),
            Decision(org_id=org.id, meeting_id=other.id, title="Unrelated outcome"),
            ActionItem(org_id=org.id, meeting_id=meeting.id, title="Confirm inspector"),
            ActionItem(org_id=org.id, meeting_id=meeting.id, title="Send the permit"),
            Risk(org_id=org.id, meeting_id=meeting.id, title="Delivery may slip"),
            Commitment(org_id=org.id, meeting_id=meeting.id, text="Send the revised dates Friday"),
        ]
    )
    db.commit()

    with TestClient(create_app()) as client:
        response = client.get("/api/meetings", params={"status": "completed"})

    assert response.status_code == 200
    (row,) = response.json()
    assert row["id"] == meeting.id
    assert row["language"] == "kk"
    assert row["audio_duration_seconds"] == 95
    assert row["gist"] == "Review the permit status."
    assert row["item_counts"] == {"decisions": 1, "actions": 2, "risks": 1, "commitments": 1}


def test_catalog_filters_and_sorts_before_pagination(db: Session) -> None:
    org = Organization(name="Design office", slug="catalog-search")
    db.add(org)
    db.flush()
    start = datetime(2025, 2, 3, tzinfo=UTC)
    db.add_all(
        [
            Meeting(org_id=org.id, title="КЕЛІСІМ 100%", status="completed", created_at=start),
            Meeting(
                org_id=org.id,
                title="A permit",
                summary="Келісім 100% орындалды",
                status="completed",
                created_at=start + timedelta(days=1),
            ),
            *[
                Meeting(org_id=org.id, title=f"Other meeting {day}", created_at=start + timedelta(days=day))
                for day in range(2, 56)
            ],
        ]
    )
    db.commit()

    with TestClient(create_app()) as client:
        default = client.get("/api/meetings").json()
        oldest = client.get("/api/meetings", params={"q": "  КЕЛІСІМ 100%  ", "sort": "oldest", "limit": 1}).json()
        second = client.get("/api/meetings", params={"q": "келісім", "sort": "oldest", "limit": 1, "offset": 1}).json()
        alphabetical = client.get("/api/meetings", params={"q": "келісім", "sort": "title", "limit": 1}).json()
        no_wildcard = client.get("/api/meetings", params={"q": "_"}).json()
        invalid_sort = client.get("/api/meetings", params={"sort": "length"})

    assert len(default) == 50
    assert default[0]["title"] == "Other meeting 55"
    assert [row["title"] for row in oldest] == ["КЕЛІСІМ 100%"]
    assert [row["title"] for row in second] == ["A permit"]
    assert [row["title"] for row in alphabetical] == ["A permit"]
    assert no_wildcard == []
    assert invalid_sort.status_code == 422
