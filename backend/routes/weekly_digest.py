"""Weekly digest, read-only, org-scoped."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..meetings import agenda, weekly_digest
from .scoping import request_db as get_db

router = APIRouter(tags=["digest"])


@router.get("/api/digest/weekly")
async def weekly(language: agenda.AgendaLanguage = "en", db: Session = Depends(get_db)) -> dict:
    built = weekly_digest.build_digest(db, db.info["actor"].org_id)
    return {"markdown": weekly_digest.render_markdown(built, language), "closed": len(built.closed)}
