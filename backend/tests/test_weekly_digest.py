"""Weekly digest: only this week's closures, tenant isolation, localized output, route."""

from datetime import UTC, datetime, timedelta

from backend.database import ActionItem, Organization, RecordEvent
from backend.meetings import ledger, weekly_digest


def _org(db, slug):
    org = Organization(name=slug, slug=slug)
    db.add(org)
    db.flush()
    return org


def test_only_recent_closures_of_this_org_appear(db):
    org, other = _org(db, "a"), _org(db, "b")
    items = [
        ActionItem(org_id=o.id, title=t, kind="poruchenie")
        for o, t in ((org, "fresh"), (org, "stale"), (other, "foreign"))
    ]
    db.add_all(items)
    db.commit()
    now = datetime.now(UTC)
    for item in items:
        ledger.update_status(db, item.org_id, "poruchenie", item.id, "done", now=now)
    stale = db.query(RecordEvent).filter_by(record_id=items[1].id, to_status="done").one()
    stale.occurred_at = now - timedelta(days=20)
    db.commit()

    digest = weekly_digest.build_digest(db, org.id, now=now)
    assert [r.text for r in digest.closed] == ["fresh"]
    md = weekly_digest.render_markdown(digest, "ru")
    assert "Еженедельная сводка" in md and "fresh" in md and "foreign" not in md


def test_route(data_dir):
    from fastapi.testclient import TestClient

    from backend.app import create_app

    with TestClient(create_app()) as client:
        body = client.get("/api/digest/weekly?language=kk").json()
        assert "Апталық шолу" in body["markdown"] and body["closed"] == 0
