"""Live viewer a11y: partial line outside aria-live, caption size control, language search."""

from __future__ import annotations

import json
import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
SID = "mock-session"
LANGS = [
    {"code": c, "name": n, "native": n, "rtl": False}
    for c, n in [
        ("en", "English"), ("ru", "Russian"), ("kk", "Kazakh"), ("de", "German"),
        ("fr", "French"), ("es", "Spanish"), ("it", "Italian"), ("pt", "Portuguese"),
        ("tr", "Turkish"), ("zh", "Chinese"),
    ]
]  # fmt: skip
SNAPSHOT = {
    "title": "Mock session", "state": "live", "last_seq": 1, "meeting_id": "m1",
    "segments": [{"segment_id": "s1", "sequence": 1, "text": "Final line", "language": "en"}],
}  # fmt: skip
EVENTS = 'id: 2\nevent: transcript.partial\ndata: {"text": "half a sentence"}\n\n'


def mock(page: Page) -> None:
    page.route("**/api/live/languages", lambda r: r.fulfill(json=LANGS))
    page.route(f"**/api/live/view/{SID}/snapshot*", lambda r: r.fulfill(json=SNAPSHOT))
    page.route(
        f"**/api/live/view/{SID}/events*",
        lambda r: r.fulfill(content_type="text/event-stream", body=EVENTS),
    )


def open_viewer(page: Page) -> None:
    mock(page)
    page.goto(f"{BASE}/watch/{SID}?t=tok")


def test_partial_is_outside_live_region(page: Page) -> None:
    open_viewer(page)
    partial = page.get_by_test_id("caption-partial")
    expect(partial).to_have_text("half a sentence")
    expect(page.locator("[aria-live] [data-testid=caption-partial]")).to_have_count(0)
    expect(page.locator("[aria-live]").get_by_text("Final line")).to_be_visible()


def font_px(page: Page) -> float:
    return float(
        page.get_by_text("Final line").evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
    )


def test_caption_size_persists(page: Page) -> None:
    open_viewer(page)
    expect(page.get_by_text("Final line")).to_be_visible()
    before = font_px(page)
    page.get_by_role("button", name="Larger captions").click()
    after = font_px(page)
    assert after > before, (before, after)
    page.reload()
    expect(page.get_by_text("Final line")).to_be_visible()
    assert font_px(page) == after
    page.get_by_role("button", name="Smaller captions").click()
    assert font_px(page) == before


def test_language_search_narrows_options(page: Page) -> None:
    open_viewer(page)
    page.get_by_role("searchbox", name="Search languages").fill("kaz")
    page.get_by_label("Captions in").click()
    options = page.get_by_role("option")
    expect(options).to_have_count(2)  # Original + Kazakh
    expect(page.get_by_role("option", name="Kazakh")).to_be_visible()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fn in (
            test_partial_is_outside_live_region,
            test_caption_size_persists,
            test_language_search_narrows_options,
        ):
            ctx = browser.new_context()
            pg = ctx.new_page()
            fn(pg)
            ctx.close()
            print("ok", fn.__name__)
        browser.close()
