"""Access auditing with a constrained database pool."""

import asyncio
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend import config, database
from backend.app import create_app
from backend.database import Meeting
from backend.database.models import AuditLog, Organization


@pytest.mark.asyncio
async def test_meeting_detail_and_audio_share_one_connection(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SAIDKEEP_TEAMS", raising=False)
    monkeypatch.delenv("SAIDKEEP_API_KEY", raising=False)
    monkeypatch.delenv("SAIDKEEP_ORG_ID", raising=False)
    engine = create_engine(f"sqlite:///{config.get_db_path()}", pool_size=1, max_overflow=0, pool_timeout=1)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(database.session, "SessionLocal", sessions)
    recording = b"test audio"
    (data_dir / "recording.wav").write_bytes(recording)

    try:
        with sessions.begin() as db:
            org = Organization(name="Pool test", slug="pool-test")
            db.add(org)
            db.flush()
            meeting = Meeting(org_id=org.id, title="Pool test", recording_path="recording.wav")
            db.add(meeting)
            db.flush()
            org_id, meeting_id = org.id, meeting.id

        path = f"/api/meetings/{meeting_id}"
        transport = httpx.ASGITransport(app=create_app(), client=("127.0.0.1", 12345))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            detail, audio = await asyncio.gather(client.get(path), client.get(f"{path}/audio"))
        assert detail.status_code == 200
        assert detail.json()["id"] == meeting_id
        assert audio.status_code == 200
        assert audio.content == recording

        with sessions() as db:
            events = db.scalars(select(AuditLog).order_by(AuditLog.action)).all()
            assert [event.action for event in events] == ["listen", "view"]
            for event in events:
                assert (event.org_id, event.object_type, event.object_id) == (org_id, "meeting", meeting_id)
                assert (event.user_id, event.actor, event.ip) == (None, "shared-key", "127.0.0.1")
    finally:
        engine.dispose()
