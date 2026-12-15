# ruff: noqa: RUF001
"""Agenda selection, localized Markdown and the org-scoped API."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app import create_app
from backend.database import ActionItem, Decision, Organization, Risk, User
from backend.meetings import agenda, approvals

NOW = datetime(2027, 1, 20, 9, tzinfo=UTC)
DAY = timedelta(days=1)


@pytest.fixture
def org(db: Session) -> Organization:
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    return org


def test_agenda_orders_sections_and_excludes_closed_and_outside_window(db: Session, org: Organization) -> None:
    db.add_all(
        [
            ActionItem(org_id=org.id, title="Later overdue", due_date=NOW - DAY),
            ActionItem(org_id=org.id, title="Oldest overdue", kind="poruchenie", due_date=NOW - 2 * DAY),
            ActionItem(org_id=org.id, title="Seven-day boundary", kind="poruchenie", due_date=NOW + 7 * DAY),
            ActionItem(org_id=org.id, title="Due now", due_date=NOW),
            ActionItem(org_id=org.id, title="Beyond seven days", due_date=NOW + 7 * DAY + timedelta(seconds=1)),
            ActionItem(org_id=org.id, title="Undated"),
            ActionItem(org_id=org.id, title="Completed", due_date=NOW - DAY, status="done"),
            ActionItem(org_id=org.id, title="Cancelled", due_date=NOW + DAY, status="cancelled"),
            Decision(org_id=org.id, title="Proposed decision", created_at=NOW - DAY),
            Decision(org_id=org.id, title="Deferred decision", status="deferred", created_at=NOW),
            Decision(org_id=org.id, title="Agreed decision", status="agreed"),
            Risk(org_id=org.id, title="Current risk", status="mitigating"),
            Risk(org_id=org.id, title="Closed risk", status="closed"),
        ]
    )
    db.flush()

    result = agenda.build_agenda(db, org.id, now=NOW)

    assert tuple((key, tuple(record.text for record in items)) for key, items in result.sections) == (
        ("overdue", ("Oldest overdue", "Later overdue")),
        ("due_soon", ("Due now", "Seven-day boundary")),
        ("open_decisions", ("Deferred decision", "Proposed decision")),
        ("open_risks", ("Current risk",)),
    )


def test_agenda_caps_each_section_after_selection(db: Session, org: Organization) -> None:
    for index in range(21):
        db.add_all(
            [
                ActionItem(org_id=org.id, title=f"Late {index}", due_date=NOW - DAY + timedelta(hours=index)),
                ActionItem(org_id=org.id, title=f"Soon {index}", due_date=NOW + timedelta(hours=index)),
                Decision(org_id=org.id, title=f"Decision {index}", created_at=NOW - index * DAY),
                Risk(org_id=org.id, title=f"Risk {index}", created_at=NOW - index * DAY),
            ]
        )
    db.flush()

    result = agenda.build_agenda(db, org.id, now=NOW)

    for (_, items), label in zip(result.sections, ("Late", "Soon", "Decision", "Risk"), strict=True):
        assert [record.text for record in items] == [f"{label} {index}" for index in range(20)]


@pytest.mark.parametrize(
    ("language", "headings", "unassigned"),
    [
        ("en", ("Overdue items", "Due within 7 days", "Open decisions", "Open risks"), "Unassigned"),
        ("ru", ("Просроченные задачи", "Срок в ближайшие 7 дней", "Открытые решения", "Открытые риски"), "Не назначен"),
        (
            "kk",
            ("Мерзімі өткен тапсырмалар", "Алдағы 7 күнде орындалатындар", "Ашық шешімдер", "Ашық тәуекелдер"),
            "Тағайындалмаған",
        ),
    ],
)
def test_agenda_renders_localized_markdown(
    db: Session, org: Organization, language: agenda.AgendaLanguage, headings: tuple[str, ...], unassigned: str
) -> None:
    owner = User(org_id=org.id, email="a@acme.kz", full_name="Aida")
    db.add(owner)
    db.flush()
    db.add_all(
        [
            ActionItem(org_id=org.id, title="Send\nminutes", assignee_id=owner.id, due_date=NOW + DAY),
            Risk(org_id=org.id, title="Delivery delay"),
        ]
    )
    db.flush()

    lines = agenda.render_markdown(agenda.build_agenda(db, org.id, now=NOW), language).splitlines()

    assert lines[0] == approvals.DRAFT_LABEL
    assert [line for line in lines if line.startswith("## ")] == [f"## {heading}" for heading in headings]
    assert [line for line in lines if line.startswith("- ")] == [
        "- Send minutes — Aida — 2027-01-21",
        f"- Delivery delay — {unassigned}",
    ]


def test_agenda_endpoint_is_get_only_and_scoped_to_actor(
    db: Session, org: Organization, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.flush()
    db.add_all([Decision(org_id=org.id, title="Our decision"), Decision(org_id=other.id, title="Private decision")])
    db.commit()
    monkeypatch.setenv("SAIDKEEP_ORG_ID", org.id)

    with TestClient(create_app()) as client:
        response = client.get("/api/agenda", params={"language": "kk"})
        assert client.get("/api/agenda", params={"language": "fr"}).status_code == 422
        assert client.get("/api/agenda", params={"org_id": other.id}).status_code == 404
        assert client.post("/api/agenda").status_code == 405

    assert response.status_code == 200
    payload = response.json()
    assert "## Ашық шешімдер" in payload["markdown"]
    assert "Private decision" not in payload["markdown"]
    decision_section = payload["sections"][2]
    assert decision_section["title_key"] == "open_decisions"
    assert [item["text"] for item in decision_section["items"]] == ["Our decision"]
