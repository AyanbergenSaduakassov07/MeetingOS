"""Model router policy: local_only blocks every cloud provider; names redact reversibly."""

from __future__ import annotations

import pytest

from backend.ai import router
from backend.ai.base import ProviderConfig
from backend.ai.providers.anthropic_provider import AnthropicProvider
from backend.ai.providers.openai_compatible_provider import OpenAICompatibleProvider
from backend.ai.providers.openai_provider import OpenAIProvider
from backend.database import Organization, User
from backend.meetings import redaction
from backend.meetings.egress_log import logged_call


@pytest.fixture
def org(db):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.commit()
    return org


def _cfg(name, base_url=None):
    return ProviderConfig(name=name, model="m", api_key_env="X", base_url=base_url)


CLOUD = [
    AnthropicProvider(_cfg("anthropic")),
    OpenAIProvider(_cfg("openai")),
    OpenAICompatibleProvider(_cfg("openai_compatible", "https://llm.example.com/v1")),
]


@pytest.mark.parametrize("task", router.TASKS)
def test_local_only_blocks_every_cloud_provider(db, org, task):
    assert router.resolve(db, org.id, task, CLOUD[0]).policy == router.CLOUD_ALLOWED  # default
    router.set_policy(db, org.id, task, router.LOCAL_ONLY)
    for provider in CLOUD:
        with pytest.raises(router.PolicyError):
            router.resolve(db, org.id, task, provider)
    local = OpenAICompatibleProvider(_cfg("openai_compatible", "http://localhost:11434/v1"))
    assert router.resolve(db, org.id, task, local).policy == router.LOCAL_ONLY
    # the choke points refuse before any network call
    with pytest.raises(router.PolicyError), logged_call("x", "op", endpoint_host="api.example.com", task=task):
        pytest.fail("cloud call reached")
    with logged_call("x", "op", endpoint_host="localhost", task=task):
        pass


@pytest.mark.parametrize(
    ("task", "call"),
    [
        ("answer", lambda p: p.generate("hi")),
        ("extract", lambda p: p.extract("hi", dict)),
        ("embed", lambda p: p.embed(["hi"])),
    ],
)
@pytest.mark.asyncio
async def test_providers_refuse_when_local_only(db, org, task, call):
    router.set_policy(db, org.id, task, router.LOCAL_ONLY)
    for provider in CLOUD:
        with pytest.raises(router.PolicyError):
            await call(provider)


def test_names_round_trip_kk_ru_en(db, org):
    for name in ("Айгерим Сәрсенбаева", "Иван Петров", "Alice Johnson"):
        db.add(User(org_id=org.id, email=f"{name[:3]}@x.kz", full_name=name))
    db.commit()
    text = "Әлия сказала: Иван Петрову передаст Alice и Сәрсенбаеваға хабарлайды. Literal [person:abcdef:1]."
    out, mapping = redaction.redact_names(text)
    for name in ("Иван", "Петров", "Alice", "Сәрсенбаева"):
        assert name not in out
    assert "Әлия" in out  # unknown name passes: only the org's known names are matched
    assert redaction.restore_names(out, mapping) == text  # literal placeholder text survives too


def test_common_words_are_not_names(db, org):
    for name in ("Mark Will", "Ali Bill"):
        db.add(User(org_id=org.id, email=f"{name[:3]}@x.kz", full_name=name))
    db.commit()
    text = "we will visit the market for billing, said the clerk"
    assert redaction.redact_names(text) == (text, {})
    assert redaction.redact_names("Will met Bill")[0].count("[person:") == 2
    assert redaction.redact_for_egress("Will met Bill") == "Will met Bill"  # not wired into egress


@pytest.mark.parametrize("host", [None, "", "api.example.com"])
def test_unknown_host_counts_as_cloud(host):
    assert router._is_cloud(host)
    assert not router._is_cloud("localhost")


@pytest.mark.asyncio
async def test_final_asr_and_stream_blocked_through_real_providers(db, org, tmp_path):
    from backend.transcription.base import TranscriptionConfig
    from backend.transcription.providers.whisper_cloud_provider import WhisperCloudProvider

    router.set_policy(db, org.id, "final_asr", router.LOCAL_ONLY)
    router.set_policy(db, org.id, "answer", router.LOCAL_ONLY)
    whisper = WhisperCloudProvider(TranscriptionConfig(name="whisper_cloud", model="w", api_key_env="X"))
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"x")
    with pytest.raises(router.PolicyError):
        await whisper.transcribe(audio)
    with pytest.raises(router.PolicyError):
        async for _ in CLOUD[1].generate_stream("hi"):
            pass


def test_only_admins_manage_policy(data_dir):
    from fastapi.testclient import TestClient

    from backend import auth
    from backend.app import create_app
    from backend.database import new_session
    from backend.meetings.accounts import OrgUser

    app = create_app()
    with TestClient(app) as client, new_session() as s:
        org_id = s.query(Organization).first().id
        for role, expected in (("employee", 403), ("admin", 200)):
            user = User(org_id=org_id, email=f"{role}@x.kz", full_name=role.title())
            s.add(user)
            s.commit()
            app.dependency_overrides[auth.current_org_user] = lambda u=user.id, r=role: OrgUser(
                org_id, user_id=u, role=r
            )
            assert client.get("/api/model-policy").status_code == expected
            put = client.put("/api/model-policy", json={"task": "embed", "policy": "local_only"})
            assert put.status_code == expected
        assert client.put("/api/model-policy", json={"task": "bogus", "policy": "local_only"}).status_code == 422
        rows = {r["task"]: r["policy"] for r in client.get("/api/model-policy").json()}
        assert rows["embed"] == "local_only" and rows["answer"] == "cloud_allowed"
