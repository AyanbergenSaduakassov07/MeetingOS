"""GET /api/session tells the web client who is an admin, by the same rule as require_admin."""

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.auth import API_KEY_ENV
from backend.database import Organization, User

KEY = "test-key-0123456789abcdef"


@pytest.fixture
def team(db, monkeypatch):
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    from backend.meetings.accounts import issue_credential

    org = Organization(name="Alpha", slug="alpha")
    db.add(org)
    db.flush()
    headers = {}
    for role in ("admin", "employee", "auditor"):
        user = User(org_id=org.id, email=f"{role}@example.org", full_name=role.title(), role=role)
        db.add(user)
        db.flush()
        headers[role] = {"Authorization": f"Bearer {issue_credential(db, org.id, user.id, 'api')[1]}"}
    db.commit()
    with TestClient(create_app()) as client:
        yield client, headers


@pytest.mark.parametrize(("role", "is_admin"), [("admin", True), ("employee", False), ("auditor", False)])
def test_team_roles(team, role, is_admin):
    client, headers = team
    body = client.get("/api/session", headers=headers[role]).json()
    assert body["role"] == role and body["is_admin"] is is_admin and body["authenticated"] is True


def test_unauthenticated_team_request_is_not_admin(team):
    body = team[0].get("/api/session").json()
    assert body["authenticated"] is False and not body.get("is_admin") and "role" not in body


def test_shared_key_caller_is_admin(monkeypatch, data_dir):
    monkeypatch.setenv(API_KEY_ENV, KEY)
    with TestClient(create_app()) as client:
        assert client.get("/api/session").json().get("is_admin") is not True
        body = client.get("/api/session", headers={"Authorization": f"Bearer {KEY}"}).json()
    assert body["is_admin"] is True


def test_single_user_mode_is_admin(monkeypatch, data_dir):
    monkeypatch.delenv(API_KEY_ENV, raising=False)
    with TestClient(create_app()) as client:
        assert client.get("/api/session").json()["is_admin"] is True
