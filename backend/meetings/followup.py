# ruff: noqa: RUF001
"""Follow-up agent: draft a letter to the counterparty after a negotiation; it is sent only once a human approves.

The draft is an ``Approval`` (artifact_type ``followup``) so the existing review/approve routes gate it.
No email connector exists yet, so ``send`` records a ``sent`` agent run and returns the rendered message.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import Approval, ApprovalState, Meeting
from ..database.models import AgentRun, AgreedPointSet
from . import agent_runs, approvals, entities
from .redaction import redact_for_egress

logger = logging.getLogger(__name__)

ARTIFACT = "followup"
AGENT = "followup"
LANGUAGES = ("en", "ru", "kk")
LLM_MAX_TOKENS = 700
AI_LABEL = {
    "en": "AI-generated draft. A person reviews and approves it before it is sent.",
    "ru": "Черновик составлен ИИ. Перед отправкой его проверяет и одобряет человек.",
    "kk": "Жобаны жасанды интеллект дайындады. Жіберер алдында адам тексеріп, бекітеді.",
}
HEADINGS = {
    "en": ("Dear {name},", 'Thank you for the meeting "{title}". Points we agreed:', "Open commitments:"),
    "ru": (
        "Уважаемые коллеги из {name},",
        "Благодарим за встречу «{title}». Согласованные пункты:",
        "Открытые обязательства:",
    ),
    "kk": ("Құрметті {name} өкілдері,", "«{title}» кездесуі үшін рақмет. Келісілген тармақтар:", "Ашық міндеттемелер:"),
}
_SYSTEM = (
    "You write a short, polite business follow-up letter body from the facts given. Use only those facts: "
    "no new figures, dates or promises. Output the body only, no greeting, no signature."
)


class FollowupError(ValueError):
    """The request is not valid or the draft is not in a sendable state."""


class FollowupNotFoundError(FollowupError):
    """Unknown meeting, counterparty or follow-up draft."""


def _facts(db: Session, org_id: str, meeting_id: str, entity_id: str, language: str) -> tuple[list[str], list[str]]:
    sets = db.scalars(
        select(AgreedPointSet).where(AgreedPointSet.meeting_id == meeting_id, AgreedPointSet.org_id == org_id)
    )
    points = [
        p["text"].get(language) or p["text"].get("en") or next(iter(p["text"].values())) for s in sets for p in s.points
    ]
    open_commitments = [r.text for r in entities.dossier(db, org_id, entity_id).open_records if r.kind == "commitment"]
    return points, open_commitments


def _template(language: str, name: str, title: str, points: list[str], commitments: list[str]) -> str:
    _, intro, open_head = HEADINGS[language]
    lines = [intro.format(title=title), *[f"- {p}" for p in points]]
    if commitments:
        lines += ["", open_head, *[f"- {c}" for c in commitments]]
    return "\n".join(lines)


async def _body(language: str, facts_text: str, fallback: str, provider) -> str:
    """LLM wording of the letter body; any provider failure falls back to the plain template."""
    try:
        if provider is None:
            from ..ai import get_llm_provider

            provider = get_llm_provider()
        prompt = f"Write the letter body in the language with ISO code '{language}'.\n\n{redact_for_egress(facts_text)}"
        return (await provider.generate(prompt, system=_SYSTEM, max_tokens=LLM_MAX_TOKENS)).text.strip() or fallback
    except Exception as exc:  # providers raise many types; the template is a safe substitute
        logger.warning("Follow-up wording unavailable, using template: %s", exc)
        return fallback


async def draft(db: Session, org_id: str, meeting_id: str, entity_id: str, language: str, *, provider=None) -> Approval:
    """Store an AI-labelled draft letter for human review. Nothing is sent."""
    if language not in LANGUAGES:
        raise FollowupError(f"Language must be one of {', '.join(LANGUAGES)}")
    meeting = db.scalar(select(Meeting).where(Meeting.id == meeting_id, Meeting.org_id == org_id))
    if meeting is None:
        raise FollowupNotFoundError("Meeting not found")
    entity = next((e for e in entities.list_entities(db, org_id) if e.id == entity_id), None)
    if entity is None:
        raise FollowupNotFoundError("Counterparty not found")
    points, commitments = _facts(db, org_id, meeting_id, entity_id, language)
    if not points and not commitments:
        raise FollowupError("Nothing to follow up: no agreed points or open commitments")
    fallback = _template(language, entity.name, meeting.title or "", points, commitments)
    facts = "\n".join(["Agreed points:", *points, "Open commitments:", *commitments])
    body = await _body(language, facts, fallback, provider)
    greeting = HEADINGS[language][0].format(name=entity.name)
    text = f"[{AI_LABEL[language]}]\n\n{greeting}\n\n{body}"
    row = approvals.save_draft(db, org_id, f"{meeting_id}:{entity_id}", text, language=language, artifact_type=ARTIFACT)
    agent_runs.record_run(db, org_id, AGENT, "drafted", trigger_kind="meeting", trigger_id=meeting_id)
    db.commit()
    return row


def _sent_run(db: Session, approval_id: str) -> AgentRun | None:
    return db.scalar(
        select(AgentRun).where(AgentRun.agent == AGENT, AgentRun.action == "sent", AgentRun.trigger_id == approval_id)
    )


def send(db: Session, approval_id: str) -> dict:
    """Send an approved draft once. A repeat call returns the same message without a second send."""
    row = db.get(Approval, approval_id)
    if row is None or row.artifact_type != ARTIFACT:
        raise FollowupNotFoundError("Follow-up draft not found")
    if row.state not in (ApprovalState.APPROVED.value, ApprovalState.SIGNED.value) or not approvals.verify(row):
        raise FollowupError("The follow-up must be approved by a person before it is sent")
    prior = _sent_run(db, approval_id)
    if prior is None:
        # shortcut: no email connector yet, so "sent" is recorded and the message returned; wire a sender here.
        prior = agent_runs.record_run(
            db, row.org_id, AGENT, "sent", trigger_kind="approval", trigger_id=approval_id, approver_id=row.approver_id
        )
        db.flush()
        # shortcut: re-check after the write lock is taken instead of a unique index (needs a migration);
        # a concurrent sender that committed first wins and we return its record. Upgrade to a unique key.
        first = db.scalars(
            select(AgentRun)
            .where(AgentRun.agent == AGENT, AgentRun.action == "sent", AgentRun.trigger_id == approval_id)
            .order_by(AgentRun.created_at, AgentRun.id)
        ).first()
        if first is not None and first.id != prior.id:
            db.rollback()
            prior = first
        else:
            db.commit()
    sent_at = prior.created_at or datetime.now(UTC)
    return {
        "approval_id": row.id,
        "language": row.language,
        "message": row.text,
        "sent_at": sent_at,
        "approved_by": row.approver_name,
    }
