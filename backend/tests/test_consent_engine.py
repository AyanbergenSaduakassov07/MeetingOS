"""Consent engine: notices, consent log, off-the-record gaps excluded from extraction."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.database import Meeting, Organization, TranscriptSegment
from backend.meetings import consent, intelligence
from backend.tests.test_meeting_intelligence import FakeLLM, _run


@pytest.fixture
def org(db, monkeypatch) -> Organization:
    organization = Organization(name="Club", slug="club")
    db.add(organization)
    db.commit()
    monkeypatch.setenv("SAIDKEEP_ORG_ID", organization.id)
    return organization


@pytest.fixture
def meeting(db, org) -> Meeting:
    row = Meeting(org_id=org.id, title="Weekly", status="completed")
    db.add(row)
    db.flush()
    for i, text in enumerate(["Public remark.", "Secret remark.", "Another public remark."]):
        db.add(TranscriptSegment(meeting_id=row.id, sequence=i, start_ms=i * 1000, end_ms=(i + 1) * 1000, text=text))
    db.commit()
    return row


@pytest.fixture
def client(data_dir):
    from backend.app import create_app

    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.mark.parametrize("jurisdiction", consent.JURISDICTIONS)
@pytest.mark.parametrize("lang", consent.LANGS)
def test_notice_exists_for_every_jurisdiction_and_language(jurisdiction, lang):
    notice = consent.notice_text(jurisdiction, lang)
    assert notice["text"] and notice["lang"] == lang and notice["jurisdiction"] == jurisdiction


def test_unknown_jurisdiction_and_lang_fall_back():
    notice = consent.notice_text("ZZ", "fr")
    assert (notice["jurisdiction"], notice["lang"]) == ("default", "en")


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Let's go off the record for a moment", "en"),
        ("Давайте не записывать этот момент", "ru"),
        ("Мынаны жазбаңыз, өтінемін", "kk"),
        ("жазба жоқ", "kk"),
        ("не записывать", None),
    ],
)
def test_off_record_command_detected(text, lang):
    assert consent.is_off_record_command(text, lang)


def test_ordinary_speech_is_not_a_command():
    assert not consent.is_off_record_command("We agreed to record the budget", "en")


def test_consent_round_trip_and_org_isolation(client, db, org, meeting):
    notice = client.get("/api/consent/notice", params={"jurisdiction": "KZ", "lang": "kk"}).json()
    body = {"notice_version": notice["version"], "granted": True, "participant_name": "Aigerim"}
    created = client.post(f"/api/meetings/{meeting.id}/consents", json=body)
    assert created.status_code == 201, created.text
    listed = client.get(f"/api/meetings/{meeting.id}/consents").json()
    assert [(r["participant_name"], r["granted"], r["notice_version"]) for r in listed] == [("Aigerim", True, "v1-KZ")]
    other = Organization(name="Other", slug="other")
    db.add(other)
    db.commit()
    assert consent.list_consents(db, meeting.id, other.id) == []


def test_consent_requires_a_participant(client, meeting):
    response = client.post(f"/api/meetings/{meeting.id}/consents", json={"notice_version": "v1", "granted": False})
    assert response.status_code == 422


def test_gap_is_excluded_from_extraction_and_visible_in_transcript(client, db, meeting):
    created = client.post(f"/api/meetings/{meeting.id}/gaps", json={"start_s": 1.0, "end_s": 2.0, "reason": "legal"})
    assert created.status_code == 201, created.text
    assert consent.in_gap(db, meeting.id, 1.5) and not consent.in_gap(db, meeting.id, 2.5)

    llm = FakeLLM()
    _run(intelligence.extract_meeting_intelligence(meeting.id, provider=llm, run_verification=False))
    assert llm.calls and all("Secret remark" not in prompt for _, prompt, _ in llm.calls)
    assert any("Public remark" in prompt for _, prompt, _ in llm.calls)

    items = client.get(f"/api/meetings/{meeting.id}/transcript").json()
    assert [i.get("kind", "segment") for i in items] == ["segment", "gap", "segment", "segment"]
    assert items[1]["reason"] == "legal" and items[1]["start_ms"] == 1000


def test_invalid_gap_is_rejected(client, meeting):
    response = client.post(f"/api/meetings/{meeting.id}/gaps", json={"start_s": 5, "end_s": 2})
    assert response.status_code == 422
