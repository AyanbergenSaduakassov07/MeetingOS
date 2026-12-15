"""Tenant and visibility contracts through the application router."""

import secrets
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.database import Decision, Document, Meeting, Organization, User
from backend.database.models import Approval, LiveSession, Speaker


@pytest.fixture
def tenants(db, monkeypatch) -> Iterator[dict]:
    monkeypatch.setenv("SAIDKEEP_TEAMS", "1")
    from backend.meetings.accounts import issue_credential

    a = Organization(name="Alpha", slug="alpha")
    b = Organization(name="Beta", slug="beta")
    db.add_all([a, b])
    db.flush()
    owner = User(org_id=a.id, email="owner@example.org", full_name="Owner", department="Engineering", role="admin")
    teammate = User(org_id=a.id, email="peer@example.org", full_name="Peer", department="Engineering")
    colleague = User(org_id=a.id, email="other@example.org", full_name="Other", department="Finance")
    outsider = User(org_id=b.id, email="owner@example.org", full_name="Beta Owner", role="admin")
    db.add_all([owner, teammate, colleague, outsider])
    db.flush()
    private = Meeting(org_id=a.id, title="Private meeting", visibility="private", created_by_id=owner.id)
    team = Meeting(org_id=a.id, title="Team meeting", visibility="team", created_by_id=owner.id)
    shared = Meeting(org_id=a.id, title="Organization meeting", visibility="org", created_by_id=owner.id)
    beta = Meeting(org_id=b.id, title="Beta meeting", visibility="org", created_by_id=outsider.id)
    db.add_all([private, team, shared, beta])
    db.flush()
    decision = Decision(org_id=a.id, meeting_id=private.id, title="Private decision")
    document = Document(org_id=a.id, meeting_id=private.id, title="Private document", doc_type="other", storage_path="")
    live = LiveSession(org_id=a.id, meeting_id=private.id)
    speaker = Speaker(meeting_id=private.id, display_label="Private speaker")
    approval = Approval(
        org_id=a.id,
        artifact_type="minutes",
        artifact_id=private.id,
        language="original",
        version=1,
        text="Private minutes",
        ai_draft="Private minutes",
    )
    db.add_all([decision, document, live, speaker, approval])
    db.flush()
    headers = {
        user.id: {"Authorization": f"Bearer {issue_credential(db, user.org_id, user.id, 'api')[1]}"}
        for user in (owner, teammate, colleague, outsider)
    }
    ids = {
        "org_id": a.id,
        "meeting_id": private.id,
        "decision_id": decision.id,
        "document_id": document.id,
        "person_id": owner.id,
        "session_id": live.id,
        "speaker_id": speaker.id,
        "approval_id": approval.id,
        "kind": "decision",
        "beta": beta.id,
        "owner": owner.id,
        "teammate": teammate.id,
        "colleague": colleague.id,
        "outsider": outsider.id,
        "team": team.id,
        "shared": shared.id,
    }
    db.commit()
    app = create_app()
    with TestClient(app) as client:
        yield {"app": app, "client": client, "headers": headers, **ids}


def test_visibility_in_routes_and_audit(tenants) -> None:
    client = tenants["client"]
    for actor, names in (
        ("owner", ("meeting_id", "team", "shared")),
        ("teammate", ("team", "shared")),
        ("colleague", ("shared",)),
        ("outsider", ("beta",)),
    ):
        headers = tenants["headers"][tenants[actor]]
        response = client.get("/api/meetings", headers=headers)
        assert response.status_code == 200
        assert {row["id"] for row in response.json()} == {tenants[name] for name in names}
        response = client.get(f"/api/meetings/{tenants['meeting_id']}", headers=headers)
        assert response.status_code == (200 if actor == "owner" else 404)
        response = client.get("/api/documents", headers=headers)
        assert {row["id"] for row in response.json()} == ({tenants["document_id"]} if actor == "owner" else set())

    path = "/api/audit"
    headers = tenants["headers"][tenants["owner"]]
    response = client.get(path, headers=headers, params={"object_id": tenants["meeting_id"], "action": "view"})
    assert response.status_code == 200
    assert any(event["user_id"] == tenants["owner"] for event in response.json())
    headers = tenants["headers"][tenants["outsider"]]
    assert client.get(path, headers=headers, params={"object_id": tenants["meeting_id"]}).json() == []
    headers = tenants["headers"][tenants["teammate"]]
    assert client.get(path, headers=headers).status_code == 403


