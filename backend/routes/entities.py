"""Org-scoped counterparty and negotiation history API."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..meetings import entities
from .scoping import request_db, require_admin

router = APIRouter(prefix="/api/entities", tags=["entities"])


class NameIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class MergeIn(BaseModel):
    source_entity_id: str = Field(min_length=1, max_length=200)


def _call[T](db: Session, operation: Callable[..., T], *args: str) -> T:
    try:
        return operation(db, db.info["actor"].org_id, *args)
    except entities.EntityNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except entities.EntityConflictError as exc:
        raise HTTPException(409, str(exc)) from exc
    except entities.EntityError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("")
async def list_entities(db: Session = Depends(request_db)) -> list[entities.EntityView]:
    return _call(db, entities.list_entities)


@router.post("", status_code=201)
async def create_entity(body: NameIn, db: Session = Depends(request_db)) -> entities.EntityView:
    return _call(db, entities.create, body.name)


@router.post("/{entity_id}/aliases")
async def add_alias(entity_id: str, body: NameIn, db: Session = Depends(request_db)) -> entities.EntityView:
    return _call(db, entities.add_alias, entity_id, body.name)


@router.post("/{entity_id}/merge")
async def merge_entity(entity_id: str, body: MergeIn, db: Session = Depends(request_db)) -> entities.EntityView:
    require_admin(db, "Only an administrator can merge entities")
    return _call(db, entities.merge, entity_id, body.source_entity_id)


@router.get("/{entity_id}/dossier")
async def dossier(entity_id: str, db: Session = Depends(request_db)) -> entities.Dossier:
    return _call(db, entities.dossier, entity_id)


class MarkdownResponse(Response):
    media_type = "text/markdown"


@router.get("/{entity_id}/brief", response_class=MarkdownResponse)
async def brief(entity_id: str, db: Session = Depends(request_db)) -> MarkdownResponse:
    return MarkdownResponse(_call(db, entities.brief, entity_id))
