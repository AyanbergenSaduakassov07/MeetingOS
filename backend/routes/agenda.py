"""Read the current organization's draft agenda."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..meetings import agenda
from .ledger import RecordOut
from .scoping import request_db as get_db

router = APIRouter(tags=["agenda"])


class AgendaSectionOut(BaseModel):
    title_key: str
    items: list[RecordOut]


class AgendaOut(BaseModel):
    markdown: str
    sections: list[AgendaSectionOut]


@router.get("/api/agenda", response_model=AgendaOut)
async def get_agenda(language: agenda.AgendaLanguage = "en", db: Session = Depends(get_db)) -> AgendaOut:
    result = agenda.build_agenda(db, db.info["actor"].org_id)
    return AgendaOut(
        markdown=agenda.render_markdown(result, language),
        sections=[
            AgendaSectionOut(title_key=key, items=[RecordOut(**vars(record)) for record in records])
            for key, records in result.sections
        ],
    )