def test_password_and_revocable_tokens(tenants, db) -> None:
    from backend.meetings.accounts import set_password

    client = tenants["client"]
    password = secrets.token_urlsafe(24)
    set_password(db, tenants["org_id"], tenants["owner"], password)
    db.commit()
    auth = {"organization": "alpha", "email": "owner@example.org", "password": password}
    assert client.post("/api/session", json=auth).status_code == 204
    assert client.get("/api/session").json()["role"] == "admin"
    issued = client.post("/api/session/tokens")
    assert issued.status_code == 201
    token = issued.json()
    link = client.post("/api/session/telegram-link")
    assert link.status_code == 201 and link.json()["code"]
    assert client.delete("/api/session").status_code == 204
    bearer = {"Authorization": f"Bearer {token['token']}"}
    assert client.post("/api/session/telegram-link", headers=bearer).status_code == 403
    assert client.get("/api/meetings", headers=bearer).status_code == 200
    assert client.delete(f"/api/session/tokens/{token['id']}", headers=bearer).status_code == 204
    assert client.get("/api/meetings", headers=bearer).status_code == 401


# Titles that exist only in org A; any of them in an org-B response is a leak.
_ALPHA_MARKERS = (
    "Private meeting",
    "Team meeting",
    "Organization meeting",
    "Private decision",
    "Private document",
    "Private speaker",
    "Private minutes",
)


def _alpha_value(param: str, tenants: dict) -> str:
    """Fill a path parameter with an org-A id so the route has something to leak."""
    by_name = {
        "meeting_id": "meeting_id",
        "decision_id": "decision_id",
        "document_id": "document_id",
        "person_id": "person_id",
        "user_id": "person_id",
        "session_id": "session_id",
        "org_id": "org_id",
        "speaker_id": "speaker_id",
        "approval_id": "approval_id",
        "kind": "kind",
        "record_id": "decision_id",
    }
    key = by_name.get(param) or (param.endswith("_id") and "meeting_id") or "meeting_id"
    return tenants[key]


def _api_routes(app):
    """Every HTTP route, including those behind FastAPI's lazily included routers."""
    for route in app.routes:
        candidates = getattr(route, "effective_candidates", None)
        for candidate in candidates() if candidates else (route,):
            if getattr(candidate, "methods", None) and candidate.path.startswith("/api/"):
                yield candidate


def test_every_route_refuses_another_tenants_ids(tenants) -> None:
    client, outsider = tenants["client"], tenants["headers"][tenants["outsider"]]
    walked = 0
    for route in _api_routes(tenants["app"]):
        params = {name: _alpha_value(name, tenants) for name in route.param_convertors}
        # request_db skips these path params because the ledger checks them; nobody else may use them.
        assert not {"kind", "record_id"} & set(params) or route.path.startswith("/api/ledger"), route.path
        path = route.path.format(**params)
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            response = client.request(method, path, headers=outsider, params={"org_id": tenants["org_id"]})
            walked += 1
            label = f"{method} {route.path}"
            assert not any(marker in response.text for marker in _ALPHA_MARKERS), f"{label} leaked org A data"
            if params:
                assert response.status_code >= 400, f"{label} answered {response.status_code} for org A ids"
    assert walked >= 40, f"only {walked} routes walked; router enumeration broke"


def test_live_audio_socket_refuses_another_tenant(tenants) -> None:
    from starlette.websockets import WebSocketDisconnect

    path = f"/api/live/sessions/{tenants['session_id']}/audio"
    outsider = tenants["headers"][tenants["outsider"]]
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        tenants["client"].websocket_connect(path, headers=outsider) as socket,
    ):
        socket.receive_bytes()
    assert closed.value.code == 4404


