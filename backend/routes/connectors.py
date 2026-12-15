"""Push a ledger record to an external system. Routes only translate HTTP to the connector service."""

from __future__ import annotations

import os
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from ..connectors.base import ConnectorError, PushInProgressError
from ..connectors.bitrix24 import ORG_SETTING, WEBHOOK_ENV, Bitrix24
from ..connectors.service import push_record
from ..database import Organization, UserRole
from ..meetings import ledger
from ..meetings.audit import AccessEvent
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/ledger", tags=["connectors"])


class PushOut(BaseModel):
    system: str
    external_id: str


def get_connector(db: Session = Depends(get_db)) -> Iterator[Bitrix24]:
    org = db.get(Organization, db.info["actor"].org_id)
    try:
        connector = Bitrix24.for_org(org.settings if org else None)
    except ConnectorError as exc:
        raise HTTPException(503, str(exc)) from exc
    try:
        yield connector
    finally:
        connector.close()


@router.post("/{kind}/{record_id}/push", response_model=PushOut)
def push(
    request: Request,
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
    request.state.access_event = AccessEvent("push", kind, record_id)
    return PushOut(system=link.system, external_id=link.external_id)


settings_router = APIRouter(prefix="/api/integrations/bitrix24", tags=["connectors"])


class WebhookIn(BaseModel):
    webhook_url: HttpUrl


def _admin_org(db: Session) -> Organization:
    actor = db.info["actor"]
    if actor.user_id is not None and actor.role != UserRole.ADMIN.value:
        raise HTTPException(403, "Only administrators can change integrations")
    return db.get(Organization, actor.org_id)


def _status(org: Organization) -> dict:
    own = bool((org.settings or {}).get(ORG_SETTING))
    return {"configured": own or bool(os.environ.get(WEBHOOK_ENV, "").strip()), "source": "org" if own else "env"}


@settings_router.get("")
def get_settings(db: Session = Depends(get_db)) -> dict:
    return _status(_admin_org(db))  # the webhook URL is a secret: only whether it is set is ever returned


@settings_router.put("")
def set_webhook(body: WebhookIn, db: Session = Depends(get_db)) -> dict:
    org = _admin_org(db)
    org.settings = {
        **(org.settings or {}),
        ORG_SETTING: str(body.webhook_url),
    }  # shortcut: stored in clear, encrypt at rest later
    db.commit()
    return _status(org)


@settings_router.delete("")
def clear_webhook(db: Session = Depends(get_db)) -> dict:
    org = _admin_org(db)
    org.settings = {k: v for k, v in (org.settings or {}).items() if k != ORG_SETTING}
    db.commit()
    return _status(org)
