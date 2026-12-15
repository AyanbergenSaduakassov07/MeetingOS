"""Pilot metrics. GET only; org comes from the request's actor."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..meetings import pilot_metrics
from .scoping import request_db as get_db

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/pilot")
async def pilot(db: Session = Depends(get_db)) -> dict:
    return asdict(pilot_metrics.pilot_metrics(db, db.info["actor"].org_id))
