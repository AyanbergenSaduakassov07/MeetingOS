"""Responsive shell: desktop sidebar, tablet rail + overlay, phone bottom tabs, sidebar counts."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def open_home(browser, width: int, height: int = 800) -> Page:
    page = browser.new_context(viewport={"width": width, "height": height}).new_page()
    page.goto(f"{BASE}/dashboard")
    expect(page.get_by_test_id("dashboard")).to_be_visible()
    return page


def test_desktop_sidebar_inline_and_shortcut(browser) -> None:
    page = open_home(browser, 1100)
    expect(page.get_by_test_id("sidebar")).to_be_visible()
    page.keyboard.press("Control+\\")
    expect(page.get_by_test_id("sidebar")).to_have_count(0)
    page.reload()
    expect(page.get_by_test_id("sidebar")).to_have_count(0)  # remembered
    page.keyboard.press("Control+\\")
    expect(page.get_by_test_id("sidebar")).to_be_visible()


def test_tablet_rail_and_overlay(browser) -> None:
    page = open_home(browser, 900)
    rail = page.get_by_test_id("sidebar")
    expect(rail).to_have_attribute("data-mode", "rail")
    expect(rail.get_by_role("link", name="Decisions")).to_have_attribute("title", "Decisions")

    rail.get_by_role("button", name="Menu").click()
    overlay = page.get_by_test_id("sidebar-overlay")
    expect(overlay.get_by_test_id("sidebar")).to_have_attribute("data-mode", "overlay")
    expect(overlay.get_by_text("Governance")).to_be_visible()
    assert page.evaluate("document.activeElement.closest('[data-testid=sidebar-overlay]') !== null")
    page.keyboard.press("Escape")
    expect(overlay).to_have_count(0)

    rail.get_by_role("button", name="Menu").click()
    overlay.get_by_role("link", name="Decisions").click()  # navigating closes it
    expect(overlay).to_have_count(0)
    assert page.url.endswith("/decisions")


def test_phone_menu_button_and_bottom_tabs(browser) -> None:
    page = open_home(browser, 390, 844)
    expect(page.get_by_test_id("sidebar")).to_have_count(0)
    menu = page.get_by_test_id("show-sidebar")
    expect(menu).to_have_text("Menu")
    menu.click()
    expect(page.get_by_test_id("sidebar-overlay")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_test_id("sidebar-overlay")).to_have_count(0)

    tabs = page.get_by_test_id("bottom-tabs")
    expect(tabs.get_by_role("link")).to_have_count(4)
    for name, path in [
        ("Meetings", "/meetings"),
        ("Actions & commitments", "/follow-ups"),
        ("Ask", "/copilot"),
        ("Home", "/dashboard"),
    ]:
        link = tabs.get_by_role("link", name=name)
        link.click()
        page.wait_for_url(f"**{path}")
        expect(link).to_have_attribute("aria-current", "page")
    # Content is not hidden behind the bar.
    box = page.locator("main").bounding_box()
    assert box and box["y"] + box["height"] <= 844
    assert page.evaluate("getComputedStyle(document.querySelector('main')).paddingBottom") != "0px"


def test_overdue_count_matches_home(browser) -> None:
    page = open_home(browser, 1280)
    overdue = page.get_by_test_id("stat-overdue").get_attribute("data-value")
    count = page.get_by_test_id("nav-count-follow-ups")
    if overdue == "0":
        expect(count).to_have_count(0)
        return
    expect(count).to_have_attribute("data-value", overdue)
    color = count.evaluate("e => getComputedStyle(e).color")
    risks = page.get_by_test_id("nav-count-risks")
    if risks.count():
        assert risks.evaluate("e => getComputedStyle(e).color") != color, "only overdue is red"


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, fn in sorted(globals().items()):
            if name.startswith("test_"):
                fn(browser)
                print(f"PASS {name}")
        browser.close()
