"""Executive overview (ref02): tiles match the API, chart, attention rows, large-title collapse."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
OPEN_STATUSES = {"pending", "open", "in_progress", "blocked"}


def value(page: Page, testid: str) -> int:
    return int(page.get_by_test_id(testid).locator("span").last.inner_text())


def test_header_and_tiles_match_the_api(page: Page) -> None:
    page.goto(f"{BASE}/dashboard")
    expect(
        page.get_by_role("heading", name="Executive overview", level=1)
    ).to_be_visible()
    crumbs = page.get_by_role("navigation", name="Breadcrumb")
    expect(crumbs).to_contain_text("Workspace")
    expect(crumbs).to_contain_text("Overview")

    api = page.request.get(f"{BASE}/api/dashboard?period_days=90").json()
    quality = api["extraction_quality"]
    items = page.request.get(f"{BASE}/api/commitments?limit=500").json()["items"]
    expect(page.get_by_text(f"Last {api['period_days']} days").first).to_be_visible()

    assert value(page, "stat-meetings") == api["meetings_in_period"]
    assert value(page, "stat-approved") == api["decisions_approved"]["value"]
    expect(page.get_by_test_id("stat-open-commitments")).to_contain_text(
        str(sum(1 for item in items if item["status"] in OPEN_STATUSES))
    )
    assert value(page, "stat-evidence") == (
        quality["low_confidence"] + quality["unsupported"] + quality["unverified"]
    )
    expect(page.get_by_test_id("stat-evidence")).to_have_attribute("href", "/quality")
    expect(page.get_by_test_id("stat-overdue")).to_have_text(
        f"{api['overdue_commitments']['value']} overdue"
    )


def test_chart_and_attention_rows(page: Page) -> None:
    page.goto(f"{BASE}/dashboard")
    chart = page.get_by_test_id("activity-chart")
    expect(chart.get_by_role("img")).to_be_visible()
    assert (
        chart.get_by_role("img")
        .get_attribute("aria-label")
        .startswith("Meetings per day")
    )
    expect(chart.locator("[data-count]")).to_have_count(7)

    rows = page.get_by_test_id("attention-row")
    expect(rows.first).to_be_visible()
    href = rows.first.get_by_role("link").get_attribute("href")
    assert href and href.startswith("/"), "attention row must link to its source"


def test_large_title_collapses_into_glass_bar(page: Page) -> None:
    page.goto(f"{BASE}/dashboard")
    expect(
        page.get_by_role("heading", name="Executive overview", level=1)
    ).to_be_visible()
    expect(page.get_by_test_id("overview-navbar")).to_have_count(0)
    # Scroll the app's own scroller: scroll_into_view is a no-op when the section already fits.
    page.locator("main").evaluate("m => m.scrollTo(0, m.scrollHeight)")
    expect(page.get_by_test_id("overview-navbar")).to_be_visible()


def test_phone_has_no_horizontal_scroll(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 900})
    page.goto(f"{BASE}/dashboard")
    expect(page.get_by_test_id("stat-meetings")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= 390


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for test in (
            test_header_and_tiles_match_the_api,
            test_chart_and_attention_rows,
            test_large_title_collapses_into_glass_bar,
            test_phone_has_no_horizontal_scroll,
        ):
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            test(page)
            page.close()
            print(f"ok {test.__name__}")
        browser.close()
