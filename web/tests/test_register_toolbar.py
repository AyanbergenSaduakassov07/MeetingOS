"""Register toolbar: search, status filter, kind filter and "Clear filters" in Chromium."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def total(page: Page) -> int:
    return int(page.get_by_test_id("register-total").get_attribute("data-value") or "0")


def test_search_and_clear_filters(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=all")
    rows = page.get_by_test_id("register-row")
    expect(rows.first).to_be_visible()
    everything = total(page)
    expect(rows).to_have_count(everything)

    page.get_by_role("searchbox", name="Search records").fill("zz-no-such-record")
    expect(page.get_by_test_id("register-total")).to_have_attribute("data-value", "0")
    expect(page.get_by_text("Nothing matches these filters.")).to_be_visible()

    page.get_by_role("button", name="Clear filters").click()
    expect(page.get_by_test_id("register-total")).to_have_attribute(
        "data-value", str(everything)
    )
    assert "kind=all" in page.url, "Clear filters must keep the record type"


def test_status_filter_narrows_rows(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=all")
    expect(page.get_by_test_id("register-row").first).to_be_visible()
    everything = total(page)

    page.get_by_role("combobox", name="Status").click()
    options = page.get_by_role("option")
    expect(options.nth(1)).to_be_visible()  # "All" plus at least one status
    status = options.nth(1).inner_text()
    options.nth(1).click()

    expect(page.get_by_role("combobox", name="Status")).to_contain_text(status)
    narrowed = total(page)
    assert 0 < narrowed <= everything
    expect(page.get_by_test_id("register-row")).to_have_count(narrowed)


def test_kind_change_resets_status(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=all&status=agreed")
    page.get_by_role("combobox", name="Record type").click()
    page.get_by_role("option", name="Decision", exact=True).click()
    expect(page).to_have_url(f"{BASE}/decisions?kind=decision")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for test in (
                test_search_and_clear_filters,
                test_status_filter_narrows_rows,
                test_kind_change_resets_status,
            ):
                test(browser.new_page())
                print(f"  ✓ {test.__name__}")
            test_search_and_clear_filters(
                browser.new_page(viewport={"width": 390, "height": 844})
            )
            print("  ✓ toolbar works at phone width")
        finally:
            browser.close()
