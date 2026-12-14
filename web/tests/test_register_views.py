"""Register saved views and the risks register in Chromium."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def total(page: Page) -> int:
    return int(page.get_by_test_id("register-total").get_attribute("data-value") or "0")


def settled(page: Page) -> int:
    """Wait for the count to match the rendered rows (or the empty state), return it."""
    expect(page.get_by_test_id("register-total")).to_be_visible()
    page.wait_for_function(
        """() => {
          const n = document.querySelector('[data-testid=register-total]');
          const rows = document.querySelectorAll('[data-testid=register-row]').length;
          return n && Number(n.dataset.value) === rows
            && !document.querySelector('[aria-busy=true]');
        }"""
    )
    return total(page)


def test_risk_row_shows_owner_and_severity(page: Page) -> None:
    page.goto(f"{BASE}/risks")
    expect(page.get_by_test_id("register-row").first).to_be_visible()
    owners = page.get_by_test_id("register-owner")
    expect(owners).to_have_count(settled(page))
    expect(page.get_by_test_id("register-table")).to_contain_text("Priya")
    expect(page.get_by_test_id("register-table")).to_contain_text("High")


def test_closed_tab_lists_only_closed(page: Page) -> None:
    page.goto(f"{BASE}/risks")
    open_count = settled(page)
    assert open_count > 0
    page.get_by_role("button", name="Closed").click()
    expect(page).to_have_url(f"{BASE}/risks?view=closed")
    closed_count = settled(page)
    if closed_count == 0:
        expect(page.get_by_text("Nothing matches these filters.")).to_be_visible()
    else:
        for chip in page.get_by_test_id("register-row").all():
            assert "Closed" in chip.inner_text()
    page.get_by_role("button", name="Open", exact=True).click()
    assert "view=" not in page.url
    assert settled(page) == open_count


def test_decision_tabs_change_url_and_count(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=all")
    everything = settled(page)
    assert everything > 0
    for name, view in (("Overdue", "overdue"), ("This quarter", "quarter")):
        page.get_by_role("button", name=name).click()
        expect(page).to_have_url(f"{BASE}/decisions?kind=all&view={view}")
        narrowed = settled(page)
        assert narrowed <= everything
        if view == "overdue":
            assert 0 < narrowed < everything, "seed has exactly one overdue item"
    page.get_by_role("button", name="All", exact=True).click()
    assert "view=" not in page.url
    assert settled(page) == everything


def test_mine_tab_needs_a_known_person(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=all")
    expect(page.get_by_role("button", name="Overdue")).to_be_visible()
    expect(page.get_by_role("button", name="Mine")).to_have_count(0)
    page.goto(f"{BASE}/dashboard")
    page.evaluate("localStorage.setItem('saidkeep:followups:mine', 'nobody')")
    page.goto(f"{BASE}/decisions?kind=all")
    page.get_by_role("button", name="Mine").click()
    expect(page).to_have_url(f"{BASE}/decisions?kind=all&view=mine")
    assert settled(page) == 0


def test_decision_record_shows_evidence(page: Page) -> None:
    page.goto(f"{BASE}/decisions?kind=decision")
    page.get_by_test_id("register-row").first.get_by_role("link").first.click()
    expect(page.get_by_test_id("decision-record")).to_be_visible()
    expect(page.get_by_test_id("decision-evidence")).to_be_visible()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for test in (
                test_risk_row_shows_owner_and_severity,
                test_closed_tab_lists_only_closed,
                test_decision_tabs_change_url_and_count,
                test_mine_tab_needs_a_known_person,
                test_decision_record_shows_evidence,
            ):
                test(browser.new_page())
                print(f"  ✓ {test.__name__}")
        finally:
            browser.close()
