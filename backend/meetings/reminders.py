"""Chaser: push a Telegram reminder when a record is assigned, due in 2 days, due today or overdue.

Each stage is sent once per record and user (``ReminderSent`` keeps the highest stage pushed), so a
restart or a 15-minute tick never repeats a message. Existing backlog is not announced as "new":
only records created in the last day count as just assigned.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from ..database import new_session
from ..database.models import ActionItem, ReminderSent, TelegramLink, User
from . import agent_runs, ledger
from .scope import scoped_session
from .telegram_bot import MY_KINDS, TelegramAPI, _chat_actor, _line

logger = logging.getLogger(__name__)

NEW, SOON, TODAY, OVERDUE = range(4)
LABEL = {NEW: "New assignment", SOON: "Due in 2 days", TODAY: "Due today", OVERDUE: "Overdue"}
SOON_DAYS = 2
NEW_WITHIN = timedelta(days=1)


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def stage_for(record: ledger.RecordView, now: datetime) -> int | None:
    """The reminder stage a record is in right now, or None when nothing is worth sending."""
    due = _parse(record.due_date)
    if due is not None:
        days = (due.date() - now.date()).days
        if days < 0:
            return OVERDUE
        if days == 0:
            return TODAY
        if days <= SOON_DAYS:
            return SOON
    created = _parse(record.created_at)
    return NEW if created is not None and now - created <= NEW_WITHIN else None


def _text(record: ledger.RecordView, stage: int) -> str:
    return f"{LABEL[stage]}: {_line(record)}"


def send_reminders(api: TelegramAPI, now: datetime | None = None) -> int:
    """Push every reminder that has not been sent yet. Returns how many messages went out."""
    now = now or datetime.now(UTC)
    with new_session() as db:
        links = db.query(TelegramLink).all()
        targets = [(link.chat_id, _chat_actor(db, link.chat_id)) for link in links]
    sent = 0
    for chat_id, actor in targets:
        if actor is None:
            continue
        with scoped_session(actor) as db:
            records = ledger.list_records(db, actor.org_id, kinds=MY_KINDS, owner_id=actor.user_id, limit=200)
            done = {
                row.record_id: row.stage for row in db.query(ReminderSent).filter(ReminderSent.user_id == actor.user_id)
            }
            for record in records:
                if record.status not in ledger.OPEN_STATUSES[record.kind]:
                    continue
                stage = stage_for(record, now)
                if stage is None or stage <= done.get(record.id, -1):
                    continue
                buttons = [] if record.kind == "commitment" else [[("Done", f"done:{record.kind}:{record.id}")]]
                try:
                    api.send_message(chat_id, _text(record, stage), buttons or None)
                except Exception:
                    logger.exception("reminder: send to chat failed")
                    break  # leave unsent so the next tick retries
                row = db.get(ReminderSent, (actor.user_id, record.id)) or ReminderSent(
                    user_id=actor.user_id, record_id=record.id
                )
                row.stage, row.sent_at = stage, now
                db.add(row)
                agent_runs.record_run(
                    db,
                    actor.org_id,
                    "chaser",
                    LABEL[stage],
                    trigger_kind=record.kind,
                    trigger_id=record.id,
                    target_user_id=actor.user_id,
                )
                db.commit()
                sent += 1
    return sent


# Escalation stages share ReminderSent, keyed by the recipient, so each person is told once.
ESC_OFFICER, ESC_CHAIR = 4, 5
OFFICER_AFTER_DAYS, CHAIR_AFTER_DAYS = 1, 3


def _escalation_targets(db, item: ActionItem, now: datetime) -> list[tuple[str, int]]:
    """(recipient user id, stage) pairs due for one overdue item: the issuer first, then the assignee's manager."""
    days = (now.date() - _parse(item.due_date.isoformat()).date()).days
    targets: list[tuple[str, int]] = []
    if days >= OFFICER_AFTER_DAYS and item.assigned_by_id and item.assigned_by_id != item.assignee_id:
        targets.append((item.assigned_by_id, ESC_OFFICER))
    manager_id = db.query(User.manager_id).filter(User.id == item.assignee_id).scalar()
    if days >= CHAIR_AFTER_DAYS and manager_id and manager_id != item.assigned_by_id:
        targets.append((manager_id, ESC_CHAIR))
    return targets


def send_escalations(api: TelegramAPI, now: datetime | None = None) -> int:
    """Tell the control officer (issuer) a day after the deadline, and the assignee's manager after three."""
    now = now or datetime.now(UTC)
    sent = 0
    with new_session() as db:
        chats = {link.user_id: link.chat_id for link in db.query(TelegramLink).all()}
        done = {
            (r.user_id, r.record_id): r.stage for r in db.query(ReminderSent).filter(ReminderSent.stage >= ESC_OFFICER)
        }
        open_statuses = set(ledger.OPEN_STATUSES["action_item"]) | set(ledger.OPEN_STATUSES["poruchenie"])
        overdue = db.query(ActionItem).filter(ActionItem.status.in_(open_statuses), ActionItem.due_date < now).all()
        for item in overdue:
            if item.assignee_id is None:
                continue
            for user_id, stage in _escalation_targets(db, item, now):
                recipient_org = db.query(User.org_id).filter(User.id == user_id).scalar()
                if recipient_org != item.org_id or user_id not in chats or done.get((user_id, item.id), -1) >= stage:
                    continue
                owner = db.query(User.full_name).filter(User.id == item.assignee_id).scalar()
                text = f"Escalation, overdue: {item.title} (owner: {owner})"
                try:
                    api.send_message(chats[user_id], text, None)
                except Exception:
                    logger.exception("escalation: send failed")
                    continue
                row = db.get(ReminderSent, (user_id, item.id)) or ReminderSent(user_id=user_id, record_id=item.id)
                row.stage, row.sent_at = stage, now
                db.add(row)
                agent_runs.record_run(
                    db,
                    item.org_id,
                    "chaser",
                    "escalation",
                    trigger_kind=item.kind,
                    trigger_id=item.id,
                    target_user_id=user_id,
                )
                db.commit()
                done[(user_id, item.id)] = stage
                sent += 1
    return sent
