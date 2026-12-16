"""Org glossary: terms and aliases reach the ASR prompt, extraction prompt and search."""

from __future__ import annotations

import pytest

from backend.database import Meeting, Organization, User
from backend.meetings import glossary, intelligence, my_work


@pytest.fixture
def org(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.commit()
    return org


def test_add_validates_dedupes_and_is_unique_per_org(db, org):
    row = glossary.add_term(db, org.id, "  ЕСЭДО ", ["esedo", "Есэдо", "ESEDO", "ЕСЭДО"])
    assert (row.term, row.aliases) == ("ЕСЭДО", ["esedo"])  # case-insensitive duplicates of term and alias dropped
    with pytest.raises(glossary.GlossaryError, match="already"):
        glossary.add_term(db, org.id, "есэдо")
    other = Organization(name="B", slug="b")
    db.add(other)
    db.commit()
    glossary.add_term(db, other.id, "ЕСЭДО")  # same term in another org is fine
    with pytest.raises(glossary.GlossaryError):
        glossary.add_term(db, org.id, "   ")
    with pytest.raises(glossary.GlossaryError):
        glossary.add_term(db, org.id, "X", [f"a{i}" for i in range(glossary.MAX_ALIASES + 1)])


def test_asr_prompt_lists_terms_within_the_cap(db, org):
    assert glossary.asr_prompt(db, org.id) is None
    for i in range(200):
        glossary.add_term(db, org.id, f"Term{i:03d}")
    prompt = glossary.asr_prompt(db, org.id)
    assert prompt.startswith("Term000, Term001") and len(prompt) <= glossary.ASR_PROMPT_CHARS


def test_extraction_prompt_carries_aliases(db, org):
    glossary.add_term(db, org.id, "Bitrix24", ["битрикс", "bitrix"])
    hint = glossary.extraction_hint(db, org.id)
    prompt = intelligence._build_prompt("decisions", [], glossary_hint=hint)
    assert "Bitrix24 (also: битрикс, bitrix)" in prompt


def test_search_finds_a_record_by_any_alias(db, org):
    from backend.database import ActionItem

    glossary.add_term(db, org.id, "Bitrix24", ["битрикс"])
    db.add(ActionItem(org_id=org.id, title="Connect Bitrix24 webhook"))
    db.add(User(org_id=org.id, email="a@x.kz", full_name="Aigerim"))
    db.add(Meeting(org_id=org.id, title="Weekly"))
    db.commit()
    assert [h.label for h in my_work.search(db, org.id, "битрикс")] == ["Connect Bitrix24 webhook"]
    assert my_work.search(db, org.id, "unrelated") == []


@pytest.mark.parametrize(("role", "write"), [("employee", 403), ("auditor", 403), ("admin", 201)])
def test_only_admins_edit_everyone_reads(data_dir, role, write):
    from fastapi.testclient import TestClient

    from backend import auth
    from backend.app import create_app
    from backend.database import new_session
    from backend.meetings.accounts import OrgUser

    app = create_app()
    with TestClient(app) as client:
        with new_session() as s:
            org_id = s.query(Organization).first().id
            user = User(org_id=org_id, email="u@x.kz", full_name="U")
            s.add(user)
            s.commit()
            user_id = user.id
        app.dependency_overrides[auth.current_org_user] = lambda: OrgUser(org_id, user_id=user_id, role=role)
        assert client.get("/api/glossary").status_code == 200
        posted = client.post("/api/glossary", json={"term": "ЕСЭДО", "aliases": ["esedo"]})
        assert posted.status_code == write
        if role == "admin":
            assert client.post("/api/glossary", json={"term": "есэдо"}).status_code == 422
            assert client.delete(f"/api/glossary/{posted.json()['id']}").status_code == 204
            assert client.delete("/api/glossary/nope").status_code in (403, 404)


def test_alias_with_comma_is_refused_but_stored_rows_still_read(db, org):
    with pytest.raises(glossary.GlossaryError, match="comma"):
        glossary.add_term(db, org.id, "Acme", ["Acme, Inc"])
    row = glossary.add_term(db, org.id, "Acme", ["acme"])
    with pytest.raises(glossary.GlossaryError, match="comma"):
        glossary.update_term(db, org.id, row.id, "Acme", ["a,b"])
    legacy = glossary.GlossaryTerm(org_id=org.id, term="Old", term_key="old", aliases=["x, y"])  # written before the rule
    db.add(legacy)
    db.commit()
    assert [r.aliases for r in glossary.list_terms(db, org.id) if r.term == "Old"] == [["x, y"]]


@pytest.mark.parametrize("role", ["admin", "employee", "auditor"])
def test_put_endpoint(data_dir, role):
    from fastapi.testclient import TestClient

    from backend import auth
    from backend.app import create_app
    from backend.database import new_session
    from backend.meetings.accounts import OrgUser

    app = create_app()
    with TestClient(app) as client:
        with new_session() as s:
            org_id = s.query(Organization).first().id
            user = User(org_id=org_id, email="u@x.kz", full_name="U")
            s.add(user)
            s.commit()
            user_id = user.id
            a = glossary.add_term(s, org_id, "Alpha")
            glossary.add_term(s, org_id, "Beta")
            a_id = a.id
        app.dependency_overrides[auth.current_org_user] = lambda: OrgUser(org_id, user_id=user_id, role=role)
        body = {"term": "Alpha2", "aliases": ["al"]}
        res = client.put(f"/api/glossary/{a_id}", json=body)
        if role != "admin":
            assert res.status_code == 403
            return
        assert res.status_code == 200
        assert res.json()["term"] == "Alpha2"
        assert client.put(f"/api/glossary/{a_id}", json={"term": "beta"}).status_code == 422
        assert client.put("/api/glossary/nope", json=body).status_code == 404
        assert client.put(f"/api/glossary/{a_id}", json={"term": "Alpha2", "aliases": ["x" * 2] * 41}).status_code == 422


def test_hint_is_capped_and_short_aliases_refused(db, org):
    for i in range(300):
        glossary.add_term(db, org.id, f"Term{i:03d}", ["alias-" + "x" * 40])
    assert len(glossary.extraction_hint(db, org.id)) < glossary.EXTRACTION_HINT_CHARS + 300
    with pytest.raises(glossary.GlossaryError, match="alias"):
        glossary.add_term(db, org.id, "Short", ["b"])


def test_update_term_renames_replaces_aliases_and_rejects_clashes(db, org):
    a = glossary.add_term(db, org.id, "Bitrix24", ["битрикс"])
    glossary.add_term(db, org.id, "ЕСЭДО")
    row = glossary.update_term(db, org.id, a.id, "Bitrix 24", ["bitrix"])
    assert (row.term, row.aliases) == ("Bitrix 24", ["bitrix"])
    assert glossary.update_term(db, org.id, a.id, "Bitrix 24", ["x1"]).term == "Bitrix 24"  # same term keeps its own key
    with pytest.raises(glossary.GlossaryError, match="already"):
        glossary.update_term(db, org.id, a.id, "есэдо")
    assert glossary.update_term(db, org.id, "missing", "Z") is None
    other = Organization(name="B", slug="b")
    db.add(other)
    db.commit()
    assert glossary.update_term(db, other.id, a.id, "Hijack") is None  # another org's term is invisible
