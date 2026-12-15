"""Org glossary: canonical terms and aliases, fed to ASR, extraction and search."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..database import GlossaryTerm

MAX_ALIASES = 20
MAX_TERM_LENGTH = 100
ASR_PROMPT_CHARS = 600  # Whisper keeps roughly the last 224 tokens of its prompt; stay under that
EXTRACTION_HINT_TERMS = 80


class GlossaryError(ValueError):
    """The term or its aliases are not acceptable."""


def _clean(value: str) -> str:
    return " ".join(value.split())


def list_terms(db: Session, org_id: str) -> list[GlossaryTerm]:
    return db.query(GlossaryTerm).filter(GlossaryTerm.org_id == org_id).order_by(GlossaryTerm.term_key).all()


def add_term(db: Session, org_id: str, term: str, aliases: list[str] | None = None) -> GlossaryTerm:
    term = _clean(term)
    if not term or len(term) > MAX_TERM_LENGTH:
        raise GlossaryError(f"A term needs 1-{MAX_TERM_LENGTH} characters")
    seen = {term.casefold()}
    cleaned: list[str] = []
    for alias in aliases or []:
        alias = _clean(alias)
        if not alias or len(alias) > MAX_TERM_LENGTH:
            raise GlossaryError(f"An alias needs 1-{MAX_TERM_LENGTH} characters")
        if alias.casefold() not in seen:
            seen.add(alias.casefold())
            cleaned.append(alias)
    if len(cleaned) > MAX_ALIASES:
        raise GlossaryError(f"At most {MAX_ALIASES} aliases per term")
    key = term.casefold()
    if db.query(GlossaryTerm).filter_by(org_id=org_id, term_key=key).first():
        raise GlossaryError("This term is already in the glossary")
    row = GlossaryTerm(org_id=org_id, term=term, term_key=key, aliases=cleaned)
    db.add(row)
    db.commit()
    return row


def remove_term(db: Session, org_id: str, term_id: str) -> bool:
    row = db.query(GlossaryTerm).filter_by(org_id=org_id, id=term_id).first()
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def asr_prompt(db: Session, org_id: str) -> str | None:
    """Canonical terms only, newest last so truncation keeps the whole terms that fit; None when empty."""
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
    parts = []
    for row in list_terms(db, org_id)[:EXTRACTION_HINT_TERMS]:
        parts.append(f"{row.term} (also: {', '.join(row.aliases)})" if row.aliases else row.term)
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
