"""Counterparty identity, negotiation history and pre-negotiation briefs."""

from __future__ import annotations

import re
import unicodedata
import uuid
from dataclasses import dataclass, field

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database.models import Entity, EntityAlias, Meeting, RecordEntity, RecordKind
from . import ledger

_CYRILLIC = str.maketrans(
    dict(
        zip(
            "абвгдеёжзийклмнопрстуфхцчшщъыьэюяәғқңөұүһі",
            (
                "a",
                "b",
                "v",
                "g",
                "d",
                "e",
                "yo",
                "zh",
                "z",
                "i",
                "y",
                "k",
                "l",
                "m",
                "n",
                "o",
                "p",
                "r",
                "s",
                "t",
                "u",
                "f",
                "kh",
                "ts",
                "ch",
                "sh",
                "shch",
                "",
                "y",
                "",
                "e",
                "yu",
                "ya",
                "a",
                "gh",
                "q",
                "ng",
                "o",
                "u",
                "u",
                "h",
                "i",
            ),
            strict=True,
        )
    )
)
_MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]<>])")


class EntityError(ValueError):
    """An invalid counterparty operation."""


class EntityConflictError(EntityError):
    """A normalized name already belongs to a counterparty."""


class EntityNotFoundError(EntityError):
    """No counterparty with this ID in the organization."""


@dataclass(frozen=True)
class EntityView:
    id: str
    name: str
    aliases: list[str]


@dataclass(frozen=True)
class MeetingEntry:
    id: str
    title: str
    date: str


@dataclass(frozen=True)
class Dossier:
    entity: EntityView
    timeline: list[MeetingEntry]
    promises_to_counterparty: list[ledger.RecordView]
    promises_from_counterparty: list[ledger.RecordView]
    unattributed_promises: list[ledger.RecordView]
    concessions: list[ledger.RecordView]
    open_issues: list[ledger.RecordView]
    open_records: list[ledger.RecordView]
    contradictions: list[str] = field(default_factory=list)


def normalize_name(name: str) -> str:
    """Fold KK/RU Cyrillic and Latin spellings into a lookup key."""
    latin = unicodedata.normalize("NFKC", name).casefold().translate(_CYRILLIC)
    key = "".join(char for char in unicodedata.normalize("NFKD", latin) if char.isalnum())
    # The English form of the company-name suffix «Энерго» is also spelled "Energy".
    return re.sub(r"energo$", "energy", key)


def _name(value: str) -> tuple[str, str]:
    name = value.strip()
    key = normalize_name(name)
    if not key:
        raise EntityError("A name must contain at least one letter or number")
    return name, key


def _get(db: Session, org_id: str, entity_id: str) -> Entity:
    entity = db.scalar(select(Entity).where(Entity.org_id == org_id, Entity.id == entity_id))
    if entity is None:
        raise EntityNotFoundError("Entity not found")
    return entity


def _aliases(db: Session, org_id: str):
    return select(EntityAlias).where(EntityAlias.org_id == org_id).order_by(EntityAlias.normalized_name)


def _view(entity: Entity, aliases: list[EntityAlias]) -> EntityView:
    return EntityView(entity.id, entity.name, [alias.name for alias in aliases if alias.name != entity.name])


def list_entities(db: Session, org_id: str) -> list[EntityView]:
    aliases_by_entity: dict[str, list[EntityAlias]] = {}
    for alias in db.scalars(_aliases(db, org_id)):
        aliases_by_entity.setdefault(alias.entity_id, []).append(alias)
    rows = db.scalars(select(Entity).where(Entity.org_id == org_id).order_by(Entity.name, Entity.id))
    return [_view(entity, aliases_by_entity.get(entity.id, [])) for entity in rows]


def _save_alias(db: Session, entity: Entity, name: str, key: str) -> None:
    db.add(EntityAlias(org_id=entity.org_id, entity_id=entity.id, name=name, normalized_name=key))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EntityConflictError("This name belongs to an existing entity") from exc


def create(db: Session, org_id: str, name: str) -> EntityView:
    name, key = _name(name)
    entity = Entity(id=str(uuid.uuid4()), org_id=org_id, name=name)
    db.add(entity)
    # The parent must be inserted before the alias's foreign key is checked.
    db.flush()
    _save_alias(db, entity, name, key)
    return _view(entity, [])


def add_alias(db: Session, org_id: str, entity_id: str, name: str) -> EntityView:
    entity = _get(db, org_id, entity_id)
    name, key = _name(name)
    alias = db.get(EntityAlias, (org_id, key))
    if alias is None:
        _save_alias(db, entity, name, key)
    elif alias.entity_id != entity_id:
        raise EntityConflictError("This name belongs to an existing entity")
    return _view(entity, list(db.scalars(_aliases(db, org_id).where(EntityAlias.entity_id == entity_id))))


def resolve(db: Session, org_id: str, name: str) -> Entity | None:
    return db.scalar(
        select(Entity)
        .join(EntityAlias, EntityAlias.entity_id == Entity.id)
        .where(
            Entity.org_id == org_id, EntityAlias.org_id == org_id, EntityAlias.normalized_name == normalize_name(name)
        )
    )


