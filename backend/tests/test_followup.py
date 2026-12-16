"""Follow-up agent: AI-labelled draft in the counterparty's language, sent only after human approval."""

from __future__ import annotations

import pytest
from sqlalchemy import inspect
from fastapi.testclient import TestClient

from backend.ai.base import Completion, ProviderConfig, Usage
from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import Meeting, Organization, ensure_default_org
from backend.database.models import AgentRun, Commitment, User
from backend.meetings import agreed_points, entities, followup
from backend.meetings.accounts import issue_credential

KEY = "test-key-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {KEY}"}
POINTS = [{"text": {"en": "Delivery in Q3", "ru": "Поставка в 3 квартале", "kk": "Жеткізу 3 тоқсанда"}}]


class FakeLLM:
    def __init__(self, reply="WORDED BODY", fail=False):
        self.reply, self.fail = reply, fail
        self.config = ProviderConfig(name="fake", model="fake", api_key_env="NONE")
        self.prompts: list[str] = []

    async def generate(self, prompt, *, system=None, max_tokens=None, temperature=None):
        self.prompts.append(prompt)
        if self.fail:
            raise RuntimeError("provider down")
        return Completion(text=self.reply, model="fake", usage=Usage(1, 1))


@pytest.fixture
def env(monkeypatch, data_dir, db):
    monkeypatch.setenv(API_KEY_ENV, KEY)
    ensure_default_org()
    org = db.query(Organization).first()
    meeting = Meeting(org_id=org.id, title="Talks", status="ended")
    db.add(meeting)
    db.flush()
    party = entities.create(db, org.id, "Samruk-Energy")
    db.add(Commitment(org_id=org.id, meeting_id=meeting.id, text="Send estimate", counterparty="Samruk-Energy"))
    db.commit()
    agreed_points.create_set(db, org.id, meeting.id, POINTS, None)
    llm = FakeLLM()
    monkeypatch.setattr("backend.ai.get_llm_provider", lambda: llm)
    with TestClient(create_app()) as client:
        yield client, meeting, party, org, llm


def _draft(client, meeting, party, language="ru"):
    return client.post(
        f"/api/meetings/{meeting.id}/followup", json={"entity_id": party.id, "language": language}, headers=AUTH
    )


def _approve(client, approval_id):
    client.post(f"/api/approvals/{approval_id}/review", json={"reviewers": ["Boss"]}, headers=AUTH)
    ok = client.post(f"/api/approvals/{approval_id}/approve", json={"approver_name": "Boss"}, headers=AUTH)
    assert ok.status_code == 200, ok.text


@pytest.mark.parametrize("language", ["en", "ru", "kk"])
def test_draft_is_in_target_language_ai_labelled_and_unsent(env, db, language):
    client, meeting, party, _, llm = env
    r = _draft(client, meeting, party, language)
    assert r.status_code == 201, r.text
    text = r.json()["text"]
    assert text.startswith(f"[{followup.AI_LABEL[language]}]") and "WORDED BODY" in text
    assert r.json()["state"] == "draft" and r.json()["language"] == language
    assert POINTS[0]["text"][language] in llm.prompts[0] and "Send estimate" in llm.prompts[0]
    assert db.query(AgentRun).filter_by(agent="followup", action="sent").count() == 0


def test_llm_failure_falls_back_to_template(env):
    client, meeting, party, _, llm = env
    llm.fail = True
    text = _draft(client, meeting, party, "ru").json()["text"]
    assert "Согласованные пункты" in text and "Поставка в 3 квартале" in text and "Send estimate" in text


def test_unapproved_send_is_refused(env, db):
    client, meeting, party, _, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    assert client.post(f"/api/followup/{approval_id}/send", headers=AUTH).status_code == 409
    client.post(f"/api/approvals/{approval_id}/review", json={"reviewers": ["Boss"]}, headers=AUTH)
    assert client.post(f"/api/followup/{approval_id}/send", headers=AUTH).status_code == 409
    assert db.query(AgentRun).filter_by(action="sent").count() == 0


def test_approved_send_works_once_and_is_idempotent(env, db):
    client, meeting, party, _, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    _approve(client, approval_id)
    first = client.post(f"/api/followup/{approval_id}/send", headers=AUTH)
    second = client.post(f"/api/followup/{approval_id}/send", headers=AUTH)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() and first.json()["message"].startswith("[")
    assert db.query(AgentRun).filter_by(agent="followup", action="sent", trigger_id=approval_id).count() == 1


def test_other_orgs_meeting_and_missing_party_are_404(env, db, monkeypatch):
    client, meeting, party, org, _ = env
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.flush()
    foreign = Meeting(org_id=other.id, title="Theirs", status="ended")
    admin = User(org_id=org.id, full_name="Admin", email="a@example.test", role="admin")
    db.add_all([foreign, admin])
    db.flush()
    token = issue_credential(db, org.id, admin.id, "api")[1]
    db.commit()
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")  # shared-key mode cannot tell two orgs apart
    with TestClient(create_app(), headers={"Authorization": f"Bearer {token}"}) as scoped:
        body = {"entity_id": party.id, "language": "en"}
        assert scoped.post(f"/api/meetings/{foreign.id}/followup", json=body).status_code == 404
        assert (
            scoped.post(f"/api/meetings/{meeting.id}/followup", json={**body, "entity_id": "nope"}).status_code == 404
        )
        assert scoped.post("/api/followup/missing/send").status_code == 404


