"""Provider contract and per-session connector lifecycle."""

from __future__ import annotations

import asyncio
import hashlib
import secrets
from dataclasses import dataclass, field
from typing import Protocol

LEAVE_RETRY_S = 1.0


class MeetingConnector(Protocol):
    async def join(self, meeting_url: str, session_id: str) -> str: ...

    async def leave(self, handle: str) -> None: ...

    async def status(self, handle: str) -> str | None: ...


class ConnectorError(RuntimeError):
    """A provider request failed."""


class ConnectorUnavailableError(ConnectorError):
    """The connector is not configured."""


def audio_secret() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, token_digest(token)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class LiveConnection:
    connector: MeetingConnector
    token_hash: str
    handle: str | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    watcher: asyncio.Task | None = None
    stopping: bool = False
    streaming: bool = False

    async def leave(self, *, retry: bool) -> None:
        self.stopping = True
        async with self.lock:
            if self.handle is not None:
                try:
                    await self.connector.leave(self.handle)
                except ConnectorError:
                    if not retry:
                        raise
                    await asyncio.sleep(LEAVE_RETRY_S)
                    await self.connector.leave(self.handle)
                self.handle = None
