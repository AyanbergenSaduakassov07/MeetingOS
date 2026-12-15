"""Consent engine: notices, consent log, off-the-record gaps excluded from extraction."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.ai.base import ProviderConfig
from backend.database import (
    ConsentRecord,
    Decision,
    Evidence,
    Meeting,
    OffRecordGap,
    Organization,
    Topic,
    TranscriptSegment,
)
from backend.meetings import consent, copilot, curation, intelligence, retention, segmentation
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
        ("Let's go off the record", "en"),
        ("Давайте не записывать этот момент", "ru"),
        ("Мынаны жазбаңыз, өтінемін", "kk"),
        ("жазба жоқ", "kk"),
        ("не записывать", None),
    ],
)
def test_off_record_command_detected(text, lang):
    assert consent.is_off_record_command(text, lang)


@pytest.mark.parametrize(
    "text",
    [
        "We agreed to record the budget",
        "The minutes say we went off the record last week and nobody objected to that",
        "She is the offer the record",
        "Это не записывать-ся в протокол долго и подробно, как мы договаривались",
    ],
)
def test_ordinary_speech_is_not_a_command(text):
    assert not consent.is_off_record_command(text)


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


def _gap(client, meeting, start=1.0, end=2.0):
    return client.post(f"/api/meetings/{meeting.id}/gaps", json={"start_s": start, "end_s": end})


@pytest.mark.parametrize("end", ["1e400", "-1", "0"])
def test_non_finite_or_backwards_gap_is_rejected_and_transcript_stays_readable(client, meeting, end):
    response = client.post(
        f"/api/meetings/{meeting.id}/gaps",
        content=f'{{"start_s": 0, "end_s": {end}}}',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    assert client.get(f"/api/meetings/{meeting.id}/transcript").status_code == 200


def test_add_gap_service_rejects_nan(db, org, meeting):
    with pytest.raises(consent.ConsentError):
        consent.add_gap(
            db, org_id=org.id, meeting_id=meeting.id, start_s=0, end_s=float("inf"), reason=None, created_by=None
        )


def test_transcript_blanks_gapped_text(client, meeting):
    _gap(client, meeting)
    items = client.get(f"/api/meetings/{meeting.id}/transcript").json()
    secret = next(i for i in items if i["kind"] == "segment" and i["redacted"])
    assert secret["text"] == "" and (secret["start_ms"], secret["end_ms"]) == (1000, 2000)
    assert "Secret" not in str(items)
    assert [i["text"] for i in items if i["kind"] == "segment" and not i["redacted"]] == [
        "Public remark.",
        "Another public remark.",
    ]


class _Embedder:
    def __init__(self):
        self.config = ProviderConfig(name="fake", model="fake", api_key_env="NONE", supports_embeddings=True)
        self.seen: list[str] = []

    async def embed(self, texts):
        self.seen.extend(texts)
        return [[1.0, 0.0] for _ in texts]


def test_copilot_embedding_and_retrieval_skip_gapped_segments(client, db, meeting):
    _gap(client, meeting)
    embedder = _Embedder()
    assert _run(copilot.ensure_segment_embeddings(db, meeting.id, embedder=embedder)) == 2
    assert not any("Secret" in t for t in embedder.seen)
    # Even a vector stored before the gap existed must not be retrieved.
    secret = db.query(TranscriptSegment).filter_by(meeting_id=meeting.id, sequence=1).one()
    secret.embedding, secret.embedding_dim = copilot.pack_embedding([1.0, 0.0]), 2
    db.commit()
    chosen, _ = copilot._retrieve(db, meeting.id, [1.0, 0.0])
    assert chosen and all("Secret" not in s.text for s in chosen)


def test_segmentation_skips_gapped_segments(client, meeting):
    _gap(client, meeting)
    embedder = _Embedder()
    topics = _run(segmentation.segment_meeting(meeting.id, embedder=embedder))
    assert topics and not any("Secret" in t for t in embedder.seen)


def test_topic_titling_skips_gapped_segments(client, db, meeting):
    db.add(Topic(meeting_id=meeting.id, label="x", start_ms=0, end_ms=3000))
    db.commit()
    _gap(client, meeting)
    prompts: list[str] = []

    class Titler:
        config = ProviderConfig(name="fake", model="fake", api_key_env="NONE")

        async def extract(self, prompt, schema, *, system=None, max_tokens=None):
            prompts.append(prompt)
            return schema(title="Title")

    _run(curation.relabel_topics(db, meeting.id, provider=Titler()))
    assert prompts and "Secret" not in prompts[0] and "Public remark" in prompts[0]


def test_adding_a_gap_deletes_already_extracted_items(client, db, org, meeting):
    segs = db.query(TranscriptSegment).filter_by(meeting_id=meeting.id).order_by(TranscriptSegment.sequence).all()
    keep, leak = (
        Decision(org_id=org.id, meeting_id=meeting.id, title="Public"),
        Decision(org_id=org.id, meeting_id=meeting.id, title="Leak"),
    )
    db.add_all([keep, leak])
    db.flush()
    keep.source_segment_id, leak.source_segment_id = segs[0].id, segs[1].id
    db.commit()
    assert db.query(Evidence).count() == 2

    assert _gap(client, meeting).status_code == 201
    db.expire_all()
    assert [d.title for d in db.query(Decision).all()] == ["Public"]
    assert db.query(Evidence).count() == 1


def test_consent_notice_version_must_be_real(client, meeting):
    response = client.post(
        f"/api/meetings/{meeting.id}/consents",
        json={"notice_version": "bogus", "granted": True, "participant_name": "A"},
    )
    assert response.status_code == 422


def test_consent_on_behalf_of_someone_is_not_attributed_to_the_actor(db, org, meeting):
    row = consent.record_consent(
        db,
        org_id=org.id,
        meeting_id=meeting.id,
        notice_version="v1-KZ",
        granted=True,
        recorded_by="user-1",
        participant_name="Guest",
    )
    assert (row.recorded_by, row.user_id) == ("user-1", None)


def test_purging_a_meeting_with_consents_and_gaps_does_not_break_on_fk(db, org):
    from datetime import UTC, datetime, timedelta

    org.retention_days = 30
    old = Meeting(org_id=org.id, title="Old", status="completed", created_at=datetime.now(UTC) - timedelta(days=90))
    db.add(old)
    db.flush()
    consent.record_consent(
        db, org_id=org.id, meeting_id=old.id, notice_version="v1-EU", granted=True, participant_name="A"
    )
    consent.add_gap(db, org_id=org.id, meeting_id=old.id, start_s=0, end_s=1, reason=None, created_by=None)
    assert retention.purge_expired(db, commit=True).meetings == 1
    assert db.query(Meeting).count() == db.query(ConsentRecord).count() == db.query(OffRecordGap).count() == 0
