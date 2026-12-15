"""Counterparty identity and negotiation history through the scoped API."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database.models import (
    ActionItem,
    Commitment,
    Entity,
    LedgerNote,
    Meeting,
    Organization,
    RecordEntity,
    TranscriptSegment,
    User,
)
from backend.meetings import entities, intelligence, ledger
from backend.meetings.accounts import OrgUser, issue_credential


@pytest.fixture
def actors(db):
    result = {}
    team = Organization(name="Team", slug="team")
    other = Organization(name="Other", slug="other")
    db.add_all([team, other])
    db.flush()
    for role in ("admin", "employee", "outsider"):
        org = other if role == "outsider" else team
        user = User(
            org_id=org.id,
            full_name=role.title(),
            email=f"{role}@example.test",
            role="admin" if role == "outsider" else role,
        )
        db.add(user)
        db.flush()
        result[role] = OrgUser(org.id, user_id=user.id, role=user.role)
    db.commit()
    return result


@pytest.fixture
def client_as(db, actors, monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    tokens = {role: issue_credential(db, actor.org_id, actor.user_id, "api")[1] for role, actor in actors.items()}
    db.commit()
    app = create_app()

    def as_role(role):
        return TestClient(app, headers={"Authorization": f"Bearer {tokens[role]}"})

    return as_role


def test_alias_resolution_and_name_conflicts(db, actors):
    org_id = actors["admin"].org_id
    entity = entities.create(db, org_id, "Самрук-Энерго")
    entities.add_alias(db, org_id, entity.id, "ҚазЭнерго")
    assert entities.resolve(db, org_id, "  SAMRUK—ENERGY ").id == entity.id
    assert entities.resolve(db, org_id, "QazEnergo").id == entity.id
    assert entities.resolve(db, org_id, "Samruk") is None
    assert entities.resolve(db, actors["outsider"].org_id, "Samruk-Energy") is None
    with pytest.raises(entities.EntityConflictError):
        entities.create(db, org_id, "Samruk Energy")


def test_extraction_links_the_promisor_and_purge_removes_the_link(db, actors):
    org_id = actors["admin"].org_id
    party = entities.create(db, org_id, "Самрук-Энерго")
    meeting = Meeting(org_id=org_id, title="Negotiation")
    db.add(meeting)
    db.flush()
    quote = "Samruk-Energy will send drawings."
    segment = TranscriptSegment(meeting_id=meeting.id, sequence=0, start_ms=0, end_ms=1000, text=quote)
    db.add(segment)
    db.flush()
    item = intelligence.ExtractedCommitment(
        segment_id=segment.id,
        quote=quote,
        confidence=1,
        text=quote,
        counterparty="Samruk-Energy",
        counterparty_role="promisor",
    )

    assert intelligence._persist(db, meeting, "commitment", item, {segment.id})
    db.commit()
    assert [record.text for record in entities.dossier(db, org_id, party.id).promises_from_counterparty] == [quote]
    assert db.query(RecordEntity).one().entity_id == party.id

    ledger.purge_meeting_records(db, meeting.id)
    db.commit()
    assert db.query(RecordEntity).count() == 0


def test_admin_merge_moves_aliases_and_deduplicates_links(db, actors, client_as):
    org_id = actors["admin"].org_id
    client = client_as("admin")
    target = client.post("/api/entities", json={"name": "Samruk-Energy"})
    assert target.status_code == 201
    target_id = target.json()["id"]
    source = entities.create(db, org_id, "Самрук")
    source_id = source.id
    alias = client.post(f"/api/entities/{source_id}/aliases", json={"name": "SE"})
    assert alias.status_code == 200
    db.add_all(
        [
            RecordEntity(entity_id=target_id, record_kind="decision", record_id="shared"),
            RecordEntity(entity_id=source_id, record_kind="decision", record_id="shared"),
            RecordEntity(entity_id=source_id, record_kind="open_question", record_id="unique"),
        ]
    )
    db.commit()

    path = f"/api/entities/{target_id}/merge"
    assert client_as("employee").post(path, json={"source_entity_id": source_id}).status_code == 403
    response = client_as("admin").post(path, json={"source_entity_id": source_id})
    assert response.status_code == 200
    assert response.json()["id"] == target_id
    db.expire_all()
    assert db.get(Entity, source_id) is None
    assert {entities.resolve(db, org_id, name).id for name in ("SE", "Самрук")} == {target_id}
    assert {(link.entity_id, link.record_id) for link in db.query(RecordEntity)} == {
        (target_id, "shared"),
        (target_id, "unique"),
    }


def test_entity_routes_are_org_scoped(db, actors, client_as):
    target = entities.create(db, actors["admin"].org_id, "Samruk-Energy")
    foreign = entities.create(db, actors["outsider"].org_id, "Samruk-Energy")
    client = client_as("admin")
    assert [row["id"] for row in client.get("/api/entities").json()] == [target.id]
    path = f"/api/entities/{foreign.id}"
    for suffix in ("dossier", "brief"):
        assert client.get(f"{path}/{suffix}").status_code == 404
    assert client.post(f"{path}/aliases", json={"name": "SE"}).status_code == 404
    assert client.post(f"/api/entities/{target.id}/merge", json={"source_entity_id": foreign.id}).status_code == 404
    assert client.get("/api/entities", params={"org_id": actors["outsider"].org_id}).status_code == 404


def test_dossier_and_brief_show_visible_history(db, actors, client_as):
    admin, reader = actors["admin"], actors["employee"]
    party = entities.create(db, admin.org_id, "Самрук-Энерго")
    visible = Meeting(org_id=admin.org_id, title="First round", visibility="org")
    later = Meeting(
        org_id=admin.org_id, title="Second round", visibility="org", scheduled_start=datetime(2030, 1, 1, tzinfo=UTC)
    )
    private = Meeting(org_id=admin.org_id, title="Private round", visibility="private", created_by_id=admin.user_id)
    db.add_all([visible, later, private])
    db.flush()
    incoming = Commitment(org_id=admin.org_id, meeting_id=later.id, text="Deliver drawings", status="kept")
    db.add_all(
        [
            incoming,
            Commitment(
                org_id=admin.org_id,
                meeting_id=visible.id,
                text="Send estimate",
                counterparty="Samruk-Energy",
                committer_id=reader.user_id,
            ),
            LedgerNote(
                org_id=admin.org_id,
                meeting_id=visible.id,
                kind="concession",
                text="Price -5%",
                counterparty="Samruk-Energy",
            ),
            LedgerNote(
                org_id=admin.org_id,
                meeting_id=later.id,
                kind="open_question",
                text="Who signs?",
                counterparty="Самрук Энерго",
            ),
            LedgerNote(
                org_id=admin.org_id,
                meeting_id=later.id,
                kind="open_question",
                text="Resolved question",
                status="resolved",
                counterparty="Samruk-Energy",
            ),
            ActionItem(org_id=admin.org_id, meeting_id=later.id, title="Review terms", counterparty="Samruk-Energy"),
            ActionItem(
                org_id=admin.org_id,
                meeting_id=later.id,
                title="Different counterparty",
                counterparty="Samruk-Energy Holdings",
            ),
            ActionItem(org_id=admin.org_id, meeting_id=private.id, title="Private offer", counterparty="Samruk-Energy"),
            ActionItem(org_id=actors["outsider"].org_id, title="Foreign offer", counterparty="Samruk-Energy"),
        ]
    )
    db.flush()
    db.add(RecordEntity(entity_id=party.id, record_kind="commitment", record_id=incoming.id, role="promisor"))
    db.commit()

    client = client_as("employee")
    url = f"/api/entities/{party.id}"
    response = client.get(f"{url}/dossier")
    assert response.status_code == 200
    dossier = response.json()
    assert [m["title"] for m in dossier["timeline"]] == ["Second round", "First round"]
    assert [r["text"] for r in dossier["promises_from_counterparty"]] == ["Deliver drawings"]
    assert [r["text"] for r in dossier["promises_to_counterparty"]] == ["Send estimate"]
    assert [r["text"] for r in dossier["concessions"]] == ["Price -5%"]
    assert [r["text"] for r in dossier["open_issues"]] == ["Who signs?"]
    assert dossier["contradictions"] == []

    brief = client.get(f"{url}/brief")
    assert brief.status_code == 200
    assert brief.headers["content-type"].startswith("text/markdown")
    assert brief.text == client.get(f"{url}/brief").text
    for text in ("AI-generated", "Deliver drawings", "Send estimate", "Price -5%", "Who signs?", "Review terms"):
        assert text in brief.text
    for text in ("Private", "Foreign offer", "Different counterparty", "Resolved question"):
        assert text not in brief.text
