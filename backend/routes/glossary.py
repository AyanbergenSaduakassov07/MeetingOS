"""Org glossary: anyone in the org reads it, admins change it."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..meetings import glossary
from ..meetings.glossary import MAX_ALIASES
from .scoping import request_db as get_db, require_admin

router = APIRouter(tags=["glossary"])


class TermIn(BaseModel):
    term: str
    aliases: list[str] = Field(default_factory=list, max_length=MAX_ALIASES + 20)  # cap payload; dedupe may still trim


class TermOut(BaseModel):
    id: str
    term: str
    aliases: list[str]


@router.get("/api/glossary", response_model=list[TermOut])
async def list_terms(db: Session = Depends(get_db)) -> list[TermOut]:
    return [TermOut(id=r.id, term=r.term, aliases=r.aliases) for r in glossary.list_terms(db, db.info["actor"].org_id)]


@router.post("/api/glossary", response_model=TermOut, status_code=201)
async def add_term(body: TermIn, db: Session = Depends(get_db)) -> TermOut:
    require_admin(db, "Only an administrator can edit the glossary")
    try:
        row = glossary.add_term(db, db.info["actor"].org_id, body.term, body.aliases)
    except glossary.GlossaryError as exc:
        raise HTTPException(422, str(exc)) from exc
    return TermOut(id=row.id, term=row.term, aliases=row.aliases)


@router.put("/api/glossary/{term_id}", response_model=TermOut)
async def update_term(term_id: str, body: TermIn, db: Session = Depends(get_db)) -> TermOut:
    require_admin(db, "Only an administrator can edit the glossary")
    try:
        row = glossary.update_term(db, db.info["actor"].org_id, term_id, body.term, body.aliases)
    except glossary.GlossaryError as exc:
        raise HTTPException(422, str(exc)) from exc
    if row is None:
        raise HTTPException(404, "Term not found")
    return TermOut(id=row.id, term=row.term, aliases=row.aliases)


@router.delete("/api/glossary/{term_id}", status_code=204)
async def remove_term(term_id: str, db: Session = Depends(get_db)) -> None:
    require_admin(db, "Only an administrator can edit the glossary")
    if not glossary.remove_term(db, db.info["actor"].org_id, term_id):
        raise HTTPException(404, "Term not found")
