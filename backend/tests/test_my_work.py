"""My work home and global search."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from backend.database import ActionItem, Approval, Commitment, Meeting, Organization, User
from backend.meetings import my_work

NOW = datetime(2027, 1, 20, 9, 0, tzinfo=UTC)


@pytest.fixture
def org(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.commit()
    return org


@pytest.fixture
def people(db, org):
    me = User(org_id=org.id, email="me@acme.kz", full_name="Айгерим")
    boss = User(org_id=org.id, email="boss@acme.kz", full_name="Boss")
    db.add_all([me, boss])
    db.commit()
    return me, boss


def test_owe_lists_my_open_items_overdue_first(db, org, people):
    me, boss = people
    db.add_all(
        [
            ActionItem(
                org_id=org.id, kind="poruchenie", title="Later", assignee_id=me.id, due_date=NOW + timedelta(days=5)
            ),
            ActionItem(
                org_id=org.id, kind="poruchenie", title="Late", assignee_id=me.id, due_date=NOW - timedelta(days=2)
            ),
            ActionItem(org_id=org.id, title="Done already", assignee_id=me.id, status="done"),
            ActionItem(org_id=org.id, title="Someone else's", assignee_id=boss.id),
        ]
    )
    db.commit()

    work = my_work.my_work(db, org.id, me.id, now=NOW)

    assert [r.text for r in work.owe] == ["Late", "Later"]
    assert work.owe[0].overdue is True


def test_waiting_lists_what_i_issued_and_what_was_promised_to_me(db, org, people):
    me, boss = people
    db.add_all(
        [
            ActionItem(
                org_id=org.id, kind="poruchenie", title="Issued by me", assignee_id=boss.id, assigned_by_id=me.id
            ),
            Commitment(org_id=org.id, text="Promised to me", committer_id=boss.id, committed_to_id=me.id),
            Commitment(org_id=org.id, text="Kept", committer_id=boss.id, committed_to_id=me.id, status="kept"),
        ]
    )
    db.commit()

    work = my_work.my_work(db, org.id, me.id, now=NOW)

    assert sorted(r.text for r in work.waiting) == ["Issued by me", "Promised to me"]


def test_approvals_and_today_without_a_person(db, org, people):
    me, _ = people
    meeting = Meeting(org_id=org.id, title="Правление", scheduled_start=NOW.replace(hour=15))
    db.add_all([meeting, Meeting(org_id=org.id, title="Yesterday", scheduled_start=NOW - timedelta(days=1))])
    db.commit()
    db.add_all(
        [
            Approval(
                org_id=org.id,
                artifact_type="minutes",
                artifact_id=meeting.id,
                version=1,
                state="in_review",
                ai_draft="x",
                text="x",
                reviewers=[],
            ),
            Approval(
                org_id=org.id,
                artifact_type="minutes",
                artifact_id=meeting.id,
                language="kk",
                version=1,
                state="in_review",
                ai_draft="x",
                text="x",
                reviewers=["someone-else"],
            ),
        ]
    )
    db.commit()

    anonymous = my_work.my_work(db, org.id, None, now=NOW)

    assert anonymous.person is None and anonymous.owe == []
    assert [a.meeting_title for a in anonymous.approvals] == ["Правление"]
    assert [m.title for m in anonymous.today] == ["Правление"]
    assert {p.name for p in anonymous.people} == {"Айгерим", "Boss"}


def test_search_finds_records_meetings_people_and_counterparties(db, org, people):
    me, _ = people
    meeting = Meeting(org_id=org.id, title="KEGOC tariff talks")
    db.add(meeting)
    db.commit()
    db.add(Commitment(org_id=org.id, meeting_id=meeting.id, text="Send the tariff memo", counterparty="KEGOC"))
    db.commit()

    hits = {(h.type, h.label) for h in my_work.search(db, org.id, "kegoc")}
    tariff = {(h.type, h.label) for h in my_work.search(db, org.id, "tariff")}

    assert ("meeting", "KEGOC tariff talks") in hits
    assert ("counterparty", "KEGOC") in hits
    assert ("record", "Send the tariff memo") in tariff
    assert ("person", "Айгерим") in {(h.type, h.label) for h in my_work.search(db, org.id, "айгер")}
    assert my_work.search(db, org.id, "k") == []


def test_search_is_org_scoped(db, org):
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.commit()
    db.add(Meeting(org_id=other.id, title="Secret merger"))
    db.commit()

    assert my_work.search(db, org.id, "merger") == []


def test_endpoints(data_dir, db, org, people):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    me, _ = people
    db.add(ActionItem(org_id=org.id, kind="poruchenie", title="Подготовить справку", assignee_id=me.id))
    db.commit()
    with TestClient(create_app()) as client:
        work = client.get("/api/my-work", params={"owner": me.id}).json()
        hits = client.get("/api/search", params={"q": "справк"}).json()

    assert work["person"]["name"] == "Айгерим"
    assert [r["text"] for r in work["owe"]] == ["Подготовить справку"]
    assert hits[0]["type"] == "record" and hits[0]["kind"] == "poruchenie"


def test_people_flag_inactive_users(db, org, people):
    me, boss = people
    boss.is_active = False
    db.commit()

    result = my_work.my_work(db, org.id, None, now=NOW)

    assert {p.name: p.is_active for p in result.people} == {"Айгерим": True, "Boss": False}
