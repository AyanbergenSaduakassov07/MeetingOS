"""List protocol templates for the signed-in organization."""

from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..meetings.templates import ensure_templates, list_templates
from .scoping import request_db as get_db

router = APIRouter(tags=["templates"])


@router.get("/api/templates")
def get_templates(language: Literal["ru", "kk", "en"] = "ru", db: Session = Depends(get_db)) -> list[dict]:
    org_id = db.info["actor"].org_id
    ensure_templates(db, org_id)
    return list_templates(db, org_id, language)
