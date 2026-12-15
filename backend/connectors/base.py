"""One interface every external-system connector implements."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class ConnectorError(RuntimeError):
    """The external system refused or could not be reached; safe to show to the host."""


@dataclass(frozen=True)
class TaskPayload:
    title: str
    description: str
    deadline: str | None = None
    responsible_email: str | None = None


class Connector(Protocol):
    system: str

    def push_task(self, task: TaskPayload, external_id: str | None = None) -> str:
        """Create the task, or update it when ``external_id`` is given. Returns the external id."""
        ...

    def health(self) -> bool: ...
