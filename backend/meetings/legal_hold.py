"""Legal hold: freeze a meeting against retention and deletion (prompt 13).

# shortcut: holds are per meeting only; record- and entity-level holds come with the ledger (record_events) merge.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ..database import Meeting

logger = logging.getLogger(__name__)


class LegalHoldError(ValueError):
    """A hold request missing what an auditor needs to see later."""


def place(db: Session, meeting: Meeting, *, reason: str, placed_by: str) -> Meeting:
    if not reason.strip() or not placed_by.strip():
        raise LegalHoldError("A legal hold needs a reason and the name of whoever placed it")
    meeting.legal_hold_at = datetime.now(UTC)
    meeting.legal_hold_reason = reason.strip()
    meeting.legal_hold_by = placed_by.strip()
    db.commit()
    logger.info("Legal hold placed on meeting %s by %s", meeting.id, meeting.legal_hold_by)
    return meeting


def release(db: Session, meeting: Meeting) -> Meeting:
    logger.info("Legal hold released on meeting %s (placed by %s)", meeting.id, meeting.legal_hold_by)
    meeting.legal_hold_at = None
    meeting.legal_hold_reason = None
    meeting.legal_hold_by = None
    db.commit()
    return meeting
