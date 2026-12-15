"""Push a ledger record to an external system. Routes only translate HTTP to the connector service."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..connectors.base import ConnectorError, PushInProgressError
from ..connectors.bitrix24 import Bitrix24
from ..connectors.service import push_record
from ..meetings import ledger
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/ledger", tags=["connectors"])


class PushOut(BaseModel):
    system: str
    external_id: str


def get_connector() -> Iterator[Bitrix24]:
    try:
        connector = Bitrix24.from_env()
    except ConnectorError as exc:
        raise HTTPException(503, str(exc)) from exc
    try:
        yield connector
    finally:
        connector.close()


@router.post("/{kind}/{record_id}/push", response_model=PushOut)
def push(
    kind: str,
    record_id: str,
    db: Session = Depends(get_db),
    connector: Bitrix24 = Depends(get_connector),
) -> PushOut:
    try:
        link = push_record(db, db.info["actor"].org_id, kind, record_id, connector)
    except ledger.RecordNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ledger.LedgerError as exc:
        raise HTTPException(422, str(exc)) from exc
    except PushInProgressError as exc:
        raise HTTPException(409, str(exc)) from exc
    except ConnectorError as exc:
        raise HTTPException(502, str(exc)) from exc
    return PushOut(system=link.system, external_id=link.external_id)
