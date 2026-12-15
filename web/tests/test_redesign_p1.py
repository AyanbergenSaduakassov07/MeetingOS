"""Redesign P1: phone header stays above the scroller; empty states carry title, hint, one action."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def test_phone_header_stays_visible_and_clear_of_content(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{BASE}/decisions")
    header = page.get_by_test_id("phone-header")
    expect(header.get_by_role("button", name="Menu")).to_be_visible()
    page.locator("main").evaluate("m => m.scrollTo(0, m.scrollHeight)")
    expect(header).to_be_in_viewport()
    header_bottom = header.bounding_box()["y"] + header.bounding_box()["height"]
    assert page.locator("main").bounding_box()["y"] >= header_bottom - 1


def test_filtered_register_empty_state_clears_filters(page: Page) -> None:
    page.goto(f"{BASE}/decisions?q=zzzz-no-such-decision")
    empty = page.get_by_test_id("empty-state")
    expect(empty).to_contain_text("Nothing matches these filters.")
    expect(empty).to_contain_text("Widen the period")
    empty.get_by_role("link", name="Clear filters").click()
    expect(page).to_have_url(f"{BASE}/decisions")
    expect(page.get_by_test_id("empty-state")).to_have_count(0)


def test_fonts_are_self_hosted(page: Page) -> None:
    external: list[str] = []
    page.on("request", lambda r: "fonts.g" in r.url and external.append(r.url))
    page.goto(f"{BASE}/dashboard")
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    # The UI stack prefers the system font on Apple devices, so load each face explicitly.
    for face in ("600 16px Inter", '16px "IBM Plex Mono"'):
        assert (
            page.evaluate(f"document.fonts.load('{face}').then(f => f.length)") > 0
        ), face
    resp = page.request.get(f"{BASE}/fonts/inter-latin-wght-normal.woff2")
    assert resp.ok and len(resp.body()) > 10_000
    assert not external, external


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for test in (
            test_phone_header_stays_visible_and_clear_of_content,
            test_filtered_register_empty_state_clears_filters,
            test_fonts_are_self_hosted,
        ):
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            test(page)
            page.close()
            print(f"ok {test.__name__}")
        browser.close()
