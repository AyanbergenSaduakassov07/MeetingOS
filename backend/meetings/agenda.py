# ruff: noqa: RUF001
"""Build a draft agenda from open ledger records in one organization."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy.orm import Session

from . import approvals, ledger

AgendaLanguage = Literal["en", "ru", "kk"]

_ACTION_KINDS = ("action_item", "poruchenie")
_SECTION_LIMIT = 20
_DUE_WINDOW = timedelta(days=7)
_LABELS = {
    "en": {
        "overdue": "Overdue items",
        "due_soon": "Due within 7 days",
        "open_decisions": "Open decisions",
        "open_risks": "Open risks",
        "unassigned": "Unassigned",
    },
    "ru": {
        "overdue": "Просроченные задачи",
        "due_soon": "Срок в ближайшие 7 дней",
        "open_decisions": "Открытые решения",
        "open_risks": "Открытые риски",
        "unassigned": "Не назначен",
    },
    "kk": {
        "overdue": "Мерзімі өткен тапсырмалар",
        "due_soon": "Алдағы 7 күнде орындалатындар",
        "open_decisions": "Ашық шешімдер",
        "open_risks": "Ашық тәуекелдер",
        "unassigned": "Тағайындалмаған",
    },
}
_MARKDOWN_ESCAPES = str.maketrans({char: f"\\{char}" for char in r"\`*_[]<>!&~"})


@dataclass(frozen=True)
class Agenda:
    sections: tuple[tuple[str, tuple[ledger.RecordView, ...]], ...]


def _open_records(
    db: Session, org_id: str, kinds: tuple[str, ...], now: datetime, *, limit: int, overdue: bool | None = None
) -> list[ledger.RecordView]:
    return [
        record
        for kind in kinds
        for status in sorted(ledger.OPEN_STATUSES[kind])
        for record in ledger.list_records(
            db, org_id, kinds=(kind,), status=status, now=now, limit=limit, overdue=overdue
        )
    ]


def _with_timezone(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


def build_agenda(db: Session, org_id: str, *, now: datetime | None = None) -> Agenda:
    """List dated work by deadline and open decisions and risks by recency."""
    now = _with_timezone(now or datetime.now(UTC))
    deadline = now + _DUE_WINDOW
    # shortcut: the ledger caps candidate reads per kind, status and overdue flag; add ledger due-date filters when larger registers need it.
    overdue = _open_records(db, org_id, _ACTION_KINDS, now, overdue=True, limit=1000)
    upcoming = _open_records(db, org_id, _ACTION_KINDS, now, overdue=False, limit=1000)
    dated_overdue = [(_with_timezone(datetime.fromisoformat(r.due_date)), r) for r in overdue if r.due_date]
    dated_upcoming = [(_with_timezone(datetime.fromisoformat(r.due_date)), r) for r in upcoming if r.due_date]
    dated_upcoming = [(due, record) for due, record in dated_upcoming if due <= deadline]

    sections = []
    for key, dated_records in (("overdue", dated_overdue), ("due_soon", dated_upcoming)):
        dated_records.sort(key=lambda entry: (entry[0], entry[1].id))
        sections.append((key, tuple(record for _, record in dated_records[:_SECTION_LIMIT])))
    for kind, key in (("decision", "open_decisions"), ("risk", "open_risks")):
        records = _open_records(db, org_id, (kind,), now, limit=_SECTION_LIMIT)
        records.sort(key=lambda record: record.created_at or "", reverse=True)
        sections.append((key, tuple(records[:_SECTION_LIMIT])))
    return Agenda(tuple(sections))


def _markdown_text(value: str) -> str:
    return " ".join(value.split()).translate(_MARKDOWN_ESCAPES)


def render_markdown(agenda: Agenda, language: AgendaLanguage) -> str:
    labels = _LABELS[language]
    lines = [approvals.DRAFT_LABEL]
    for title_key, records in agenda.sections:
        lines.extend(("", f"## {labels[title_key]}"))
        for record in records:
            owner = _markdown_text(record.owner_name or "") or labels["unassigned"]
            due = f" — {record.due_date.partition('T')[0]}" if record.due_date else ""
            lines.append(f"- {_markdown_text(record.text)} — {owner}{due}")
    return "\n".join(lines) + "\n"
