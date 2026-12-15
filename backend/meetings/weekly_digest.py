# ruff: noqa: RUF001
"""Weekly executive digest: what closed, what is late, what is due next, and the headline numbers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from ..database import RecordEvent
from . import agenda, approvals, ledger, pilot_metrics

WEEK = timedelta(days=7)
TEXT = {
    "en": {
        "title": "Weekly digest",
        "closed": "Closed this week",
        "stats": "Instructions: {n}. Overdue of open: {overdue}. Complete (owner and deadline): {complete}.",
    },
    "ru": {
        "title": "Еженедельная сводка",
        "closed": "Исполнено за неделю",
        "stats": "Поручений: {n}. Просрочено из открытых: {overdue}. С исполнителем и сроком: {complete}.",
    },
    "kk": {
        "title": "Апталық шолу",
        "closed": "Апта ішінде орындалды",
        "stats": "Тапсырмалар: {n}. Ашықтардан мерзімі өткен: {overdue}. Орындаушысы мен мерзімі бар: {complete}.",
    },
}


@dataclass(frozen=True)
class Digest:
    closed: tuple[ledger.RecordView, ...]
    agenda: agenda.Agenda
    metrics: pilot_metrics.PilotMetrics


def _pct(value: int | None) -> str:
    return "—" if value is None else f"{value}%"


def build_digest(db: Session, org_id: str, *, now: datetime | None = None) -> Digest:
    now = now or datetime.now(UTC)
    since = now - WEEK
    ids = {
        e.record_id
        for e in db.query(RecordEvent)
        .filter(RecordEvent.org_id == org_id, RecordEvent.to_status == "done", RecordEvent.occurred_at >= since)
        .all()
    }
    done = ledger.list_records(db, org_id, kinds=pilot_metrics.KINDS, status="done", now=now, limit=ledger.MAX_LIMIT)
    closed = tuple(r for r in done if r.id in ids)[:20]
    return Digest(closed, agenda.build_agenda(db, org_id, now=now), pilot_metrics.pilot_metrics(db, org_id))


def render_markdown(digest: Digest, language: agenda.AgendaLanguage = "en") -> str:
    t = TEXT[language]
    m = digest.metrics
    stats = t["stats"].format(
        n=m.instructions, overdue=_pct(m.overdue_of_open_pct), complete=_pct(m.with_owner_and_deadline_pct)
    )
    lines = [f"# {t['title']}", "", approvals.DRAFT_LABEL, "", stats, "", f"## {t['closed']}"]
    lines += [f"- {agenda._markdown_text(r.text)}" for r in digest.closed]
    body = agenda.render_markdown(digest.agenda, language).split("\n", 1)[1]
    return "\n".join(lines) + "\n" + body
