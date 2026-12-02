"""Shared Playwright fixtures (synchronous API). Imported by the conftest.py of every browser suite.

PLAYWRIGHT_BROWSER=chromium|firefox|webkit    PLAYWRIGHT_TRACE=true saves a trace for failed tests.
Traces contain what was typed, including temporary test passwords: do not submit them unchecked.
"""

import os

import pytest

from framework.config import safe_name
from framework.ui import common


@pytest.fixture(scope="session")
def playwright_browser(settings, environment_record):
    from playwright.sync_api import Error, sync_playwright

    name = os.getenv("PLAYWRIGHT_BROWSER", "chromium").strip().lower()
    if name not in {"chromium", "firefox", "webkit"}:
        raise ValueError("PLAYWRIGHT_BROWSER must be chromium, firefox or webkit")
    with sync_playwright() as playwright:
        try:
            browser = getattr(playwright, name).launch(headless=settings.headless)
        except Error as error:
            pytest.skip(f"BLOCKED: {name} not available (python -m playwright install {name}): "
                        f"{str(error)[:200]}")
        environment_record[f"playwright_{name}"] = browser.version
        yield browser
        browser.close()


@pytest.fixture
def page(request, settings, api, playwright_browser):
    context = playwright_browser.new_context(viewport={"width": 1366, "height": 900}, locale="en-US")
    context.set_default_timeout(settings.ui_timeout * 1000)
    trace = os.getenv("PLAYWRIGHT_TRACE", "false").lower() == "true"
    if trace:
        context.tracing.start(screenshots=True, snapshots=True)
    tab = context.new_page()
    yield tab

    from playwright.sync_api import Error

    report = getattr(request.node, "report_call", None)
    failed = report is not None and report.failed
    saved = []
    try:
        if report is not None and (failed or common.screenshot_every_test()):
            result = "failed" if failed else "passed"
            path = common.evidence_path("screenshots", f"{safe_name(request.node.nodeid)}_{result}", ".png")
            tab.screenshot(path=str(path))
            saved.append(f"evidence/screenshots/{path.name}")
        if trace:
            if failed:
                path = common.evidence_path("traces", safe_name(request.node.nodeid), ".zip")
                context.tracing.stop(path=str(path))
                saved.append(f"evidence/traces/{path.name}")
            else:
                context.tracing.stop()
    except Error:
        pass
    request.node.evidence_files = saved
    context.close()


@pytest.fixture
def shop(page, settings):
    from playwright.sync_api import expect

    from framework.ui.playwright_app import PlaywrightShop

    expect.set_options(timeout=settings.ui_timeout * 1000)
    page_object = PlaywrightShop(page, settings.base_url)
    page_object.prepare()
    return page_object