def test_one_org_cannot_turn_off_another_orgs_redaction(tenants) -> None:
    from backend.meetings import redaction

    client, headers = tenants["client"], tenants["headers"]
    body = {"enabled": True, "rules": ["email"]}
    try:
        assert client.put("/api/privacy/redaction", json=body, headers=headers[tenants["owner"]]).status_code == 200
        member = client.put("/api/privacy/redaction", json={"enabled": False}, headers=headers[tenants["teammate"]])
        assert member.status_code == 403
        off = client.put("/api/privacy/redaction", json={"enabled": False}, headers=headers[tenants["outsider"]])
        assert off.status_code == 200
        assert off.json()["enabled"] is False
        # Alpha still has redaction on, so text of unknown origin stays redacted.
        assert "[redacted:email]" in redaction.redact_for_egress("mail a@b.kz")
        alpha = client.get("/api/privacy", headers=headers[tenants["owner"]]).json()["redaction"]
        assert alpha["enabled"] is True
    finally:
        redaction.reset_org_configs()


def test_minutes_approval_is_scoped_and_audited(tenants) -> None:
    client, headers = tenants["client"], tenants["headers"]
    owner, outsider = headers[tenants["owner"]], headers[tenants["outsider"]]
    draft = client.put(f"/api/meetings/{tenants['shared']}/minutes/draft", json={"text": "Minutes"}, headers=owner)
    assert draft.status_code == 200, draft.text
    approval_id = draft.json()["id"]
    review = {"reviewers": ["Owner"]}
    assert client.post(f"/api/approvals/{approval_id}/review", json=review, headers=outsider).status_code == 404
    assert client.post(f"/api/approvals/{approval_id}/review", json=review, headers=owner).status_code == 200
    impostor = headers[tenants["teammate"]]
    forged = client.post(f"/api/approvals/{approval_id}/approve", json={"approver_name": "Owner"}, headers=impostor)
    assert forged.status_code == 409, "a member approved under the reviewer's typed name"
    approved = client.post(f"/api/approvals/{approval_id}/approve", json={"approver_name": "Owner"}, headers=owner)
    assert approved.status_code == 200, approved.text
    events = client.get("/api/audit", headers=owner, params={"object_id": approval_id, "action": "approve"}).json()
    assert [event["user_id"] for event in events] == [tenants["owner"]]


def test_record_details_respect_linked_meeting_visibility(db, tenants) -> None:
    decision = Decision(
        org_id=tenants["org_id"],
        meeting_id=tenants["shared"],
        title="Public decision",
        supersedes_id=tenants["decision_id"],
    )
    db.add(decision)
    db.commit()
    client, headers = tenants["client"], tenants["headers"]
    path = f"/api/ledger/decision/{decision.id}/details"
    owner = client.get(path, headers=headers[tenants["owner"]])
    teammate = client.get(path, headers=headers[tenants["teammate"]])
    private = client.get(f"/api/ledger/decision/{tenants['decision_id']}/details", headers=headers[tenants["teammate"]])

    assert (owner.status_code, teammate.status_code, private.status_code) == (200, 200, 404)
    assert [record["id"] for record in owner.json()["linked_records"]] == [tenants["decision_id"]]
    assert teammate.json()["linked_records"] == []


def test_only_an_admin_of_the_org_can_place_a_legal_hold(tenants) -> None:
    client, headers = tenants["client"], tenants["headers"]
    path, body = f"/api/meetings/{tenants['shared']}/legal-hold", {"reason": "Audit", "placed_by": "Owner"}
    assert client.put(path, json=body, headers=headers[tenants["outsider"]]).status_code == 404
    assert client.put(path, json=body, headers=headers[tenants["teammate"]]).status_code == 403
    assert client.put(path, json=body, headers=headers[tenants["owner"]]).json()["held"] is True
    assert client.delete(path, headers=headers[tenants["teammate"]]).status_code == 403


def test_owner_renames_meeting_and_others_cannot(tenants) -> None:
    client, headers = tenants["client"], tenants["headers"]
    url = f"/api/meetings/{tenants['shared']}"

    renamed = client.patch(url, json={"title": "  Board sync  "}, headers=headers[tenants["owner"]])
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Board sync"

    assert client.patch(url, json={"title": "   "}, headers=headers[tenants["owner"]]).status_code == 422
    assert client.patch(url, json={"title": "Taken"}, headers=headers[tenants["colleague"]]).status_code in (403, 404)
    assert client.patch(url, json={"title": "Taken"}, headers=headers[tenants["outsider"]]).status_code == 404
    both = client.patch(url, json={"title": "X", "visibility": "org"}, headers=headers[tenants["owner"]])
    assert both.status_code == 501
