"""Search and enrich the meetings collection before pagination."""

from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import ActionItem, Commitment, Decision, Meeting, Risk

MeetingSort = Literal["newest", "oldest", "title"]

_ITEMS = {"decisions": Decision, "actions": ActionItem, "risks": Risk, "commitments": Commitment}
_GIST_LIMIT = 240


def meeting_gist(summary: str | None) -> str | None:
    text = " ".join((summary or "").split())
    if len(text) > _GIST_LIMIT:
        return text[: _GIST_LIMIT - 1].rstrip() + "…"
    return text or None


def browse_meetings(
    db: Session,
    *,
    search: str,
    sort: MeetingSort,
    meeting_status: str | None,
    limit: int,
    offset: int,
) -> list[tuple[Meeting, dict[str, int]]]:
    item_counts = [
        select(func.count())
        .select_from(model)
        .where(model.meeting_id == Meeting.id, model.org_id == Meeting.org_id)
        .scalar_subquery()
        for model in _ITEMS.values()
    ]
    query = select(Meeting, *item_counts)
    if meeting_status:
        query = query.where(Meeting.status == meeting_status)
    if term := search.strip().casefold():
        query = query.where(
            or_(
                func.instr(func.unicode_casefold(Meeting.title), term) > 0,
                func.instr(func.unicode_casefold(Meeting.summary), term) > 0,
            )
        )

    orders = {
        "newest": Meeting.created_at.desc().nulls_last(),
        "oldest": Meeting.created_at.asc().nulls_last(),
        "title": func.unicode_casefold(Meeting.title),
    }
    rows = db.execute(query.order_by(orders[sort], Meeting.id).offset(offset).limit(limit))
    return [(meeting, dict(zip(_ITEMS, counts, strict=True))) for meeting, *counts in rows]
