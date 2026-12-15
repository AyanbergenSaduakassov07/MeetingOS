"""Run against a seeded Saidkeep server with python web/tests/test_redesign_p2.py."""

from __future__ import annotations

import os
from urllib.parse import urlsplit

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL", "http://127.0.0.1:5173").rstrip("/")
APPROVED_AT = "2026-12-15T09:30:00Z"


def open_meeting(page: Page) -> tuple[str, str]:
    page.emulate_media(reduced_motion="reduce")
    meetings = page.request.get(f"{BASE}/api/meetings").json()
    for meeting in meetings:
        if meeting["status"] != "completed":
            continue
        meeting_id = meeting["id"]
        intelligence = page.request.get(
            f"{BASE}/api/meetings/{meeting_id}/intelligence"
        ).json()
        if (
            intelligence["decisions"]
            and intelligence["decisions"][0]["source_start_ms"] is not None
        ):
            decision_id = intelligence["decisions"][0]["id"]
            page.route(
                f"**/api/ledger/decision/{decision_id}/details",
                lambda route, _request=None, decision_id=decision_id, meeting_id=meeting_id: (
                    route.fulfill(
                        json={
                            "decision_attribution": None,
                            "approvals": [
                                {
                                    "id": "approval-1",
                                    "name": "Dana",
                                    "occurred_at": APPROVED_AT,
                                    "version": 2,
                                    "language": "original",
                                }
                            ],
                            "linked_records": [
                                {
                                    "id": decision_id,
                                    "kind": "decision",
                                    "title": "Open decision record",
                                    "meeting_id": meeting_id,
                                }
                            ],
                        }
                    )
                ),
            )
            page.goto(f"{BASE}/meetings/{meeting_id}")
            return meeting_id, decision_id
    raise AssertionError("Seed a completed meeting whose first decision has a citation")


def expect_approval(page: Page) -> None:
    trail = page.get_by_test_id("record-approvals")
    expect(trail.get_by_text("Approved by Dana", exact=True)).to_be_visible()
    expect(trail.get_by_text("Version 2", exact=True)).to_be_visible()
    expect(trail.locator("time")).to_have_attribute("datetime", APPROVED_AT)


def test_desktop_inspector_and_decision_trail(page: Page) -> None:
    _, decision_id = open_meeting(page)
    card = page.locator("#decisions").get_by_test_id("item-card").first
    expect(card.get_by_test_id("evidence-details")).to_have_count(0)
    trigger = card.get_by_test_id("item-inspect")
    trigger.press("Enter")
    inspector = page.get_by_role("dialog")
    expect(inspector).to_be_visible()
    expect(inspector.get_by_role("heading", level=2).first).to_be_focused()
    box = inspector.bounding_box()
    assert box is not None and page.viewport_size is not None
    assert abs(box["x"] + box["width"] - page.viewport_size["width"]) < 2
    inspector.get_by_test_id("evidence-details").click()
    expect(inspector.get_by_test_id("evidence-span")).to_be_visible()
    expect_approval(page)
    page.keyboard.press("Escape")
    expect(inspector).to_have_count(0)
    expect(trigger).to_be_focused()

    trigger.press("Space")
    inspector.get_by_role("link", name="Open decision record").click()
    expect(page.get_by_test_id("decision-record")).to_be_visible()
    assert urlsplit(page.url).path == f"/decisions/{decision_id}"
    expect_approval(page)


def test_phone_sheet_closes_and_restores_focus(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    open_meeting(page)
    trigger = page.locator("#decisions").get_by_test_id("item-inspect").first
    trigger.click()
    inspector = page.get_by_role("dialog")
    expect(inspector).to_be_visible()
    box = inspector.bounding_box()
    assert box is not None and abs(box["y"] + box["height"] - 844) < 2
    assert abs(box["width"] - 390) < 2
    inspector.get_by_role("button", name="Close", exact=True).click()
    expect(inspector).to_have_count(0)
    expect(trigger).to_be_focused()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for test in (
            test_desktop_inspector_and_decision_trail,
            test_phone_sheet_closes_and_restores_focus,
        ):
            page = browser.new_page(locale="en-US")
            test(page)
            page.close()
        browser.close()
