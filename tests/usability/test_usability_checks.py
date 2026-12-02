"""Measurable usability checks. Subjective judgements are in documentation/UsabilityChecklist.xlsx (manual).

Only countable facts are asserted here: number of steps, visible messages, presence of guidance.
"""
import pytest

from framework.accounts import unlimited_product

expect = pytest.importorskip("playwright.sync_api").expect
pytestmark = [pytest.mark.browser, pytest.mark.regression]


def test_error_message_is_visible_and_specific(shop, customer):
    """TC-USA-001 | Login error is shown on the page
    Pre: account exists
    Data: wrong password
    Steps: submit
    Expected: a message with role=alert that says what is wrong
    """
    shop.fill_login(customer.email, "wrong")
    shop.page.locator("#loginButton").click()
    alert = shop.page.locator(".error[role=alert]")
    expect(alert).to_be_visible()
    expect(alert).to_contain_text("Invalid email or password")


def test_required_field_errors_name_the_field(shop):
    """TC-USA-002 | Registration errors explain the problem
    Pre: Juice Shop running
    Data: empty then invalid e-mail
    Steps: touch the field and leave it; type an invalid value
    Expected: "Please provide an email address." then "Email address is not valid."
    """
    shop.open("/register")
    field = shop.page.locator("#emailControl")
    field.focus()
    field.blur()
    expect(shop.page.locator("mat-error")).to_contain_text("Please provide an email address.")
    field.fill("not-an-email")
    field.blur()
    expect(shop.page.locator("mat-error")).to_contain_text("Email address is not valid.")


@pytest.mark.finding
def test_password_counter_matches_stated_rule(shop):
    """TC-USA-003 | Consistent password length guidance
    Pre: Juice Shop running
    Data: registration page
    Steps: read the counter next to the password field and the rule in the error text
    Expected: the counter limit equals the maximum stated by the rule (40).
    Basis: source review shows a counter "/20" against a "5-40" rule.
    """
    shop.open("/register")
    shop.page.locator("#passwordControl").fill("abcde")
    hint = shop.page.locator("mat-hint", has_text="/").first
    expect(hint).to_be_visible()
    assert "/40" in hint.inner_text(), hint.inner_text()


def test_steps_to_buy_is_within_budget(shop, api, customer):
    """TC-USA-004 | Number of page transitions needed to order
    Pre: customer with address and card; one product
    Data: one product
    Steps: count distinct routes visited from the basket to the confirmation (API prepared data)
    Expected: at most 5 checkout pages (address, delivery, payment, summary, completion).
    Note: a budget of 5 is our assumption, documented in TestStrategy.md.
    """
    from framework.accounts import add_address_and_card

    product = unlimited_product(api)
    add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"]).raise_for_status()
    shop.login(customer.email, customer.password)
    shop.open("/basket")
    routes = []
    shop.page.on("framenavigated", lambda f: routes.append(f.url.split("#")[-1]) if f == shop.page.main_frame else None)
    page = shop.page
    page.locator("#checkoutButton").click()
    page.locator("app-address mat-radio-button").first.click()
    page.locator("button[aria-label='Proceed to payment selection']").click()
    page.locator("mat-radio-button").first.click()
    page.locator("button.nextButton").click()
    page.locator("app-payment-method mat-radio-button").first.click()
    page.locator("button[aria-label='Proceed to review']").click()
    page.locator("#checkoutButton").click()
    expect(page).to_have_url(__import__("re").compile("order-completion"))
    checkout_pages = {r.split("?")[0].split("/")[1] if "/" in r else r for r in routes} - {"basket"}
    assert len(routes) <= 6, routes
    assert len(checkout_pages) <= 5, checkout_pages


def test_empty_search_explains_next_step(shop):
    """TC-USA-005 | Empty result page gives guidance
    Pre: Juice Shop running
    Data: nonsense search
    Steps: search
    Expected: two texts: what happened and what to do
    """
    shop.search("zzzqqqxyz")
    expect(shop.page.locator(".noResultText")).to_have_count(2)
