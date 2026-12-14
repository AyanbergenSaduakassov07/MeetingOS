"""Sign-in card (show/hide key, wrong-key copy) and Settings > Integrations in Chromium."""

from __future__ import annotations

import os

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.environ.get("SAIDKEEP_TEST_URL") or os.environ.get(
    "MEETINGOS_TEST_URL", "http://127.0.0.1:5173"
)
WRONG = "That key doesn't match this workspace. Ask your administrator for the current key."


def mock_signed_out(page: Page) -> None:
    def handler(route):
        if route.request.method == "GET":
            route.fulfill(json={"auth_required": True, "authenticated": False})
        else:
            route.fulfill(status=401, json={"detail": "bad key"})

    page.route("**/api/session", handler)


def test_key_toggle_and_wrong_key(page: Page) -> None:
    mock_signed_out(page)
    page.goto(BASE)
    field = page.get_by_label("API key")
    field.fill("not-the-key")
    expect(field).to_have_attribute("type", "password")
    toggle = page.get_by_role("button", name="Show key")
    expect(toggle).to_have_attribute("aria-pressed", "false")
    toggle.click()
    expect(field).to_have_attribute("type", "text")
    expect(page.get_by_role("button", name="Hide key")).to_have_attribute("aria-pressed", "true")
    expect(page.get_by_role("button", name="RU")).to_be_visible()
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("alert")).to_have_text(WRONG)


def test_integrations_copy(page: Page) -> None:
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.goto(f"{BASE}/settings/integrations")
    expect(page.get_by_test_id("mcp-url")).to_contain_text("/mcp")
    page.get_by_role("button", name="Copy configuration").click()
    expect(page.get_by_text("Configuration copied").first).to_be_visible()
    assert "saidkeep" in page.evaluate("navigator.clipboard.readText()")
    page.get_by_role("link", name="Integrations").click()


if __name__ == "__main__":
    failed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fn in (test_key_toggle_and_wrong_key, test_integrations_copy):
            context = browser.new_context()
            page = context.new_page()
            try:
                fn(page)
                print(f"PASS {fn.__name__}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {fn.__name__}: {exc}")
            context.close()
        browser.close()
    raise SystemExit(failed)