def test_bad_language_and_empty_facts_are_409(env, db):
    client, meeting, party, org, _ = env
    assert _draft(client, meeting, party, "de").status_code == 409
    empty = Meeting(org_id=org.id, title="Empty", status="ended")
    db.add(empty)
    db.commit()
    lonely = entities.create(db, org.id, "Lonely LLP")
    assert _draft(client, empty, lonely).status_code == 409


def _employee(db, org, monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    user = User(org_id=org.id, full_name="Eve", email="eve@example.test", role="employee")
    db.add(user)
    db.flush()
    token = issue_credential(db, org.id, user.id, "api")[1]
    db.commit()
    return {"Authorization": f"Bearer {token}"}


def test_private_meeting_followup_is_hidden_from_other_users(env, db, monkeypatch):
    client, meeting, party, org, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    _approve(client, approval_id)
    eve = _employee(db, org, monkeypatch)
    meeting.visibility = "private"
    db.commit()
    assert client.post(f"/api/followup/{approval_id}/send", headers=eve).status_code == 404
    assert client.post(f"/api/approvals/{approval_id}/review", json={"reviewers": ["x"]}, headers=eve).status_code == 404


def test_signed_followup_can_still_be_sent(env, db):
    client, meeting, party, _, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    _approve(client, approval_id)
    client.post(f"/api/approvals/{approval_id}/sign", headers=AUTH)
    assert client.post(f"/api/followup/{approval_id}/send", headers=AUTH).status_code == 200


def test_followup_draft_not_listed_as_minutes_in_my_work(env, db):
    from backend.meetings import my_work

    client, meeting, party, org, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    client.post(f"/api/approvals/{approval_id}/review", json={"reviewers": []}, headers=AUTH)
    assert my_work._approvals(db, org.id, None) == []


def test_retention_purge_removes_followup_approval(env, db):
    from datetime import UTC, datetime, timedelta

    from backend.database.models import Approval
    from backend.meetings import retention

    client, meeting, party, org, _ = env
    _draft(client, meeting, party)
    org.retention_days = 30
    meeting.created_at = datetime.now(UTC) - timedelta(days=90)
    db.commit()
    retention.purge_expired(db, commit=True)
    assert db.query(Approval).filter_by(artifact_type="followup").count() == 0


def test_losing_a_send_race_hits_the_unique_index_and_returns_the_first_record(env, db, monkeypatch):
    from sqlalchemy.exc import IntegrityError

    client, meeting, party, _, _ = env
    approval_id = _draft(client, meeting, party).json()["id"]
    _approve(client, approval_id)
    first = followup.send(db, approval_id)
    real = followup._sent_run
    calls = []

    def blind_first_lookup(session, aid):  # the racer checked before the winner committed
        calls.append(aid)
        return None if len(calls) == 1 else real(session, aid)

    monkeypatch.setattr(followup, "_sent_run", blind_first_lookup)
    second = followup.send(db, approval_id)
    assert len(calls) == 2 and second == first
    assert db.query(AgentRun).filter_by(agent="followup", action="sent", trigger_id=approval_id).count() == 1
    db.add(AgentRun(org_id=db.query(Organization).first().id, agent="followup", action="sent", trigger_id=approval_id))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_sent_once_migration_is_idempotent_and_tolerates_duplicates(env, db):
    from backend.database import migrations
    from backend.database.models import SENT_ONCE_INDEX

    engine = db.get_bind()
    migrations._migrate_sent_once(engine, {"agent_runs"})
    migrations._migrate_sent_once(engine, {"agent_runs"})  # repeat is a no-op

    def index_names():
        return {i["name"] for i in inspect(engine).get_indexes("agent_runs")}

    assert SENT_ONCE_INDEX in index_names()
    with engine.begin() as conn:
        conn.exec_driver_sql(f"DROP INDEX {SENT_ONCE_INDEX}")
        org = db.query(Organization).first().id
        for i in (1, 2):
            conn.exec_driver_sql(
                "INSERT INTO agent_runs (id, org_id, agent, action, trigger_id, created_at) "
                f"VALUES ('d{i}', '{org}', 'followup', 'sent', 'dup', CURRENT_TIMESTAMP)"
            )
    migrations._migrate_sent_once(engine, {"agent_runs"})  # duplicates: logged, not raised
    assert SENT_ONCE_INDEX not in index_names()
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM agent_runs WHERE trigger_id = 'dup'").scalar() == 2


def test_position_compiles_per_dialect():
    from sqlalchemy import column
    from sqlalchemy.dialects import postgresql, sqlite

    from backend.meetings.scope import _position

    expr = _position(column("a"), ":")
    assert str(expr.compile(dialect=sqlite.dialect())).startswith("instr(")
    assert str(expr.compile(dialect=postgresql.dialect())).startswith("strpos(")


def test_followup_scope_guards_negative_substr_length():
    from sqlalchemy import column
    from sqlalchemy.dialects import postgresql, sqlite

    from backend.meetings.scope import _followup_meeting_id

    expr = _followup_meeting_id(column("a"))
    assert "CASE WHEN (instr(" in str(expr.compile(dialect=sqlite.dialect()))
    assert "CASE WHEN (strpos(" in str(expr.compile(dialect=postgresql.dialect()))
