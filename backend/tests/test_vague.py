"""Vague-commitment detector: flags only what a chair should sharpen before approval."""

from __future__ import annotations

import pytest

from backend.meetings.vague import vague_flags


@pytest.mark.parametrize(
    ("text", "owner", "due", "expected"),
    [
        ("Проработать вопрос закупки", False, False, ["no_owner", "no_deadline", "vague_verb"]),
        ("Рассмотреть заявку до 5 января", True, True, []),
        ("Рассмотреть заявку", True, False, ["no_deadline", "vague_verb"]),
        ("We'll look into the vendor", True, False, ["no_deadline", "vague_verb"]),
        ("Подготовить отчёт в ближайшее время", True, False, ["no_deadline", "vague_time"]),
        ("Подготовить отчёт в ближайшее время", True, True, []),
        ("Мәселені қарастыру", False, True, ["no_owner", "vague_verb"]),
        ("Send the signed contract", False, True, ["no_owner"]),
        ("Send the signed contract", True, True, []),
    ],
)
def test_vague_flags(text, owner, due, expected):
    assert vague_flags(text, has_owner=owner, has_due=due) == expected


def test_ledger_view_carries_flags_for_open_commitments_only(db):
    from backend.database import ActionItem, Organization
    from backend.meetings import ledger

    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    item = ActionItem(org_id=org.id, title="Проработать вопрос")
    db.add(item)
    db.commit()
    assert ledger.get_record(db, org.id, "action_item", item.id).vague == ["no_owner", "no_deadline", "vague_verb"]
    ledger.update_status(db, org.id, "action_item", item.id, "done", actor_id=None)
    assert ledger.get_record(db, org.id, "action_item", item.id).vague == []


def test_chair_confirmation_clears_flags_and_is_chained(db):
    from backend.database import ActionItem, Organization
    from backend.meetings import ledger

    org = Organization(name="Acme", slug="acme2")
    db.add(org)
    db.flush()
    item = ActionItem(org_id=org.id, title="Проработать вопрос")
    db.add(item)
    db.commit()
    assert ledger.confirm_vague(db, org.id, "action_item", item.id).vague == []
    assert ledger.list_records(db, org.id)[0].vague == []
    assert ledger.record_history(db, org.id, "action_item", item.id)[-1].reason == ledger.VAGUE_CONFIRMED
    with pytest.raises(ledger.LedgerError):
        ledger.confirm_vague(db, org.id, "action_item", item.id)
