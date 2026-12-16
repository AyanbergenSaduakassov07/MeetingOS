"""Org glossary: canonical terms and aliases, fed to ASR, extraction and search."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import GlossaryTerm

MAX_ALIASES = 20
MAX_TERM_LENGTH = 100
ASR_PROMPT_CHARS = 400  # Whisper keeps ~224 tokens; Cyrillic runs 2-3 chars/token, so 400 chars stays inside
EXTRACTION_HINT_CHARS = 4000
MIN_ALIAS_LENGTH = 2  # search ignores queries shorter than this, so shorter aliases would match everything


class GlossaryError(ValueError):
    """The term or its aliases are not acceptable."""


def _clean(value: str) -> str:
    return " ".join(value.split())


def list_terms(db: Session, org_id: str) -> list[GlossaryTerm]:
    return db.query(GlossaryTerm).filter(GlossaryTerm.org_id == org_id).order_by(GlossaryTerm.term_key).all()


def _validate(term: str, aliases: list[str] | None) -> tuple[str, list[str]]:
    term = _clean(term)
    if not term or len(term) > MAX_TERM_LENGTH:
        raise GlossaryError(f"A term needs 1-{MAX_TERM_LENGTH} characters")
    seen = {term.casefold()}
    cleaned: list[str] = []
    for alias in aliases or []:
        alias = _clean(alias)
        if not MIN_ALIAS_LENGTH <= len(alias) <= MAX_TERM_LENGTH:
            raise GlossaryError(f"An alias needs {MIN_ALIAS_LENGTH}-{MAX_TERM_LENGTH} characters")
        if "," in alias:  # the settings form edits aliases as one comma-separated field
            raise GlossaryError("An alias cannot contain a comma")
        if alias.casefold() not in seen:
            seen.add(alias.casefold())
            cleaned.append(alias)
    if len(cleaned) > MAX_ALIASES:
        raise GlossaryError(f"At most {MAX_ALIASES} aliases per term")
    return term, cleaned


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:  # a concurrent write of the same term won the race
        db.rollback()
        raise GlossaryError("This term is already in the glossary") from exc


def add_term(db: Session, org_id: str, term: str, aliases: list[str] | None = None) -> GlossaryTerm:
    term, cleaned = _validate(term, aliases)
    key = term.casefold()
    if db.query(GlossaryTerm).filter_by(org_id=org_id, term_key=key).first():
        raise GlossaryError("This term is already in the glossary")
    row = GlossaryTerm(org_id=org_id, term=term, term_key=key, aliases=cleaned)
    db.add(row)
    _commit(db)
    return row


def update_term(db: Session, org_id: str, term_id: str, term: str, aliases: list[str] | None = None) -> GlossaryTerm | None:
    row = db.query(GlossaryTerm).filter_by(org_id=org_id, id=term_id).first()
    if row is None:
        return None
    term, cleaned = _validate(term, aliases)
    key = term.casefold()
    clash = db.query(GlossaryTerm).filter(GlossaryTerm.org_id == org_id, GlossaryTerm.term_key == key, GlossaryTerm.id != term_id)
    if clash.first():
        raise GlossaryError("This term is already in the glossary")
    row.term, row.term_key, row.aliases = term, key, cleaned
    _commit(db)
    return row


def remove_term(db: Session, org_id: str, term_id: str) -> bool:
    row = db.query(GlossaryTerm).filter_by(org_id=org_id, id=term_id).first()
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def asr_prompt(db: Session, org_id: str) -> str | None:
    """Canonical terms, alphabetical, cut at the last whole term that fits the cap; None when empty."""
    out: list[str] = []
    length = 0
    for row in list_terms(db, org_id):
        length += len(row.term) + 2
        if length > ASR_PROMPT_CHARS:
            break
        out.append(row.term)
    return ", ".join(out) or None


def extraction_hint(db: Session, org_id: str) -> str:
    """A fixed-frame sentence for the extraction prompt; admin-curated text, never transcript text."""
    parts: list[str] = []
    length = 0
    for row in list_terms(db, org_id):
        part = f"{row.term} (also: {', '.join(row.aliases)})" if row.aliases else row.term
        length += len(part) + 2
        if length > EXTRACTION_HINT_CHARS:
            break
        parts.append(part)
    if not parts:
        return ""
    return (
        " This organisation's glossary; when the speakers use an alias, write the canonical term: "
        + "; ".join(parts)
        + "."
    )


def expand_query(db: Session, org_id: str, query: str) -> list[str]:
    """The query plus every spelling of any glossary term it matches, casefolded."""
    needle = query.strip().casefold()
    needles = [needle]
    for row in list_terms(db, org_id):
        spellings = [row.term, *row.aliases]
        if any(needle == s.casefold() for s in spellings):
            needles.extend(s.casefold() for s in spellings if s.casefold() not in needles)
    return needles
