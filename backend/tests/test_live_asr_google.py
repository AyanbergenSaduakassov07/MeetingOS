import asyncio
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from datetime import timedelta
from types import SimpleNamespace

import pytest

from backend.live import asr_google
from backend.live.asr import get_asr
from backend.live.segmenter import Segmenter
from backend.meetings.egress_log import CallRecord


class FakeResult(SimpleNamespace):
    def __contains__(self, field: str) -> bool:
        return getattr(self, field, None) is not None


def result(text: str, *, final: bool, end_ms: int | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        results=[
            FakeResult(
                alternatives=[SimpleNamespace(transcript=text)],
                is_final=final,
                result_end_offset=None if end_ms is None else timedelta(milliseconds=end_ms),
                language_code="kk-KZ",
            )
        ]
    )


class FakeSpeechClient:
    def __init__(self) -> None:
        self.streams = []
        self.rollover = False
        self.straddles_rollover = False
        self.failures = 0
        self.closed = False
        self.transport = SimpleNamespace(close=self.close)

    async def streaming_recognize(self, *, requests: AsyncIterator, retry: None, timeout: float) -> AsyncIterator:
        assert retry is None
        assert timeout > 0
        index = len(self.streams)
        messages = [await anext(requests)]
        self.streams.append(messages)

        async def responses() -> AsyncIterator:
            async for request in requests:
                messages.append(request)
                if index < self.failures:
                    raise ConnectionError("stream dropped")
                if index == 0 and not self.rollover:
                    yield result("hello", final=False, end_ms=80)
            if self.straddles_rollover:
                yield result("hello" if index == 0 else "hello world.", final=True, end_ms=100 if index == 0 else 150)
                return
            if self.rollover and index == 1:
                yield result("old", final=True, end_ms=50)
            yield result(f"final {index}", final=True, end_ms=(100 if index == 0 else 150) if self.rollover else None)

        return responses()

    async def close(self) -> None:
        self.closed = True


@pytest.fixture
def speech(monkeypatch: pytest.MonkeyPatch) -> tuple[FakeSpeechClient, list]:
    client = FakeSpeechClient()
    calls = []
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", "unused-by-fake.json")
    monkeypatch.delenv("SAIDKEEP_LIVE_GOOGLE_LOCATION", raising=False)
    monkeypatch.delenv("SAIDKEEP_LIVE_GOOGLE_RECOGNIZER", raising=False)
    monkeypatch.setattr(asr_google, "_google_client", lambda endpoint: (client, dict, (ConnectionError,)))

    @contextmanager
    def logged_call(provider: str, operation: str, **kwargs: str) -> Iterator[CallRecord]:
        kwargs.pop("task", None)
        call = CallRecord(provider=provider, operation=operation, **kwargs)
        calls.append(call)
        try:
            yield call
        except ConnectionError:
            call.succeeded = False
            raise

    monkeypatch.setattr(asr_google, "logged_call", logged_call)
    return client, calls


@pytest.mark.asyncio
async def test_partial_arrives_live_and_final_falls_back_to_sent_bytes(speech: tuple) -> None:
    client, calls = speech
    asr = get_asr("google")
    await asr.start(language=None)
    await asr.send(b"\x01\x00" * 1600)
    events = asr.events()
    partial = await anext(events)
    assert (partial.kind, partial.text, partial.t_audio_start_ms, partial.t_audio_end_ms) == ("partial", "hello", 0, 80)
    await asr.close()
    (final,) = [event async for event in events]
    assert (final.kind, final.t_audio_start_ms, final.t_audio_end_ms, final.language) == ("final", 0, 100, "kk")
    config = client.streams[0][0]
    assert config == {
        "recognizer": "projects/test-project/locations/us/recognizers/_",
        "streaming_config": {
            "config": {
                "model": "chirp_3",
                "language_codes": ["auto"],
                "explicit_decoding_config": {
                    "encoding": "LINEAR16",
                    "sample_rate_hertz": 16000,
                    "audio_channel_count": 1,
                },
            },
            "streaming_features": {"interim_results": True},
        },
    }
    assert [(call.endpoint_host, call.operation, call.items_sent) for call in calls] == [
        ("us-speech.googleapis.com", "streaming_recognize", 1)
    ]
    assert client.closed


