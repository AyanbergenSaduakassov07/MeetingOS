"""Home "My work" block and ⌘K global search, with the two endpoints stubbed."""

from __future__ import annotations

import os

from playwright.sync_api import Page, Route, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
ME = {"id": "u-me", "name": "Айгерим"}
RECORD = {
    "id": "r1",
    "kind": "poruchenie",
    "text": "Подготовить справку по тарифу",
    "status": "open",
    "owner_id": "u-me",
    "owner_name": "Айгерим",
    "due_date": "2027-01-18T00:00:00",
    "overdue": True,
    "meeting_id": "m1",
    "meeting_title": "Правление",
    "start_ms": None,
}


def _my_work(route: Route) -> None:
    picked = "owner=u-me" in route.request.url
    route.fulfill(
        json={
            "person": ME if picked else None,
            "people": [ME],
            "owe": [RECORD] if picked else [],
            "waiting": [],
            "approvals": [
                {
                    "id": "a1",
                    "meeting_id": "m1",
                    "meeting_title": "Правление",
                    "language": "ru",
                    "version": 1,
                }
            ],
            "today": [],
        }
    )


def test_my_work_asks_for_a_person_then_lists_what_i_owe(page: Page) -> None:
    page.route("**/api/my-work*", _my_work)
    page.goto(f"{BASE}/dashboard")
    block = page.get_by_test_id("my-work")
    expect(block.get_by_test_id("my-work-pick")).to_be_visible()
    expect(block.get_by_test_id("approval-row")).to_contain_text("Правление")
    expect(
        block.get_by_text("No meetings scheduled today", exact=False)
    ).to_be_visible()

    block.get_by_test_id("my-work-person").select_option("u-me")

    owe = block.get_by_test_id("owe-row")
    expect(owe).to_have_count(1)
    expect(owe).to_contain_text("Overdue")
    expect(owe).to_contain_text("Подготовить справку по тарифу")
    expect(block.get_by_text("Nobody owes you anything", exact=False)).to_be_visible()


def test_command_palette_searches_records_and_counterparties(page: Page) -> None:
    page.route("**/api/my-work*", _my_work)
    page.route(
        "**/api/search?*",
        lambda route: route.fulfill(
            json=[
                {
                    "type": "record",
                    "id": "r1",
                    "label": RECORD["text"],
                    "kind": "poruchenie",
                    "meeting_id": "m1",
                },
                {
                    "type": "counterparty",
                    "id": "KEGOC",
                    "label": "KEGOC",
                    "kind": None,
                    "meeting_id": None,
                },
            ]
        ),
    )
    page.goto(f"{BASE}/dashboard")
    expect(
        page.get_by_test_id("my-work")
    ).to_be_visible()  # shortcut listener is mounted
    page.keyboard.press("ControlOrMeta+k")
    palette = page.get_by_test_id("command-palette")
    palette.get_by_role("combobox").fill("тариф")

    expect(palette.get_by_text("Records")).to_be_visible()
    expect(palette.get_by_role("option", name="KEGOC")).to_be_visible()
    palette.get_by_role("option", name="KEGOC").click()
    expect(page).to_have_url(f"{BASE}/follow-ups?counterparty=KEGOC")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            test_my_work_asks_for_a_person_then_lists_what_i_owe(browser.new_page())
            test_command_palette_searches_records_and_counterparties(browser.new_page())
        finally:
            browser.close()
