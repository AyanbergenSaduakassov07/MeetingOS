"""Telegram handlers run against a fake Bot API: linking, /my, Done/Blocked, and who may do what."""

from __future__ import annotations

from backend.database import ActionItem, Organization, User
from backend.database.models import RecordEvent
from backend.meetings.accounts import OrgUser
from backend.meetings.telegram_bot import handle_update, new_link_code


class FakeAPI:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, list | None]] = []
        self.answers: list[str] = []

    def send_message(self, chat_id, text, buttons=None):
        self.sent.append((chat_id, text, buttons))

    def answer_callback(self, callback_id, text):
        self.answers.append(text)


def _say(api, chat, text):
    handle_update(api, {"message": {"chat": {"id": chat}, "text": text}})


def _press(api, chat, data):
    handle_update(api, {"callback_query": {"id": "cb", "data": data, "message": {"chat": {"id": chat}}}})


def _setup(db, role="employee"):
    org = Organization(name="Acme", slug="acme")
    db.add(org)
    db.flush()
    user = User(org_id=org.id, email="a@acme.kz", full_name="Aigerim", role=role)
    db.add(user)
    db.flush()
    item = ActionItem(org_id=org.id, title="Send the report", assignee_id=user.id)
    db.add(item)
    db.commit()
    return OrgUser(org.id, user.id, role), item


def test_link_my_and_done_writes_history_with_actor(db):
    actor, item = _setup(db)
    api = FakeAPI()
    _say(api, 7, "/my")
    assert "not linked" in api.sent[-1][1]

    _say(api, 7, f"/start {new_link_code(actor)}")
    assert api.sent[-1][1].startswith("Linked")
    _say(api, 7, "/my")
    text, buttons = api.sent[-1][1:]
    assert "Send the report" in text
    assert buttons[0][0][1] == f"done:action_item:{item.id}"

    _press(api, 7, buttons[0][0][1])
    assert api.answers[-1] == "Marked done."
    db.expire_all()
    assert db.get(ActionItem, item.id).status == "done"
    event = db.query(RecordEvent).filter_by(record_id=item.id).one()
    assert (event.to_status, event.actor_id) == ("done", actor.user_id)


def test_code_is_single_use_and_garbage_is_rejected(db):
    actor, _ = _setup(db)
    code = new_link_code(actor)
    api = FakeAPI()
    _say(api, 1, f"/start {code}")
    _say(api, 2, f"/start {code}")
    _say(api, 3, "/start nonsense")
    assert [m[1].startswith("Linked") for m in api.sent] == [True, False, False]


def test_unlinked_chat_cannot_press_buttons_and_readonly_user_cannot_change(db):
    actor, item = _setup(db, role="auditor")
    api = FakeAPI()
    _press(api, 9, f"done:action_item:{item.id}")
    assert "Link this chat" in api.answers[-1]

    _say(api, 9, f"/start {new_link_code(actor)}")
    _press(api, 9, f"blocked:action_item:{item.id}")
    assert api.answers[-1] == "Your account is read-only."
    db.expire_all()
    assert db.get(ActionItem, item.id).status == "open"


def test_group_chats_cannot_be_linked(db):
    actor, _ = _setup(db)
    api = FakeAPI()
    handle_update(api, {"message": {"chat": {"id": 5, "type": "group"}, "text": f"/start {new_link_code(actor)}"}})
    assert not api.sent[-1][1].startswith("Linked")


def test_reminders_fire_once_per_stage_and_skip_backlog(db):
    from datetime import UTC, datetime, timedelta

    from backend.meetings.reminders import send_reminders

    actor, item = _setup(db)
    api = FakeAPI()
    _say(api, 7, f"/start {new_link_code(actor)}")
    api.sent.clear()
    now = datetime.now(UTC)

    assert send_reminders(api, now) == 1 and api.sent[0][1].startswith("New assignment")
    assert send_reminders(api, now) == 0  # same stage is never repeated

    item.due_date = now + timedelta(days=1)
    db.commit()
    assert send_reminders(api, now) == 1 and api.sent[-1][1].startswith("Due in 2 days")
    assert send_reminders(api, now + timedelta(days=3)) == 1 and api.sent[-1][1].startswith("Overdue")
    assert send_reminders(api, now + timedelta(days=9)) == 0

    old = ActionItem(org_id=item.org_id, title="Old backlog", assignee_id=item.assignee_id)
    old.created_at = now - timedelta(days=30)
    db.add(old)
    db.commit()
    assert send_reminders(api, now + timedelta(days=9)) == 0  # backlog without a due date stays quiet


def test_unlink_command_and_web_unlink_stop_access(db):
    from backend.meetings.telegram_bot import unlink_user

    actor, _ = _setup(db)
    api = FakeAPI()
    _say(api, 7, f"/start {new_link_code(actor)}")
    _say(api, 7, "/unlink")
    assert api.sent[-1][1].startswith("Unlinked")
    _say(api, 7, "/my")
    assert "not linked" in api.sent[-1][1]

    _say(api, 8, f"/start {new_link_code(actor)}")
    assert unlink_user(actor.user_id) == 1
    _say(api, 8, "/my")
    assert "not linked" in api.sent[-1][1]


def test_overdue_escalates_to_issuer_then_manager_once(db):
    from datetime import UTC, datetime, timedelta

    from backend.meetings.reminders import send_escalations

    actor, item = _setup(db)
    chair = User(org_id=actor.org_id, email="c@acme.kz", full_name="Chair", role="executive")
    boss = User(org_id=actor.org_id, email="b@acme.kz", full_name="Boss", role="manager")
    db.add_all([chair, boss])
    db.flush()
    db.get(User, actor.user_id).manager_id = chair.id
    now = datetime.now(UTC)
    item.assigned_by_id, item.due_date = boss.id, now - timedelta(days=1, hours=1)
    db.commit()
    api = FakeAPI()
    for chat, user in ((8, boss), (9, chair)):
        _say(api, chat, f"/start {new_link_code(OrgUser(actor.org_id, user.id, user.role))}")
    api.sent.clear()

    assert send_escalations(api, now) == 1 and api.sent[-1][0] == "8"  # issuer only at +1 day
    assert send_escalations(api, now) == 0
    assert send_escalations(api, now + timedelta(days=2)) == 1 and api.sent[-1][0] == "9"  # manager at +3
    assert send_escalations(api, now + timedelta(days=5)) == 0
    item.status = "done"
    db.commit()
    assert send_escalations(api, now + timedelta(days=9)) == 0


def test_chaser_actions_are_logged_as_agent_runs(db):
    from datetime import UTC, datetime

    from backend.meetings import agent_runs
    from backend.meetings.reminders import send_reminders

    actor, item = _setup(db)
    api = FakeAPI()
    _say(api, 7, f"/start {new_link_code(actor)}")
    assert send_reminders(api, datetime.now(UTC)) == 1
    runs = agent_runs.list_runs(db, actor.org_id, agent="chaser")
    assert [(r.action, r.trigger_id, r.target_user_id) for r in runs] == [("New assignment", item.id, actor.user_id)]
    assert agent_runs.list_runs(db, "other-org") == []
