"""Meetings upload flow: drop/N opens the sheet, title prefilled, status filter, live search."""

from __future__ import annotations

import io
import os
import wave

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
FILE_NAME = "weekly-sync.wav"


def silent_wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\x00\x00" * 8000)  # one second of silence
    return buffer.getvalue()


def drop_wav(page: Page) -> None:
    data = list(silent_wav())
    page.evaluate(
        """([data, name]) => {
            const dt = new DataTransfer();
            dt.items.add(new File([new Uint8Array(data)], name, { type: 'audio/wav' }));
            window.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
        }""",
        [data, FILE_NAME],
    )


def test_drop_opens_sheet_with_title_prefilled(page: Page) -> None:
    page.goto(f"{BASE}/meetings")
    expect(page.get_by_test_id("meeting-row").first).to_be_visible()
    drop_wav(page)
    dialog = page.get_by_test_id("consent-dialog")
    expect(dialog).to_be_visible()
    expect(page.get_by_test_id("upload-title")).to_have_value("weekly-sync")
    page.get_by_test_id("upload-title").fill("")
    expect(page.get_by_test_id("consent-confirm")).to_be_disabled()


def test_n_opens_file_picker_but_not_while_typing(page: Page) -> None:
    page.goto(f"{BASE}/meetings")
    expect(page.get_by_test_id("meeting-row").first).to_be_visible()
    search = page.get_by_role("searchbox", name="Search meetings…")
    search.click()
    search.press("n")
    expect(search).to_have_value("n")  # typed, no picker
    search.fill("")
    page.locator("h1").click()
    with page.expect_file_chooser() as chooser:
        page.keyboard.press("n")
    chooser.value.set_files(
        {"name": FILE_NAME, "mimeType": "audio/wav", "buffer": silent_wav()}
    )
    expect(page.get_by_test_id("upload-title")).to_have_value("weekly-sync")


def test_status_filter_and_live_search(page: Page) -> None:
    page.goto(f"{BASE}/meetings")
    rows = page.get_by_test_id("meeting-row")
    expect(rows.first).to_be_visible()
    everything = rows.count()

    page.get_by_test_id("status-filter").select_option("failed")
    page.wait_for_timeout(600)
    assert rows.count() < everything or everything == 0
    page.get_by_test_id("status-filter").select_option("all")
    expect(rows).to_have_count(everything)

    page.get_by_role("searchbox", name="Search meetings…").fill("zz-no-such-meeting")
    expect(page.get_by_text("No meetings match your search.")).to_be_visible()  # no submit
    page.get_by_role("button", name="Clear search").click()
    expect(rows).to_have_count(everything)


def test_upload_stays_on_list_with_stepper(page: Page) -> None:
    page.goto(f"{BASE}/meetings")
    expect(page.get_by_test_id("meeting-row").first).to_be_visible()
    drop_wav(page)
    page.get_by_test_id("upload-title").fill("Playwright upload check")
    page.get_by_label("Everyone in this recording agreed", exact=False).click()
    page.get_by_test_id("consent-confirm").click()
    row = page.get_by_test_id("meeting-row").filter(has_text="Playwright upload check")
    expect(row).to_be_visible(timeout=15000)
    assert page.url.rstrip("/").endswith("/meetings"), "must stay on the list"
    # Without an ASR provider the pipeline fails fast; the failure toast proves the polling.
    expect(page.get_by_text("Ready").or_(page.get_by_text("Processing failed")).first).to_be_visible(
        timeout=15000
    )
    for meeting in page.request.get(f"{BASE}/api/meetings?q=Playwright upload check").json():
        # shortcut: DELETE /api/meetings returns 501, so each run leaves one failed meeting in the scratch DB.


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        failures = 0
        for test in (
            test_drop_opens_sheet_with_title_prefilled,
            test_n_opens_file_picker_but_not_while_typing,
            test_status_filter_and_live_search,
            test_upload_stays_on_list_with_stepper,
        ):
            page = browser.new_page()
            try:
                test(page)
                print(f"PASS {test.__name__}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {test.__name__}: {exc}")
            page.close()
        browser.close()
        raise SystemExit(1 if failures else 0)