@pytest.mark.asyncio
async def test_rollover_drains_old_finals_and_replays_audio_without_duplicate_events(
    speech: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, calls = speech
    client.rollover = True
    monkeypatch.setattr(asr_google, "STREAM_AUDIO_BYTES", 3200)
    monkeypatch.setattr(asr_google, "OVERLAP_BYTES", 1600)
    monkeypatch.setenv("SAIDKEEP_LIVE_GOOGLE_LOCATION", "eu")
    monkeypatch.setenv("SAIDKEEP_LIVE_GOOGLE_RECOGNIZER", "meeting")
    first = b"\x01\x00" * 1600
    second = b"\x02\x00" * 1600
    asr = asr_google.GoogleChirpASR()
    await asr.start(language="ru-RU")
    await asr.send(first)
    await asr.send(second)
    await asr.close()
    assert [(e.kind, e.text, e.t_audio_start_ms, e.t_audio_end_ms) async for e in asr.events()] == [
        ("final", "final 0", 0, 100),
        ("final", "final 1", 100, 200),
    ]
    assert [call.endpoint_host for call in calls] == ["eu-speech.googleapis.com"] * 2
    assert client.streams[1][1:] == [{"audio": first[-1600:]}, {"audio": second}]
    config = client.streams[1][0]
    assert config["recognizer"] == "projects/test-project/locations/eu/recognizers/meeting"
    assert config["streaming_config"]["config"]["language_codes"] == ["ru-RU"]


@pytest.mark.asyncio
async def test_rollover_keeps_new_words_in_a_result_that_straddles_the_seam(
    speech: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _ = speech
    client.rollover = client.straddles_rollover = True
    monkeypatch.setattr(asr_google, "STREAM_AUDIO_BYTES", 3200)
    monkeypatch.setattr(asr_google, "OVERLAP_BYTES", 1600)
    asr = asr_google.GoogleChirpASR()
    await asr.start(language=None)
    await asr.send(b"\x01\x00" * 1600)
    await asr.send(b"\x02\x00" * 1600)
    await asr.close()
    segmenter = Segmenter()
    sentences = [sentence async for event in asr.events() for sentence in segmenter.on_event(event)]
    assert [sentence.text for sentence in sentences] == ["hello world."]


@pytest.mark.asyncio
async def test_rollover_also_limits_idle_stream_wall_time(speech: tuple, monkeypatch: pytest.MonkeyPatch) -> None:
    client, calls = speech
    monkeypatch.setattr(asr_google, "STREAM_SECONDS", 0.01)
    asr = asr_google.GoogleChirpASR()
    await asr.start(language=None)
    await asr.send(b"\x01\x00" * 1600)
    events = asr.events()
    async with asyncio.timeout(2):
        assert (await anext(events)).kind == "partial"
        assert (await anext(events)).kind == "final"
        assert len(calls) == 1
        await asr.send(b"\x02\x00" * 1600)
        await asr.close()
        (final,) = [event async for event in events]
    assert (final.t_audio_start_ms, final.t_audio_end_ms) == (100, 200)
    assert len(client.streams) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("failures", [1, 2])
async def test_reconnects_once_then_uses_the_pipeline_error_path(speech: tuple, failures: int) -> None:
    client, calls = speech
    client.failures = failures
    asr = asr_google.GoogleChirpASR()
    await asr.start(language=None)
    pcm = b"\x01\x00" * 1600
    await asr.send(pcm)
    await asr.close()
    if failures == 1:
        assert [event.kind async for event in asr.events()] == ["final"]
    else:
        with pytest.raises(RuntimeError, match="Google Chirp 3"):
            await anext(asr.events())
    assert len(calls) == 2
    assert [call.succeeded for call in calls] == [False, failures == 1]
    assert client.streams[1][1:] == [{"audio": pcm}]
    assert client.closed


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["GOOGLE_CLOUD_PROJECT", "GOOGLE_APPLICATION_CREDENTIALS"])
async def test_missing_configuration_fails_at_start(
    speech: tuple, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    monkeypatch.delenv(missing)
    with pytest.raises(RuntimeError, match=missing):
        await asr_google.GoogleChirpASR().start(language=None)


@pytest.mark.asyncio
async def test_idle_stream_is_closed_so_a_pause_does_not_kill_captions(
    speech: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, calls = speech
    monkeypatch.setattr(asr_google, "IDLE_SECONDS", 0.01)
    asr = asr_google.GoogleChirpASR()
    await asr.start(language=None)
    await asr.send(b"\x01\x00" * 1600)
    events = asr.events()
    async with asyncio.timeout(2):
        assert (await anext(events)).kind == "partial"
        assert (await anext(events)).kind == "final"
        await asyncio.sleep(0.05)
        await asr.send(b"\x02\x00" * 1600)
        await asr.close()
        assert [e.kind async for e in events]
    assert len(client.streams) == 2


def test_overlap_trim_ignores_punctuation() -> None:
    asr = asr_google.GoogleChirpASR()
    asr._final_words = ["brown", "fox"]
    assert asr._trim_overlap("fox, jumps") == "jumps"
