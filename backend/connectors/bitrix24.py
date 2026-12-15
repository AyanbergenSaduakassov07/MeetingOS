"""Bitrix24 over an incoming webhook (works on the on-prem "коробка"; no marketplace app needed)."""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable

import httpx

from .base import ConnectorError, TaskPayload

log = logging.getLogger(__name__)

WEBHOOK_ENV = (
    "BITRIX24_WEBHOOK_URL"  # shortcut: one webhook per deployment, per-org config comes with the settings page
)
BACKOFF_S = (1.0, 4.0)
RETRY_STATUS = {429, 500, 502, 503, 504}


class Bitrix24:
    system = "bitrix24"

    def __init__(
        self,
        webhook_url: str,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._base = webhook_url.rstrip("/") + "/"
        self._client = httpx.Client(transport=transport, timeout=15.0)
        self._sleep = sleep

    @classmethod
    def from_env(cls) -> Bitrix24:
        url = os.environ.get(WEBHOOK_ENV, "").strip()
        if not url:
            raise ConnectorError(f"{WEBHOOK_ENV} is not set.")
        return cls(url)

    def _call(self, method: str, payload: dict) -> dict:
        """POST with retry on 429/5xx/timeouts. The webhook URL carries a secret, so it is never logged."""
        last = "no attempt"
        for delay in (0.0, *BACKOFF_S):
            if delay:
                self._sleep(delay)
            try:
                response = self._client.post(f"{self._base}{method}.json", json=payload)
            except httpx.TransportError as exc:
                last = type(exc).__name__
                continue
            if response.status_code in RETRY_STATUS:
                last = f"HTTP {response.status_code}"
                continue
            if response.status_code >= 400:
                raise ConnectorError(f"Bitrix24 rejected {method}: HTTP {response.status_code}")
            return response.json()
        log.warning("Bitrix24 %s failed after retries: %s", method, last)
        raise ConnectorError(f"Bitrix24 is unavailable ({last}).")

    def _user_id(self, email: str | None) -> str | None:
        if not email:
            return None
        found = self._call("user.get", {"FILTER": {"EMAIL": email}}).get("result") or []
        return str(found[0]["ID"]) if found else None

    def push_task(self, task: TaskPayload, external_id: str | None = None) -> str:
        fields = {"TITLE": task.title, "DESCRIPTION": task.description}
        if task.deadline:
            fields["DEADLINE"] = task.deadline
        if (responsible := self._user_id(task.responsible_email)) is not None:
            fields["RESPONSIBLE_ID"] = responsible
        if external_id:
            self._call("tasks.task.update", {"taskId": external_id, "fields": fields})
            return external_id
        result = self._call("tasks.task.add", {"fields": fields}).get("result") or {}
        try:
            return str(result["task"]["id"])
        except (KeyError, TypeError) as exc:
            raise ConnectorError("Bitrix24 did not return a task id.") from exc

    def health(self) -> bool:
        try:
            self._call("profile", {})
        except ConnectorError:
            return False
        return True
