"""Handover: a person's open work moves to someone else in one action, with history."""

from __future__ import annotations

import pytest

from backend.database import ActionItem, Decision, Organization, User
from backend.meetings import handover, ledger


@pytest.fixture
def team(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    leaving = User(org_id=org.id, email="a@acme.kz", full_name="Айгерим")
    taking = User(org_id=org.id, email="b@acme.kz", full_name="Бек")
    db.add_all([leaving, taking])
    db.flush()
    open_task = ActionItem(org_id=org.id, title="Send the report", assignee_id=leaving.id, status="open")
    done_task = ActionItem(org_id=org.id, title="Old", assignee_id=leaving.id, status="done")
    decision = Decision(org_id=org.id, title="Use Bitrix", decision_maker_id=leaving.id, status="proposed")
    db.add_all([open_task, done_task, decision])
    db.commit()
    return org, leaving, taking, open_task, done_task, decision


def test_pack_lists_only_open_records(db, team):
    org, leaving, *_ = team
    pack = handover.build_pack(db, org.id, leaving.id)
    assert sorted(r.text for r in pack.open_records) == ["Send the report", "Use Bitrix"]
    assert pack.person_name == "Айгерим"


def test_reassign_moves_open_work_and_writes_a_valid_event(db, team):
    org, leaving, taking, open_task, done_task, decision = team
    assert handover.reassign(db, org.id, leaving.id, taking.id, actor_id=leaving.id) == 2
    db.refresh(open_task)
    db.refresh(done_task)
    db.refresh(decision)
    assert (open_task.assignee_id, decision.decision_maker_id) == (taking.id, taking.id)
    assert done_task.assignee_id == leaving.id, "closed work keeps its owner"
    history = ledger.record_history(db, org.id, "action_item", open_task.id)
    assert "handover" in (history[-1].reason or "")
    assert ledger.verify_history(db, org.id, "action_item", open_task.id).valid


def test_reassign_refuses_self_other_org_and_inactive(db, team):
    org, leaving, taking, *_ = team
    with pytest.raises(handover.HandoverError):
        handover.reassign(db, org.id, leaving.id, leaving.id)
    stranger = Organization(name="Other", slug="other")
    db.add(stranger)
    db.flush()
    outsider = User(org_id=stranger.id, email="c@o.kz", full_name="C")
    db.add(outsider)
    db.commit()
    with pytest.raises(handover.HandoverError):
        handover.reassign(db, org.id, leaving.id, outsider.id)
    taking.is_active = False
    db.commit()
    with pytest.raises(handover.HandoverError, match="not active"):
        handover.reassign(db, org.id, leaving.id, taking.id)


@pytest.mark.parametrize(("role", "expected"), [("employee", 403), ("auditor", 403), ("admin", 200)])
def test_only_admins_use_the_handover_api(data_dir, role, expected):
    from fastapi.testclient import TestClient

    from backend import auth
    from backend.app import create_app
    from backend.database import new_session
    from backend.meetings.accounts import OrgUser

    app = create_app()
    with TestClient(app) as client:
        with new_session() as s:
            org = s.query(Organization).first()
            a = User(org_id=org.id, email="a@x.kz", full_name="A")
            b = User(org_id=org.id, email="b@x.kz", full_name="B")
            s.add_all([a, b])
            s.flush()
            s.add(ActionItem(org_id=org.id, title="T", assignee_id=a.id, status="open"))
            s.commit()
            org_id, a_id, b_id = org.id, a.id, b.id
        app.dependency_overrides[auth.current_org_user] = lambda: OrgUser(org_id, user_id=a_id, role=role)
        assert client.get(f"/api/people/{a_id}/handover").status_code == expected
        posted = client.post(f"/api/people/{a_id}/handover", json={"to_user_id": b_id})
        assert posted.status_code == expected
        if role == "admin":
            assert posted.json() == {"moved": 1}


def test_old_open_record_is_not_hidden_by_many_closed_ones(db, team):
    from datetime import UTC, datetime, timedelta

    org, leaving, taking, open_task, *_ = team
    open_task.created_at = datetime.now(UTC) - timedelta(days=400)
    db.add_all(
        ActionItem(org_id=org.id, title=f"done {i}", assignee_id=leaving.id, status="done")
        for i in range(ledger.MAX_LIMIT + 5)
    )
    db.commit()
    assert open_task.id in {r.id for r in handover.build_pack(db, org.id, leaving.id).open_records}
    assert handover.reassign(db, org.id, leaving.id, taking.id) == 2
