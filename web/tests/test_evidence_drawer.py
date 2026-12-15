"""Evidence drawer (time span + verdict), transcript <time> elements, 4-step pipeline stepper."""

from __future__ import annotations

import json
import os
import re

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)


def first_meeting_id(page: Page) -> str:
    resp = page.request.get(f"{BASE}/api/meetings")
    return next(m["id"] for m in resp.json() if m["status"] == "completed")


def test_evidence_details_show_span_and_verdict(page: Page) -> None:
    page.goto(f"{BASE}/meetings/{first_meeting_id(page)}")
    card = page.get_by_test_id("item-card").first
    expect(card).to_be_visible()
    card.get_by_test_id("item-inspect").click()
    inspector = page.get_by_test_id("record-inspector")
    inspector.get_by_test_id("evidence-details").click()
    span = inspector.get_by_test_id("evidence-span")
    expect(span).to_be_visible()
    expect(span.get_by_test_id("citation-time").first).to_have_text(
        re.compile(r".*\d+:\d\d.*")
    )
    expect(inspector.get_by_test_id("evidence-verdict")).to_have_text(
        re.compile(r".{15,}")
    )


def test_transcript_times_are_time_elements(page: Page) -> None:
    page.goto(f"{BASE}/meetings/{first_meeting_id(page)}")
    expect(page.locator('li time[datetime^="PT"]').first).to_be_attached()


def test_stepper_has_four_steps_on_processing_meeting(page: Page) -> None:
    # No seeded meeting is processing, so mock the meeting response.
    mid = first_meeting_id(page)

    def handle(route):
        body = route.fetch().json()
        body["status"] = "processing"
        route.fulfill(
            status=200, content_type="application/json", body=json.dumps(body)
        )

    page.route(re.compile(rf"/api/meetings/{mid}$"), handle)
    page.goto(f"{BASE}/meetings/{mid}")
    steps = page.get_by_test_id("pipeline-step")
    expect(steps).to_have_count(4)
    expect(steps).to_have_text(["Uploaded", "Transcribing", "Extracting", "Ready"])
    expect(page.locator('[data-testid="pipeline-step"][aria-current="step"]')).to_have_text(
        "Transcribing"
    )


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fn in (
            test_evidence_details_show_span_and_verdict,
            test_transcript_times_are_time_elements,
            test_stepper_has_four_steps_on_processing_meeting,
        ):
            page = browser.new_page()
            fn(page)
            page.close()
            print("ok", fn.__name__)
        browser.close()
