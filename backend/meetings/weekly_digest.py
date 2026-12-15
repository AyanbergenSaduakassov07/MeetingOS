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
    # newest closures first; fetch each record by id so the 1000-record list cap cannot drop an old one
    events = (
        db.query(RecordEvent)
        .filter(RecordEvent.org_id == org_id, RecordEvent.to_status == "done", RecordEvent.occurred_at >= since)
        .order_by(RecordEvent.occurred_at.desc())
        .all()
    )
    closed = []
    for event in events:
        if event.record_kind in pilot_metrics.KINDS and event.record_id not in {r.id for r in closed}:
            try:
                record = ledger.get_record(db, org_id, event.record_kind, event.record_id)
                if record.status == "done":
                    closed.append(record)
            except ledger.RecordNotFoundError:  # not visible to this viewer
                continue
        if len(closed) == 20:
            break
    closed = tuple(closed)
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
