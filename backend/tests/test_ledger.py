"""Ledger core: typed records, status history, supersession, dissent, migration."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, text

from backend.database import (
    ActionItem,
    Commitment,
    Decision,
    Evidence,
    LedgerNote,
    Meeting,
    Organization,
    User,
)
from backend.database.migrations import run_migrations
from backend.meetings import approvals, ledger


@pytest.fixture
def org(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.commit()
    return org


@pytest.fixture
def other_org(db):
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.commit()
    return other


def _meeting(db, org):
    meeting = Meeting(org_id=org.id, title="Board")
    db.add(meeting)
    db.commit()
    return meeting


def test_poruchenie_is_listed_as_its_own_kind_with_owner_and_overdue(db, org):
    owner = User(org_id=org.id, email="a@acme.kz", full_name="Айгерим")
    db.add(owner)
    db.commit()
    past = datetime.now(UTC) - timedelta(days=3)
    db.add_all(
        [
            ActionItem(
                org_id=org.id, kind="poruchenie", title="Подготовить справку", assignee_id=owner.id, due_date=past
            ),
            ActionItem(org_id=org.id, title="Ordinary task"),
        ]
    )
    db.commit()

    records = ledger.list_records(db, org.id, kinds=("poruchenie",))

    assert [r.text for r in records] == ["Подготовить справку"]
    assert records[0].owner_name == "Айгерим"
    assert records[0].overdue is True


def test_list_is_org_scoped(db, org, other_org):
    db.add_all(
        [
            LedgerNote(org_id=org.id, kind="concession", text="Mine"),
            LedgerNote(org_id=other_org.id, kind="concession", text="Theirs"),
        ]
    )
    db.commit()

    assert [r.text for r in ledger.list_records(db, org.id)] == ["Mine"]


def test_note_kinds_filter_and_counterparty(db, org):
    db.add_all(
        [
            LedgerNote(org_id=org.id, kind="concession", text="Price -5%", counterparty="KazMunayGas"),
            LedgerNote(org_id=org.id, kind="open_question", text="Who signs?"),
        ]
    )
    db.commit()

    records = ledger.list_records(db, org.id, counterparty="kazmunay")

    assert [(r.kind, r.text) for r in records] == [("concession", "Price -5%")]


def test_update_status_writes_history_and_completion_time(db, org):
    item = ActionItem(org_id=org.id, kind="poruchenie", title="X")
    db.add(item)
    db.commit()

    view = ledger.update_status(db, org.id, "poruchenie", item.id, "done", reason="Справка получена")

    assert view.status == "done"
    db.refresh(item)
    assert item.completed_at is not None
    history = ledger.record_history(db, org.id, "poruchenie", item.id)
    assert [(e.from_status, e.to_status, e.reason) for e in history] == [("open", "done", "Справка получена")]


def test_commitment_kept_sets_fulfilled_at(db, org):
    commitment = Commitment(org_id=org.id, text="Send numbers")
    db.add(commitment)
    db.commit()

    ledger.update_status(db, org.id, "commitment", commitment.id, "kept")

    db.refresh(commitment)
    assert commitment.fulfilled_at is not None


@pytest.mark.parametrize(
    ("kind", "status"),
    [("poruchenie", "kept"), ("concession", "done"), ("decision", "superseded")],
)
def test_update_status_rejects_invalid_transitions(db, org, kind, status):
    model = {"poruchenie": ActionItem, "concession": LedgerNote, "decision": Decision}[kind]
    fields = {"poruchenie": {"title": "t", "kind": kind}, "concession": {"text": "t", "kind": kind}}
    row = model(org_id=org.id, **fields.get(kind, {"title": "t"}))
    db.add(row)
    db.commit()

    with pytest.raises(ledger.LedgerError):
        ledger.update_status(db, org.id, kind, row.id, status)


def test_update_status_rejects_same_status_and_unknown_kind(db, org):
    note = LedgerNote(org_id=org.id, kind="assumption", text="t")
    db.add(note)
    db.commit()

    with pytest.raises(ledger.LedgerError):
        ledger.update_status(db, org.id, "assumption", note.id, "open")
    with pytest.raises(ledger.LedgerError):
        ledger.update_status(db, org.id, "bogus", note.id, "open")


def test_update_status_cannot_reach_another_orgs_record(db, org, other_org):
    note = LedgerNote(org_id=other_org.id, kind="condition", text="t")
    db.add(note)
    db.commit()

    with pytest.raises(ledger.RecordNotFoundError):
        ledger.update_status(db, org.id, "condition", note.id, "resolved")


def test_supersede_chains_and_marks_old(db, org):
    old = Decision(org_id=org.id, title="Budget 10", status="agreed")
    new = Decision(org_id=org.id, title="Budget 12", status="agreed")
    db.add_all([old, new])
    db.commit()

    view = ledger.supersede(db, org.id, old.id, new.id, reason="Revised")

    assert view.status == "superseded"
    db.refresh(new)
    assert new.supersedes_id == old.id
    assert ledger.record_history(db, org.id, "decision", old.id)[0].to_status == "superseded"


def test_supersede_refuses_self_and_cycles(db, org):
    a = Decision(org_id=org.id, title="A")
    b = Decision(org_id=org.id, title="B")
    db.add_all([a, b])
    db.commit()
    ledger.supersede(db, org.id, a.id, b.id)  # b replaces a

    with pytest.raises(ledger.LedgerError):
        ledger.supersede(db, org.id, a.id, a.id)
    with pytest.raises(ledger.LedgerError):
        ledger.supersede(db, org.id, b.id, a.id)  # a replacing b would loop


def test_dissent_is_appended_with_speaker(db, org):
    decision = Decision(org_id=org.id, title="Approve budget")
    db.add(decision)
    db.commit()

    ledger.add_dissent(db, org.id, decision.id, "Нурлан", "Против: риск перерасхода")
    view = ledger.add_dissent(db, org.id, decision.id, "Dana", "Abstains")

    assert [d["speaker"] for d in view.dissent] == ["Нурлан", "Dana"]
    with pytest.raises(ledger.LedgerError):
        ledger.add_dissent(db, org.id, decision.id, " ", "x")


def test_quote_translation_is_exposed(db, org):
    meeting = _meeting(db, org)
    evidence = Evidence(
        org_id=org.id,
        meeting_id=meeting.id,
        quote="Срок до пятницы",
        quote_translation="Deadline Friday",
        quote_translation_language="en",
    )
    db.add(evidence)
    db.add(LedgerNote(org_id=org.id, meeting_id=meeting.id, kind="condition", text="t", evidence=evidence))
    db.commit()

    record = ledger.list_records(db, org.id)[0]

    assert (record.quote, record.quote_translation, record.meeting_title) == (
        "Срок до пятницы",
        "Deadline Friday",
        "Board",
    )


def test_migration_upgrades_a_pre_ledger_database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.connect() as conn:
        conn.execute(text("CREATE TABLE action_items (id VARCHAR PRIMARY KEY, title VARCHAR)"))
        conn.execute(text("CREATE TABLE commitments (id VARCHAR PRIMARY KEY, text TEXT)"))
        conn.execute(text("CREATE TABLE decisions (id VARCHAR PRIMARY KEY, title VARCHAR)"))
        conn.execute(text("CREATE TABLE evidence (id VARCHAR PRIMARY KEY, quote TEXT)"))
        conn.execute(text("INSERT INTO action_items (id, title) VALUES ('a1', 'old')"))
        conn.commit()

    run_migrations(engine)
    run_migrations(engine)  # idempotent

    with engine.connect() as conn:
        assert conn.execute(text("SELECT kind FROM action_items WHERE id='a1'")).scalar() == "action_item"
        conn.execute(text("SELECT counterparty FROM commitments")).all()
        conn.execute(text("SELECT dissent FROM decisions")).all()
        conn.execute(text("SELECT quote_translation, quote_translation_language FROM evidence")).all()


# -- endpoints -------------------------------------------------------------


def test_record_details_show_approved_versions_agreement_and_links(data_dir, db, org):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    meeting = _meeting(db, org)
    actor = User(org_id=org.id, email="reviewer@acme.kz", full_name="Dana")
    old = Decision(org_id=org.id, meeting_id=meeting.id, title="Earlier decision")
    decision = Decision(org_id=org.id, meeting_id=meeting.id, title="Updated decision")
    db.add_all([actor, old, decision])
    db.commit()
    when = datetime(2026, 12, 15, 9, tzinfo=UTC)
    old.decision_maker_id = actor.id
    old.decided_at = when
    action = ActionItem(
        org_id=org.id, meeting_id=meeting.id, decision_id=decision.id, title="Follow up", kind="poruchenie"
    )
    db.add(action)
    db.commit()
    ledger.supersede(db, org.id, old.id, decision.id)
    ledger.update_status(db, org.id, "decision", decision.id, "agreed", actor_id=actor.id, now=when)
    approved = approvals.save_draft(db, org.id, decision.id, "Frozen text", artifact_type="decision")
    approvals.submit_for_review(db, approved.id, ["Aida"])
    approvals.sign(db, approvals.approve(db, approved.id, approver_name="Aida").id)
    approvals.save_draft(db, org.id, decision.id, "Unapproved text", artifact_type="decision")
    minutes = approvals.save_draft(db, org.id, meeting.id, "Minutes")
    approvals.submit_for_review(db, minutes.id, ["Minutes reviewer"])
    ledger.confirm_vague(db, org.id, "poruchenie", action.id)
    approvals.approve(db, minutes.id, approver_name="Minutes reviewer")

    with TestClient(create_app()) as client:
        response = client.get(f"/api/ledger/decision/{decision.id}/details")
        legacy = client.get(f"/api/ledger/decision/{old.id}/details").json()
        action_details = client.get(f"/api/ledger/poruchenie/{action.id}/details").json()
        missing = client.get("/api/ledger/decision/missing/details")

    assert response.status_code == 200
    details = response.json()
    trail = {entry["name"]: entry for entry in details["approvals"]}
    assert {name: entry["version"] for name, entry in trail.items()} == {"Aida": 1, "Dana": None}
    assert trail["Dana"]["occurred_at"] == "2026-12-15T09:00:00Z"
    assert legacy["approvals"] == []
    assert legacy["decision_attribution"] == {"name": "Dana", "occurred_at": "2026-12-15T09:00:00Z"}
    assert {r["id"] for r in details["linked_records"]} == {old.id, action.id}
    assert action_details["approvals"] == []
    assert [r["id"] for r in action_details["linked_records"]] == [decision.id]
    assert missing.status_code == 404


def test_ledger_endpoints_list_change_status_and_history(data_dir, db, org):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    item = ActionItem(org_id=org.id, kind="poruchenie", title="Справка")
    decision = Decision(org_id=org.id, title="Old")
    newer = Decision(org_id=org.id, title="New")
    db.add_all([item, decision, newer])
    db.commit()

    with TestClient(create_app()) as client:
        listed = client.get("/api/ledger", params={"kind": ["poruchenie", "decision"]}).json()
        changed = client.post(f"/api/ledger/poruchenie/{item.id}/status", json={"status": "in_progress"})
        bad = client.post(f"/api/ledger/poruchenie/{item.id}/status", json={"status": "kept"})
        missing = client.post("/api/ledger/poruchenie/nope/status", json={"status": "done"})
        events = client.get(f"/api/ledger/poruchenie/{item.id}/events").json()
        superseded = client.post(f"/api/ledger/decision/{decision.id}/supersede", json={"new_id": newer.id})
        dissent = client.post(
            f"/api/ledger/decision/{newer.id}/dissent", json={"speaker": "Нурлан", "position": "Против"}
        )
        unknown_kind = client.get("/api/ledger", params={"kind": "bogus"})

    assert listed["total"] == 3
    assert changed.json()["status"] == "in_progress"
    assert (bad.status_code, missing.status_code, unknown_kind.status_code) == (422, 404, 422)
    assert [e["to_status"] for e in events] == ["in_progress"]
    assert superseded.json()["status"] == "superseded"
    assert dissent.json()["dissent"][0]["speaker"] == "Нурлан"


# -- review regressions ----------------------------------------------------


def _segment(db, meeting):
    from backend.database import TranscriptSegment

    segment = TranscriptSegment(meeting_id=meeting.id, sequence=0, start_ms=0, end_ms=1000, text="Против")
    db.add(segment)
    db.commit()
    return segment


def test_superseded_decision_cannot_be_revived_or_resuperseded(db, org):
    a = Decision(org_id=org.id, title="A", status="agreed")
    b = Decision(org_id=org.id, title="B", status="agreed")
    c = Decision(org_id=org.id, title="C", status="agreed")
    db.add_all([a, b, c])
    db.commit()
    ledger.supersede(db, org.id, a.id, b.id)

    with pytest.raises(ledger.LedgerError):
        ledger.update_status(db, org.id, "decision", a.id, "agreed")
    with pytest.raises(ledger.LedgerError):
        ledger.supersede(db, org.id, a.id, c.id)


def test_status_change_rejects_unknown_or_foreign_segment(db, org, other_org):
    foreign = _segment(db, _meeting(db, other_org))
    item = ActionItem(org_id=org.id, title="t")
    decision = Decision(org_id=org.id, title="x")
    db.add_all([item, decision])
    db.commit()

    for segment_id in ("nope", foreign.id):
        with pytest.raises(ledger.LedgerError):
            ledger.update_status(db, org.id, "action_item", item.id, "done", segment_id=segment_id)
        with pytest.raises(ledger.LedgerError):
            ledger.add_dissent(db, org.id, decision.id, "a", "b", segment_id=segment_id)


def test_retention_purge_removes_notes_and_history(data_dir, db):
    from backend.database import RecordEvent
    from backend.meetings import retention

    org = Organization(name="Org", slug="org", retention_days=30)
    db.add(org)
    db.commit()
    meeting = Meeting(org_id=org.id, title="Old", created_at=datetime.now(UTC) - timedelta(days=90))
    db.add(meeting)
    db.commit()
    segment = _segment(db, meeting)
    evidence = Evidence(org_id=org.id, meeting_id=meeting.id, quote="q")
    note = LedgerNote(org_id=org.id, meeting_id=meeting.id, kind="concession", text="t", evidence=evidence)
    db.add(note)
    db.commit()
    ledger.update_status(db, org.id, "concession", note.id, "resolved", segment_id=segment.id)

    dry = retention.purge_expired(db)
    report = retention.purge_expired(db, commit=True)

    assert dry.extracted_items == 1
    assert report.meetings == 1
    assert db.query(LedgerNote).count() == 0
    assert db.query(RecordEvent).count() == 0


# -- evidence chain (prompt 13) --------------------------------------------


def _item_with_history(db, org):
    item = ActionItem(org_id=org.id, kind="poruchenie", title="Справка")
    db.add(item)
    db.commit()
    for status in ("in_progress", "blocked", "in_progress", "done"):
        ledger.update_status(db, org.id, "poruchenie", item.id, status)
    db.commit()
    return item


def test_history_forms_a_valid_hash_chain(db, org):
    item = _item_with_history(db, org)

    check = ledger.verify_history(db, org.id, "poruchenie", item.id)

    assert check.valid and check.broken_at is None
    assert [e.seq for e in check.events] == [0, 1, 2, 3]
    assert len({e.hash for e in check.events}) == 4


def test_editing_an_event_breaks_the_chain(db, org):
    item = _item_with_history(db, org)
    db.execute(text("UPDATE record_events SET reason = 'backdated' WHERE seq = 1"))
    db.commit()

    check = ledger.verify_history(db, org.id, "poruchenie", item.id)

    assert (check.valid, check.broken_at) == (False, 1)


def test_deleting_an_event_breaks_the_chain(db, org):
    item = _item_with_history(db, org)
    db.execute(text("DELETE FROM record_events WHERE seq = 2"))
    db.commit()

    assert ledger.verify_history(db, org.id, "poruchenie", item.id).broken_at == 2


def test_verify_endpoint_returns_the_certificate(data_dir, db, org):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    item = _item_with_history(db, org)
    with TestClient(create_app()) as client:
        cert = client.get(f"/api/ledger/poruchenie/{item.id}/verify").json()
        missing = client.get("/api/ledger/poruchenie/nope/verify")

    assert cert["valid"] is True and cert["algorithm"] == "sha256"
    assert [e["to_status"] for e in cert["events"]] == ["in_progress", "blocked", "in_progress", "done"]
    assert all(len(e["hash"]) == 64 for e in cert["events"])
    assert missing.status_code == 404


def test_migration_chains_events_written_before_hashing(db, org, tmp_path):
    item = _item_with_history(db, org)
    db.execute(text("UPDATE record_events SET seq = NULL, hash = NULL"))
    db.commit()

    run_migrations(db.get_bind())
    db.expire_all()

    assert ledger.verify_history(db, org.id, "poruchenie", item.id).valid
