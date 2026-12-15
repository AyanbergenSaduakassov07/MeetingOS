"""Protocol template seeding and listing."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app import create_app
from backend.database import MeetingTemplate, Organization


def test_seed_is_idempotent_and_preserves_existing_templates(db: Session) -> None:
    from backend.meetings.templates import ensure_templates, list_templates

    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    existing = MeetingTemplate(org_id=org.id, name="Совещание", agenda=["Existing agenda"])
    db.add(existing)
    db.commit()

    assert ensure_templates(db, org.id) == 2
    assert ensure_templates(db, org.id) == 0
    templates = list_templates(db, org.id, "kk")
    assert len(templates) == 3
    assert {"id": existing.id, "name": existing.name, "agenda": ["Existing agenda"]} in templates


def test_templates_are_isolated_by_organization(db: Session) -> None:
    from backend.meetings.templates import ensure_templates, list_templates

    first = Organization(name="First", slug="first")
    second = Organization(name="Second", slug="second")
    db.add_all([first, second])
    db.commit()

    assert ensure_templates(db, first.id) == 3
    assert list_templates(db, second.id, "ru") == []
    assert ensure_templates(db, second.id) == 3
    first_ids = {template["id"] for template in list_templates(db, first.id, "ru")}
    second_ids = {template["id"] for template in list_templates(db, second.id, "ru")}
    assert len(first_ids) == len(second_ids) == 3
    assert first_ids.isdisjoint(second_ids)


def test_template_agendas_are_localized(db: Session) -> None:
    from backend.meetings.templates import ensure_templates, list_templates

    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.commit()
    ensure_templates(db, org.id)

    russian = list_templates(db, org.id, "ru")
    kazakh = list_templates(db, org.id, "kk")
    english = list_templates(db, org.id, "en")
    for ru, kk, en in zip(russian, kazakh, english, strict=True):
        assert ru["id"] == kk["id"] == en["id"]
        assert len(ru["agenda"]) == len(kk["agenda"]) == len(en["agenda"]) == 5
        assert len({tuple(template["agenda"]) for template in (ru, kk, en)}) == 3


def test_templates_route_seeds_three_templates(db: Session) -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/templates", params={"language": "kk"})
        assert response.status_code == 200
        assert client.get("/api/templates?language=kk").json() == response.json()
        assert client.get("/api/templates?language=invalid").status_code == 422

    templates = response.json()
    assert len(templates) == 3
    assert {template["name"] for template in templates} == {"Заседание правления", "Совещание", "Заседание комитета"}
    assert all(set(template) == {"id", "name", "agenda"} for template in templates)


def test_localized_board_template_turns_on_board_mode(db):
    from backend.database import Meeting, MeetingTemplate, Organization
    from backend.meetings import board

    org = Organization(name="o", slug="o-board")
    db.add(org)
    db.flush()
    template = MeetingTemplate(org_id=org.id, name="Заседание правления", agenda=[])
    db.add(template)
    db.flush()
    meeting = Meeting(org_id=org.id, title="m", template_id=template.id)
    db.add(meeting)
    db.commit()
    assert board.is_board_meeting(db, meeting)
