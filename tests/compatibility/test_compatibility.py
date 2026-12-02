"""Cross-browser and responsive-layout checks. Browser versions are recorded in the run record.

Browsers: Playwright chromium/firefox/webkit (install with `python -m playwright install`).
Missing browsers are reported BLOCKED, never passed.
"""
import pytest

from framework.ui import common

sync_api = pytest.importorskip("playwright.sync_api")
expect = sync_api.expect
pytestmark = [pytest.mark.browser, pytest.mark.regression]

BROWSERS = ["chromium", "firefox", "webkit"]
VIEWPORTS = {"phone": (375, 667), "tablet": (768, 1024), "laptop": (1366, 768)}


@pytest.fixture
def open_page(settings, api, environment_record):
    created = []

    def factory(browser_name, size=(1366, 768)):
        playwright = sync_api.sync_playwright().start()
        created.append(playwright)
        try:
            browser = getattr(playwright, browser_name).launch(headless=settings.headless)
        except sync_api.Error as error:
            pytest.skip(f"BLOCKED: {browser_name} not installed ({str(error)[:120]})")
        created.append(browser)
        environment_record[f"compat_{browser_name}"] = browser.version
        context = browser.new_context(viewport={"width": size[0], "height": size[1]}, locale="en-US")
        context.add_cookies([{"name": n, "value": v, "url": settings.base_url}
                             for n, v in common.START_COOKIES.items()])
        context.set_default_timeout(settings.ui_timeout * 1000)
        expect.set_options(timeout=settings.ui_timeout * 1000)
        created.append(context)
        return context.new_page()

    yield factory
    for item in reversed(created):
        try:
            item.close() if hasattr(item, "close") else item.stop()
        except sync_api.Error:
            pass


@pytest.mark.parametrize("browser_name", BROWSERS)
def test_login_works_in_each_browser(open_page, settings, customer, browser_name):
    """TC-CMP-001 | Login in each engine
    Pre: account exists
    Data: valid credentials
    Steps: log in
    Expected: login succeeds in chromium, firefox and webkit
    """
    page = open_page(browser_name)
    page.goto(f"{settings.base_url}/#/login")
    page.locator("#email").fill(customer.email)
    page.locator("#password").fill(customer.password)
    page.locator("#loginButton").click()
    expect(page).not_to_have_url(__import__("re").compile("/login"))
    assert page.evaluate("window.localStorage.getItem('token')")


@pytest.mark.parametrize("browser_name", BROWSERS)
def test_products_render_in_each_browser(open_page, settings, browser_name):
    """TC-CMP-002 | Product grid in each engine
    Pre: Juice Shop running
    Data: home page
    Steps: open
    Expected: at least one product card with a name
    """
    page = open_page(browser_name)
    page.goto(f"{settings.base_url}/#/search")
    expect(page.locator("app-product .name").first).to_be_visible()


@pytest.mark.parametrize("name", list(VIEWPORTS))
def test_no_horizontal_scroll_per_viewport(open_page, settings, name):
    """TC-CMP-003 | Responsive layout
    Pre: Juice Shop running
    Data: phone 375x667, tablet 768x1024, laptop 1366x768
    Steps: open the product page
    Expected: the page is not wider than the viewport and products are visible
    """
    page = open_page("chromium", VIEWPORTS[name])
    page.goto(f"{settings.base_url}/#/search")
    expect(page.locator("app-product").first).to_be_visible()
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 1, f"{overflow}px horizontal overflow at {VIEWPORTS[name]}"


def test_login_usable_on_phone(open_page, settings, customer):
    """TC-CMP-004 | Login on a phone-sized screen
    Pre: account exists
    Data: 375x667 viewport
    Steps: log in
    Expected: login succeeds
    """
    page = open_page("chromium", VIEWPORTS["phone"])
    page.goto(f"{settings.base_url}/#/login")
    page.locator("#email").fill(customer.email)
    page.locator("#password").fill(customer.password)
    page.locator("#loginButton").click()
    expect(page).not_to_have_url(__import__("re").compile("/login"))
