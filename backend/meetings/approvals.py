"""Human approval of generated artifacts (Kazakhstan AI Law 230-VIII, EU AI Act art. 50).

Every artifact version is ``draft → in_review → approved → signed``. Until a
named person approves it, the artifact carries an "AI-drafted" label. Approved
text is frozen by its SHA-256; editing it starts a new version.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import Approval, ApprovalState

MINUTES = "minutes"
ORIGINAL = "original"
DRAFT_LABEL = "AI-drafted, not approved. Review before relying on it."


class ApprovalError(ValueError):
    """A transition the workflow does not allow."""


class ApprovalNotFoundError(ApprovalError):
    pass


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def latest(db: Session, artifact_id: str, *, language: str = ORIGINAL, artifact_type: str = MINUTES):
    return (
        db.query(Approval)
        .filter_by(artifact_type=artifact_type, artifact_id=artifact_id, language=language)
        .order_by(Approval.version.desc())
        .first()
    )


def versions(db: Session, artifact_id: str, *, artifact_type: str = MINUTES) -> list[Approval]:
    return (
        db.query(Approval)
        .filter_by(artifact_type=artifact_type, artifact_id=artifact_id)
        .order_by(Approval.language, Approval.version.desc())
        .all()
    )


def get(db: Session, approval_id: str) -> Approval:
    row = db.get(Approval, approval_id)
    if row is None:
        raise ApprovalNotFoundError(f"Approval {approval_id} not found")
    return row


def save_draft(
    db: Session,
    org_id: str,
    artifact_id: str,
    text: str,
    *,
    language: str = ORIGINAL,
    translation_of_id: str | None = None,
    artifact_type: str = MINUTES,
    ai_draft: str | None = None,
) -> Approval:
    """Edit the open draft, or start a new version when the last one is frozen or in review.

    ``ai_draft`` is the machine output kept on record for version 1; later versions inherit it.
    """
    if translation_of_id is not None:
        source = get(db, translation_of_id)
        if source.artifact_id != artifact_id or source.language != ORIGINAL or language == ORIGINAL:
            raise ApprovalError("A translation must point at this artifact's original")
    current = latest(db, artifact_id, language=language, artifact_type=artifact_type)
    if current is not None and current.state == ApprovalState.DRAFT.value:
        current.text = text
        db.commit()
        return current
    row = Approval(
        org_id=org_id,
        artifact_type=artifact_type,
        artifact_id=artifact_id,
        language=language,
        version=(current.version + 1) if current else 1,
        ai_draft=current.ai_draft if current else (ai_draft or text),
        text=text,
        translation_of_id=translation_of_id,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:  # a concurrent save took this version number
        db.rollback()
        raise ApprovalError("Someone saved a newer version; reload and try again") from exc
    return row


def _move(db: Session, approval_id: str, expected: ApprovalState, target: ApprovalState) -> Approval:
    row = get(db, approval_id)
    if row.state != expected.value:
        raise ApprovalError(f"Cannot move from {row.state} to {target.value}")
    row.state = target.value
    return row


def submit_for_review(db: Session, approval_id: str, reviewers: list[str]) -> Approval:
    row = _move(db, approval_id, ApprovalState.DRAFT, ApprovalState.IN_REVIEW)
    row.reviewers = [name.strip() for name in reviewers if name.strip()]
    db.commit()
    return row


def _require_vague_confirmed(db: Session, row: Approval) -> None:
    from . import ledger  # lazy: ledger imports this module
    from .vague import VAGUE_KINDS

    open_flags = [
        r
        for r in ledger.list_records(
            db, row.org_id, kinds=tuple(VAGUE_KINDS), meeting_id=row.artifact_id, limit=ledger.MAX_LIMIT
        )
        if r.vague
    ]
    if open_flags:
        raise ApprovalError(f"{len(open_flags)} vague commitment(s) need the chair's confirmation before approval")


def approve(
    db: Session, approval_id: str, *, approver_name: str, approver_id: str | None = None, comment: str | None = None
) -> Approval:
    if not approver_name.strip():
        raise ApprovalError("Approval needs the approver's name")
    row = get(db, approval_id)
    if approver_name.strip().casefold() not in {name.casefold() for name in row.reviewers or []}:
        raise ApprovalError("Only a named reviewer can approve")
    if row.artifact_type == MINUTES:
        _require_vague_confirmed(db, row)
    row = _move(db, approval_id, ApprovalState.IN_REVIEW, ApprovalState.APPROVED)
    row.approver_name = approver_name.strip()
    row.approver_id = approver_id
    row.comment = comment
    row.approved_at = datetime.now(UTC)
    row.approved_sha256 = _digest(row.text)
    db.commit()
    return row


def sign(db: Session, approval_id: str) -> Approval:
    # shortcut: marks the state only, the ЭЦП signature itself arrives with prompt 09 (NCALayer).
    row = _move(db, approval_id, ApprovalState.APPROVED, ApprovalState.SIGNED)
    db.commit()
    return row


def verify(row: Approval) -> bool:
    """True when frozen text still matches the hash taken at approval."""
    return row.approved_sha256 is not None and row.approved_sha256 == _digest(row.text)


def label(row: Approval | None) -> str:
    # Text changed after approval no longer carries the approval.
    if row is None or row.state in (ApprovalState.DRAFT.value, ApprovalState.IN_REVIEW.value) or not verify(row):
        return DRAFT_LABEL
    when = row.approved_at.date().isoformat() if row.approved_at else "unknown date"
    return f"AI-assisted, approved by {row.approver_name} on {when}."