def merge(db: Session, org_id: str, target_id: str, source_id: str) -> EntityView:
    """Move the source's aliases and links into the target in one transaction."""
    if target_id == source_id:
        raise EntityError("Choose two different entities")
    # Take SQLite's write lock before reading links so concurrent merges cannot lose them.
    locked = db.execute(
        update(Entity).where(Entity.org_id == org_id, Entity.id.in_((target_id, source_id))).values(name=Entity.name)
    )
    if locked.rowcount != 2:
        db.rollback()
        raise EntityNotFoundError("Entity not found")
    target, source = _get(db, org_id, target_id), _get(db, org_id, source_id)
    link_query = select(RecordEntity).where(RecordEntity.entity_id.in_((target_id, source_id)))
    links = list(db.scalars(link_query))
    target_links = {(link.record_kind, link.record_id, link.role) for link in links if link.entity_id == target_id}
    for link in links:
        if link.entity_id != source_id:
            continue
        if (link.record_kind, link.record_id, link.role) in target_links:
            db.delete(link)
        else:
            link.entity_id = target_id
    for alias in db.scalars(_aliases(db, org_id).where(EntityAlias.entity_id == source_id)):
        alias.entity_id = target_id
    db.flush()
    db.delete(source)
    db.commit()
    return _view(target, list(db.scalars(_aliases(db, org_id).where(EntityAlias.entity_id == target_id))))


def link_extracted_record(db: Session, record, role: str = "related") -> None:
    """Link a named party already registered in the record's organization."""
    if not record.counterparty or (entity := resolve(db, record.org_id, record.counterparty)) is None:
        return
    if record.id is None:
        record.id = str(uuid.uuid4())
    db.add(
        RecordEntity(
            entity_id=entity.id,
            record_kind=getattr(record, "kind", RecordKind.COMMITMENT.value),
            record_id=record.id,
            role=role,
        )
    )


def _timeline(db: Session, org_id: str, meeting_ids: set[str]) -> list[MeetingEntry]:
    meetings = db.scalars(select(Meeting).where(Meeting.org_id == org_id, Meeting.id.in_(meeting_ids)))
    entries = [
        MeetingEntry(
            meeting.id,
            meeting.title,
            (meeting.actual_start or meeting.scheduled_start or meeting.created_at).isoformat(),
        )
        for meeting in meetings
    ]
    return sorted(entries, key=lambda entry: (entry.date, entry.id), reverse=True)


def dossier(db: Session, org_id: str, entity_id: str) -> Dossier:
    entity = _get(db, org_id, entity_id)
    aliases = list(db.scalars(_aliases(db, org_id).where(EntityAlias.entity_id == entity_id)))
    keys = {alias.normalized_name for alias in aliases}
    entries = ledger.records_for_entity(db, org_id, entity_id, lambda name: normalize_name(name) in keys)
    promises = [(record, roles) for record, roles in entries if record.kind == RecordKind.COMMITMENT]
    open_records = [record for record, _ in entries if record.status in ledger.OPEN_STATUSES[record.kind]]
    issue_kinds = {RecordKind.OPEN_QUESTION, RecordKind.CONDITION, RecordKind.RISK}
    return Dossier(
        entity=_view(entity, aliases),
        timeline=_timeline(db, org_id, {record.meeting_id for record, _ in entries if record.meeting_id}),
        promises_to_counterparty=[record for record, roles in promises if "recipient" in roles],
        promises_from_counterparty=[record for record, roles in promises if "promisor" in roles],
        unattributed_promises=[record for record, roles in promises if roles == {"related"}],
        concessions=[record for record, _ in entries if record.kind == RecordKind.CONCESSION],
        open_issues=[record for record in open_records if record.kind in issue_kinds],
        open_records=open_records,
    )


def _markdown(text: str) -> str:
    return _MARKDOWN_SPECIAL.sub(r"\\\1", " ".join(text.split()))


def brief(db: Session, org_id: str, entity_id: str) -> str:
    history = dossier(db, org_id, entity_id)
    lines = [
        f"# Pre-negotiation brief · {_markdown(history.entity.name)}",
        "",
        "> AI-generated brief from ledger records.",
        "",
    ]
    lines.extend(["## Meeting timeline", ""])
    lines.extend(
        [f"- {entry.date} · {_markdown(entry.title)}" for entry in history.timeline] or ["- No linked meetings."]
    )
    sections = (
        ("Promises to the counterparty", history.promises_to_counterparty),
        ("Promises from the counterparty", history.promises_from_counterparty),
        ("Promises with unspecified direction", history.unattributed_promises),
        ("Concessions", history.concessions),
        ("Open issues", history.open_issues),
        ("Open records", history.open_records),
    )
    for title, records in sections:
        lines.extend(["", f"## {title}", ""])
        lines.extend(
            [f"- {_markdown(record.text)} ({record.kind.replace('_', ' ')} · {record.status})" for record in records]
            or ["- None."]
        )
    return "\n".join(lines) + "\n"
