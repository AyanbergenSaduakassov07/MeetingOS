"""Shell visual pass: workspace label, Commitments label, floating glass chrome, theme switching."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def test_sidebar_matches_reference(page: Page) -> None:
    page.goto(f"{BASE}/dashboard")
    sidebar = page.get_by_test_id("sidebar")
    expect(sidebar.get_by_test_id("workspace-label")).to_have_text("Workspace")
    for group in ("Workspace", "Governance", "Intelligence"):
        expect(sidebar.get_by_text(group, exact=True).last).to_be_visible()
    link = sidebar.get_by_role("link", name="Commitments")
    expect(link).to_be_visible()
    # The label fits: no ellipsis truncation.
    assert link.locator("span").first.evaluate("e => e.scrollWidth <= e.clientWidth")
    expect(sidebar.get_by_role("link", name="Overview")).to_have_attribute("aria-current", "page")
    expect(sidebar.get_by_role("link", name="Settings")).to_be_visible()
    expect(sidebar.get_by_test_id("language-menu")).to_be_visible()
    # iPadOS-style floating glass panel, inset from the window edge.
    assert "glass" in (sidebar.get_attribute("class") or "")
    box = sidebar.bounding_box()
    assert box and box["x"] >= 8 and box["y"] >= 8

    sidebar.get_by_test_id("open-palette").click()
    expect(page.get_by_role("dialog")).to_be_visible()


def test_commitments_label_translated(page: Page) -> None:
    page.goto(f"{BASE}/dashboard")
    page.get_by_test_id("language-menu").click()
    page.get_by_role("menuitem", name="Русский").click()
    sidebar = page.get_by_test_id("sidebar")
    expect(sidebar.get_by_role("link", name="Обязательства")).to_be_visible()
    expect(sidebar.get_by_test_id("workspace-label")).to_have_text("Рабочее пространство")
    page.get_by_test_id("language-menu").click()
    page.get_by_role("menuitem", name="English").click()


def test_phone_chrome_is_glass(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{BASE}/dashboard")
    tabs = page.get_by_test_id("bottom-tabs")
    assert "glass" in (tabs.get_attribute("class") or "")
    expect(tabs.get_by_role("link", name="Commitments")).to_be_visible()
    page.get_by_test_id("show-sidebar").click()
    overlay_sidebar = page.get_by_test_id("sidebar-overlay").get_by_test_id("sidebar")
    assert "glass" in (overlay_sidebar.get_attribute("class") or "")
    assert page.evaluate("document.documentElement.scrollWidth <= 390")


def is_dark(page: Page) -> bool:
    return page.evaluate("document.documentElement.classList.contains('dark')")


def test_dark_choice_persists(page: Page) -> None:
    page.emulate_media(color_scheme="light")
    page.goto(f"{BASE}/settings/language")
    appearance = page.get_by_test_id("appearance")
    appearance.get_by_text("Dark", exact=True).click()
    assert is_dark(page)
    page.reload()
    page.get_by_test_id("appearance").wait_for()
    assert is_dark(page), "dark survives reload"
    # The sidebar quick toggle flips back to light.
    page.get_by_test_id("theme-toggle").click()
    assert not is_dark(page)
    expect(page.get_by_test_id("appearance").get_by_role("radio", name="Light")).to_be_checked()


def test_system_follows_device(page: Page) -> None:
    page.goto(f"{BASE}/settings/language")
    page.get_by_test_id("appearance").get_by_text("System", exact=True).click()
    page.emulate_media(color_scheme="dark")
    page.wait_for_function("document.documentElement.classList.contains('dark')")
    page.emulate_media(color_scheme="light")
    page.wait_for_function("!document.documentElement.classList.contains('dark')")
    page.reload()
    page.get_by_test_id("appearance").wait_for()
    assert not is_dark(page)


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for test in (
                test_sidebar_matches_reference,
                test_commitments_label_translated,
                test_phone_chrome_is_glass,
                test_dark_choice_persists,
                test_system_follows_device,
            ):
                test(browser.new_page(viewport={"width": 1440, "height": 900}))
                print(f"  ✓ {test.__name__}")
        finally:
            browser.close()
