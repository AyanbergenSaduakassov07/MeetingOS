"""Off-the-record voice commands in the live caption path."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from backend.database import Meeting, Organization, TranscriptSegment
from backend.live.session import LiveRuntime
from backend.live.types import AsrEvent
from backend.meetings import consent


class ScriptedASR:
    name = "scripted"

    def __init__(self, lines):
        self.lines = lines
        self._closed = asyncio.Event()

    async def start(self, *, language):
        pass

    async def send(self, pcm16):
        pass

    async def close(self):
        self._closed.set()

    async def events(self):
        for i, text in enumerate(self.lines):
            yield AsrEvent("partial", text, i * 1000, i * 1000 + 900, "en")
            yield AsrEvent("final", text, i * 1000, i * 1000 + 900, "en")


class CountingTranslator:
    name = "count"

    def __init__(self):
        self.texts = []

    async def translate(self, text, *, source, targets, context):
        self.texts.append(text)
        return {t: f"[{t}] {text}" for t in targets}


@pytest.fixture
def meeting(db):
    org = Organization(name="O", slug="o")
    db.add(org)
    db.flush()
    row = Meeting(org_id=org.id, title="Live", status="live")
    db.add(row)
    db.commit()
    return row


async def _run(meeting, lines, tmp_path: Path):
    translator = CountingTranslator()
    rt = LiveRuntime(
        session_id="s1",
        meeting_id=meeting.id,
        source_language="en",
        asr=ScriptedASR(lines),
        translator=translator,
        recording_path=tmp_path / "a.wav",
    )
    await rt.start()
    rt.join("ru")
    await rt._tasks[0]  # all scripted events consumed
    await rt.end()
    return rt, translator


def _events(rt, kind):
    return [e for e in rt.log._ring if e.type == kind]


def test_command_opens_gap_and_resume_closes_it(db, meeting, tmp_path):
    lines = ["Hello team.", "Off the record.", "Secret one.", "Secret two.", "Back on the record.", "Public again."]
    rt, translator = asyncio.run(_run(meeting, lines, tmp_path))
    stored = [s.text for s in db.query(TranscriptSegment).filter_by(meeting_id=meeting.id).order_by("sequence")]
    assert stored == ["Hello team.", "Public again."]
    assert translator.texts == ["Hello team.", "Public again."]
    assert [e.data["text"] for e in _events(rt, "transcript.final")] == stored
    markers = [e.data["marker"] for e in _events(rt, "caption.marker")]
    assert markers == ["off_record", "resume"]
    assert _events(rt, "caption.marker")[0].data["texts"]["ru"] != _events(rt, "caption.marker")[0].data["text"]
    (gap,) = consent.list_gaps(db, meeting.id, meeting.org_id)
    assert (gap.start_s, gap.end_s) == (1.0, 4.9)


def test_session_end_closes_open_gap(db, meeting, tmp_path):
    rt, _ = asyncio.run(_run(meeting, ["Hello.", "Off the record.", "Secret."], tmp_path))
    (gap,) = consent.list_gaps(db, meeting.id, meeting.org_id)
    assert (gap.start_s, gap.end_s) == (1.0, 2.9)
    assert [e.data["marker"] for e in _events(rt, "caption.marker")] == ["off_record", "resume"]
    assert db.query(TranscriptSegment).filter_by(meeting_id=meeting.id).count() == 1


def test_normal_and_false_positive_sentences_are_unaffected(db, meeting, tmp_path):
    lines = ["We stop recording revenue in Q3.", "Fine."]
    rt, translator = asyncio.run(_run(meeting, lines, tmp_path))
    assert db.query(TranscriptSegment).filter_by(meeting_id=meeting.id).count() == 2
    assert translator.texts == lines
    assert not _events(rt, "caption.marker") and not consent.list_gaps(db, meeting.id, meeting.org_id)


def test_partials_inside_gap_are_not_published(db, meeting, tmp_path):
    rt, _ = asyncio.run(_run(meeting, ["Hello.", "Off the record.", "Secret words.", "Back on the record."], tmp_path))
    shown = [e.data["text"] for e in _events(rt, "transcript.partial")]
    assert "Secret words." not in shown and "Hello." in shown


def test_russian_not_recording_does_not_resume_and_idiom_opens_gap(db, meeting, tmp_path):
    lines = ["Это не для записи.", "Мы же не записываем?", "Секрет.", "Снова записываем."]
    rt, translator = asyncio.run(_run(meeting, lines, tmp_path))
    assert translator.texts == []
    assert [e.data["marker"] for e in _events(rt, "caption.marker")] == ["off_record", "resume"]
