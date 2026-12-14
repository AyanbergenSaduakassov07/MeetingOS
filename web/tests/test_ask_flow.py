"""Ask flow: palette Ask item, ?q= prefill, answer-language select, #t= deep link seek."""

from __future__ import annotations

import json
import os
import urllib.request

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
API = os.environ.get("SAIDKEEP_API_URL", "http://127.0.0.1:8571")


def first_meeting_id() -> str:
    with urllib.request.urlopen(f"{API}/api/meetings") as r:
        return next(m["id"] for m in json.load(r) if m["audio_duration_seconds"])


def test_palette_ask_item(page: Page) -> None:
    page.goto(f"{BASE}/")
    page.wait_for_load_state("networkidle")
    page.keyboard.press("Control+k")
    page.get_by_test_id("command-palette").get_by_role("combobox").fill("who owns the venue")
    ask = page.get_by_role("option", name="Ask: who owns the venue")
    expect(ask).to_be_visible()
    ask.click()
    # Prefill auto-submits: the question shows up as a turn (the answer may fail without an LLM).
    expect(page.get_by_test_id("org-copilot").get_by_text("who owns the venue")).to_be_visible()
    # ?q= is dropped after asking, so a reload or Back does not send the question again.
    expect(page).to_have_url(f"{BASE}/copilot")


def test_palette_decision_hit_opens_decision(page: Page) -> None:
    with urllib.request.urlopen(f"{API}/api/search?q=demo+day") as r:
        hits = [h for h in json.load(r) if h["type"] == "record" and h["kind"] == "decision"]
    assert hits, "seed has no decision matching 'demo day'"
    page.goto(f"{BASE}/")
    page.wait_for_load_state("networkidle")
    page.keyboard.press("Control+k")
    page.get_by_test_id("command-palette").get_by_role("combobox").fill("demo day")
    page.get_by_role("option", name=hits[0]["label"]).first.click()
    expect(page).to_have_url(f"{BASE}/decisions/{hits[0]['id']}")


def test_language_select(page: Page) -> None:
    page.goto(f"{BASE}/copilot")
    select = page.get_by_label("Answer language")
    expect(select).to_have_value("en")
    select.select_option("ru")
    sent: list[str] = []
    page.on("request", lambda r: sent.append(r.post_data or "") if "copilot/ask" in r.url else None)
    page.get_by_test_id("org-copilot-input").fill("hello")
    page.get_by_test_id("org-copilot-input").press("Enter")
    expect(page.get_by_test_id("org-copilot").get_by_text("hello")).to_be_visible()
    assert sent and json.loads(sent[0])["answer_language"] == "Russian", sent


def test_deep_link_seeks_player(page: Page) -> None:
    mid = first_meeting_id()
    page.goto(f"{BASE}/meetings/{mid}#t=30")
    expect(page.get_by_test_id("player-elapsed")).to_have_text("0:30", timeout=20000)


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for test in (
                test_palette_ask_item,
                test_palette_decision_hit_opens_decision,
                test_language_select,
                test_deep_link_seeks_player,
            ):
                test(browser.new_page())
                print(f"  ✓ {test.__name__}")
            phone = browser.new_page(viewport={"width": 390, "height": 844})
            test_language_select(phone)
            print("  ✓ language select works at phone width")
        finally:
            browser.close()
