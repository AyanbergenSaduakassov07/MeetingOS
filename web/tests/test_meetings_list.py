"""Browse the seeded meetings and exercise the catalog controls in Chromium."""

from __future__ import annotations

import os
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Page, Route, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def test_catalog_details_search_and_sort(page: Page) -> None:
    page.goto(f"{BASE}/meetings")
    rows = page.get_by_test_id("meeting-row")
    # Count from the API: other suites (upload) add meetings to the seeded three.
    total = len(page.request.get(f"{BASE}/api/meetings").json())
    expect(rows).to_have_count(total)
    robotics = rows.filter(has_text="Robotics club weekly sync")
    expect(robotics).to_contain_text("English")
    expect(robotics).to_contain_text("sponsor money still pending")
    expect(page.locator("thead th", has_text="Decisions")).to_have_count(1)  # hidden < lg

    page.get_by_label("Sort meetings").select_option("title")
    expect(rows.first).to_contain_text("Clinic app v2 release go/no-go")

    search = page.get_by_role("searchbox")
    search.fill(" SPONSOR MONEY STILL PENDING ")
    search.press("Enter")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("Robotics club weekly sync")

    search.fill("no matching meeting")
    search.press("Enter")
    expect(page.get_by_text("No meetings match your search.")).to_be_visible()
    expect(rows).to_have_count(0)
    page.get_by_role("button", name="Clear search").click()
    expect(rows).to_have_count(total)


def test_catalog_pages_return_to_the_first_page_after_sorting(page: Page) -> None:
    def serve_rows(route: Route) -> None:
        params = parse_qs(urlparse(route.request.url).query)
        offset = int(params.get("offset", ["0"])[0])
        numbers = range(offset + 1, min(offset + 51, 52) + 1)
        route.fulfill(
            json=[
                {
                    "id": str(number),
                    "title": f"Meeting {number}",
                    "status": "completed",
                    "item_counts": {
                        "decisions": 0,
                        "actions": 0,
                        "risks": 0,
                        "commitments": 0,
                    },
                }
                for number in numbers
            ]
        )

    page.route("**/api/meetings?*", serve_rows)
    page.goto(f"{BASE}/meetings")
    rows = page.get_by_test_id("meeting-row")
    expect(rows).to_have_count(50)
    expect(rows.last).to_contain_text("Meeting 50")
    page.get_by_role("button", name="Next page").click()
    expect(rows).to_have_count(2)
    expect(rows.first).to_contain_text("Meeting 51")
    expect(page.get_by_role("button", name="Next page")).to_be_disabled()

    page.get_by_label("Sort meetings").select_option("oldest")
    expect(rows).to_have_count(50)
    expect(rows.first).to_contain_text("Meeting 1")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            test_catalog_details_search_and_sort(
                browser.new_page(viewport={"width": 390, "height": 844})
            )
            test_catalog_pages_return_to_the_first_page_after_sorting(
                browser.new_page()
            )
        finally:
            browser.close()
