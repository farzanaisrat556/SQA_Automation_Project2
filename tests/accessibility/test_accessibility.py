"""Accessibility checks with axe-core (vendored, v4.12.0) plus keyboard and structure checks.

Automated tools find only a part of all accessibility problems. A clean axe result does NOT mean the
site conforms to WCAG; manual checks with a screen reader are still required (see documentation).
Violations are reported with rule id, impact and count; WCAG 2.x A/AA tags are used.
"""
import json
from pathlib import Path

import pytest

from framework.ui import common

expect = pytest.importorskip("playwright.sync_api").expect
AXE = Path(__file__).parent / "vendor" / "axe.min.js"
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

pytestmark = [pytest.mark.browser, pytest.mark.regression]


def scan(shop, name: str) -> list[dict]:
    page = shop.page
    page.add_script_tag(content=AXE.read_text(encoding="utf-8"))
    result = page.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
    path = common.evidence_path("logs", f"axe_{name}", ".json")
    path.write_text(json.dumps({"url": result["url"], "violations": [
        {"id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": len(v["nodes"])}
        for v in result["violations"]]}, indent=2), encoding="utf-8")
    return result["violations"]


def summary(violations) -> str:
    return "; ".join(f"{v['id']} ({v['impact']}, {len(v['nodes'])} nodes)" for v in violations)


@pytest.mark.finding
@pytest.mark.parametrize("route,ready", [
    ("/login", "#loginButton"), ("/register", "#registerButton"),
    ("/contact", "#submitButton"), ("/search", "app-product"),
])
def test_axe_serious_or_critical_violations(shop, route, ready):
    """TC-A11Y-101 | axe-core scan of key pages
    Pre: Juice Shop running
    Data: login, register, contact, search pages
    Steps: open page; run axe-core (WCAG 2.0/2.1 A and AA rules)
    Expected: no violation with impact serious or critical.
    Basis: WCAG A/AA are the usual target; any failure is a candidate defect to verify manually.
    """
    shop.open(route)
    expect(shop.page.locator(ready).first).to_be_visible()
    found = scan(shop, route.strip("/"))
    serious = [v for v in found if v["impact"] in ("serious", "critical")]
    assert not serious, summary(serious)


def test_login_form_is_keyboard_operable(shop, customer):
    """TC-A11Y-102 | Keyboard-only login
    Pre: account exists
    Data: valid credentials
    Steps: focus e-mail; type; Tab; type; Enter
    Expected: logged in without a mouse
    """
    shop.open("/login")
    shop.page.locator("#email").focus()
    shop.page.keyboard.type(customer.email)
    shop.page.keyboard.press("Tab")
    shop.page.keyboard.type(customer.password)
    shop.page.keyboard.press("Enter")
    expect(shop.page).not_to_have_url(__import__("re").compile("/login"))


def test_product_card_opens_with_keyboard(shop, api):
    """TC-A11Y-103 | Keyboard activation of a product card
    Pre: Juice Shop running
    Data: first product card
    Steps: focus the card; press Enter
    Expected: the details dialog opens
    """
    shop.search("")
    card = shop.page.locator(common.PRODUCT_SECTION).first
    card.focus()
    shop.page.keyboard.press("Enter")
    expect(shop.page.locator("mat-dialog-container")).to_be_visible()


def test_form_fields_have_accessible_names(shop):
    """TC-A11Y-104 | Login and registration inputs are labelled
    Pre: Juice Shop running
    Data: input fields
    Steps: read aria-label, label or placeholder of each input
    Expected: every visible input has an accessible name
    """
    for route in ("/login", "/register"):
        shop.open(route)
        expect(shop.page.locator("input").first).to_be_visible()
        unnamed = shop.page.evaluate("""() => [...document.querySelectorAll('input:not([type=hidden])')]
            .filter(i => !(i.getAttribute('aria-label') || i.labels?.length || i.getAttribute('aria-labelledby')))
            .map(i => i.id || i.name || i.type)""")
        assert not unnamed, f"{route}: unnamed inputs {unnamed}"


def test_page_language_and_title(shop):
    """TC-A11Y-105 | Document language and title
    Pre: Juice Shop running
    Data: home page
    Steps: read <html lang> and <title>
    Expected: both present and not empty
    """
    shop.open("/search")
    expect(shop.page.locator("app-product").first).to_be_visible()
    assert shop.page.evaluate("document.documentElement.lang")
    assert shop.page.title().strip()


def test_product_images_have_alternative_text(shop):
    """TC-A11Y-106 | Product images have alt text
    Pre: Juice Shop running
    Data: product grid
    Steps: read alt of every product image
    Expected: no product image without alt text
    """
    shop.open("/search")
    expect(shop.page.locator("app-product").first).to_be_visible()
    missing = shop.page.evaluate("[...document.querySelectorAll('app-product img')].filter(i => !i.alt.trim()).length")
    assert missing == 0
