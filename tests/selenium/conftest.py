"""Selenium fixtures: a fresh browser for every test, with screenshots as evidence."""
import pytest

from framework.config import safe_name
from framework.ui import common


def build_driver(settings):
    from selenium import webdriver

    name = settings.browser
    if name == "chrome":
        options, factory = webdriver.ChromeOptions(), webdriver.Chrome
    elif name == "edge":
        options, factory = webdriver.EdgeOptions(), webdriver.Edge
    elif name == "firefox":
        options, factory = webdriver.FirefoxOptions(), webdriver.Firefox
    else:
        raise ValueError(f"BROWSER must be chrome, edge or firefox (got '{name}')")
    if settings.headless:
        options.add_argument("-headless" if name == "firefox" else "--headless=new")
    if name != "firefox":
        options.add_argument("--lang=en-US")
    driver = factory(options=options)  # Selenium Manager downloads a matching driver if needed
    driver.set_window_size(1366, 900)
    return driver


@pytest.fixture
def driver(request, settings, api, environment_record):
    from selenium.common.exceptions import WebDriverException

    try:
        browser = build_driver(settings)
    except WebDriverException as error:
        pytest.skip(f"BLOCKED: could not start {settings.browser} with Selenium: {str(error.msg)[:200]}")
    capabilities = browser.capabilities
    environment_record[f"selenium_{capabilities.get('browserName')}"] = capabilities.get("browserVersion", "")
    yield browser
    report = getattr(request.node, "report_call", None)
    if report is not None and (report.failed or common.screenshot_every_test()):
        result = "failed" if report.failed else "passed"
        path = common.evidence_path("screenshots", f"{safe_name(request.node.nodeid)}_{result}", ".png")
        try:
            if browser.save_screenshot(str(path)):
                request.node.evidence_files = [f"evidence/screenshots/{path.name}"]
        except WebDriverException:
            pass
    browser.quit()


@pytest.fixture
def shop(driver, settings):
    from framework.ui.selenium_app import SeleniumShop

    page_object = SeleniumShop(driver, settings.base_url, settings.ui_timeout)
    page_object.prepare()
    return page_object
