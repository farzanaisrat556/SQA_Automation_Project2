"""Playwright functional scenarios. TC-PW-001..013 mirror TC-SEL-001..013 in tests/selenium."""
import re

import pytest

from framework import data_factory
from framework.accounts import add_address_and_card, basket_lines, pick_product, unlimited_product
from framework.ui import common
from framework.ui.common import PRODUCT_SECTION

expect = pytest.importorskip("playwright.sync_api").expect

pytestmark = [pytest.mark.browser, pytest.mark.regression]


@pytest.mark.positive
def test_login_with_valid_account(shop, customer):
    """TC-PW-001 | Log in with a valid account
    Pre: Juice Shop running; account created for this test
    Data: its e-mail and password
    Steps: open login page; type credentials; click Log in; open account menu
    Expected: the account menu shows the e-mail address
    """
    shop.login(customer.email, customer.password)
    expect(shop.profile_button()).to_contain_text(customer.email)


@pytest.mark.negative
def test_login_with_wrong_password(shop, customer):
    """TC-PW-002 | Log in with a wrong password
    Pre: account exists
    Data: wrong password
    Steps: submit the login form
    Expected: "Invalid email or password." and the user stays on the login page
    """
    shop.fill_login(customer.email, "not-the-password")
    shop.page.locator("#loginButton").click()
    expect(shop.page.locator(".error").first).to_contain_text(common.MSG_BAD_LOGIN)
    expect(shop.page).to_have_url(re.compile(r"/login"))
    assert shop.page.evaluate("window.localStorage.getItem('token')") is None


@pytest.mark.negative
def test_login_button_needs_both_fields(shop):
    """TC-PW-003 | Log in button state
    Pre: Juice Shop running
    Data: empty; e-mail only; both
    Steps: observe the button after each input
    Expected: disabled, disabled, enabled
    """
    shop.open("/login")
    button = shop.page.locator("#loginButton")
    expect(button).to_be_disabled()
    shop.page.locator("#email").fill("someone@example.test")
    expect(button).to_be_disabled()
    shop.page.locator("#password").fill("something")
    expect(button).to_be_enabled()


@pytest.mark.positive
def test_register_then_log_in(shop):
    """TC-PW-004 | Multi-step: register a new account, then log in
    Pre: Juice Shop running
    Data: generated e-mail and password; first security question
    Steps: fill the registration form; submit; log in with the new account
    Expected: success message, redirect to login, successful login
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    shop.register(email, password, password)
    shop.page.locator("#registerButton").click()
    shop.snackbar(common.MSG_REGISTERED)
    expect(shop.page).to_have_url(re.compile(r"/login"))
    shop.login(email, password)
    expect(shop.profile_button()).to_contain_text(email)


@pytest.mark.negative
def test_register_with_mismatched_passwords(shop):
    """TC-PW-005 | Registration with different repeat password
    Pre: Juice Shop running
    Data: repeat password differs
    Steps: fill the form
    Expected: "Passwords do not match" and the Register button stays disabled
    """
    password = data_factory.strong_password()
    shop.register(data_factory.unique_email(), password, password + "x")
    expect(shop.page.locator("mat-error").filter(has_text=common.MSG_PASSWORD_MISMATCH)).to_be_visible()
    expect(shop.page.locator("#registerButton")).to_be_disabled()


@pytest.mark.positive
def test_search_shows_matching_product(shop, api):
    """TC-PW-006 | Search for a product by name
    Pre: product in catalogue
    Data: its full name
    Steps: open search; type the name; press Enter
    Expected: the product is listed and the term is shown in the heading
    """
    product = unlimited_product(api, minimum_stock=1)
    shop.search(product["name"])
    expect(shop.product_card(product["name"])).to_be_visible()
    expect(shop.page.locator("#searchValue")).to_have_text(product["name"])


@pytest.mark.negative
def test_search_without_match(shop):
    """TC-PW-007 | Search with no result
    Pre: Juice Shop running
    Data: random word
    Steps: search
    Expected: "No results found" and no product cards
    """
    shop.search("zzzqqqxyz")
    expect(shop.page.locator(".noResultText").first).to_contain_text(common.MSG_NO_RESULTS)
    expect(shop.page.locator("app-product")).to_have_count(0)


@pytest.mark.positive
def test_basket_workflow(shop, api, customer):
    """TC-PW-008 | Multi-step: add, increase, decrease and remove a basket item
    Pre: logged-in customer; unlimited product
    Data: one product
    Steps: log in; search; add to basket; open basket; +; -; delete
    Expected: quantity 1, 2, 1, then an empty basket with Checkout disabled
    """
    product = unlimited_product(api)
    shop.login(customer.email, customer.password)
    shop.search(product["name"])
    shop.add_to_basket(product["name"])
    shop.snackbar(f"Placed {product['name']} into basket.")
    shop.open("/basket")
    quantity = shop.basket_quantity()
    expect(quantity).to_have_text(["1"])
    shop.page.locator(".fa-plus-square").click()
    expect(quantity).to_have_text(["2"])
    shop.page.locator(".fa-minus-square").click()
    expect(quantity).to_have_text(["1"])
    shop.page.locator(".fa-trash-alt").click()
    expect(quantity).to_have_count(0)
    expect(shop.page.locator("#checkoutButton")).to_be_disabled()
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
@pytest.mark.slow
def test_checkout_end_to_end(shop, api, customer):
    """TC-PW-009 | Multi-step: buy a product from search to order confirmation
    Pre: customer with a saved address and card (created through the API)
    Data: one product
    Steps: log in; search; add; basket; Checkout; address; delivery; card; review; place order
    Expected: "Thank you for your purchase!" and an empty basket
    """
    product = unlimited_product(api)
    add_address_and_card(api, customer)
    page = shop.page
    shop.login(customer.email, customer.password)
    shop.search(product["name"])
    shop.add_to_basket(product["name"])
    shop.snackbar(f"Placed {product['name']} into basket.")
    shop.open("/basket")
    expect(shop.basket_quantity()).to_have_text(["1"])
    page.locator("#checkoutButton").click()
    page.locator("app-address mat-radio-button").first.click()
    page.locator("button[aria-label='Proceed to payment selection']").click()
    expect(page).to_have_url(re.compile(r"delivery-method"))
    page.locator("mat-radio-button").first.click()
    page.locator("button.nextButton").click()
    expect(page).to_have_url(re.compile(r"payment/shop"))
    page.locator("app-payment-method mat-radio-button").first.click()
    page.locator("button[aria-label='Proceed to review']").click()
    expect(page).to_have_url(re.compile(r"order-summary"))
    page.locator("#checkoutButton").click()
    expect(page).to_have_url(re.compile(r"order-completion"))
    expect(page.get_by_text(common.MSG_ORDER_DONE)).to_be_visible()
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
def test_submit_feedback(shop):
    """TC-PW-010 | Send customer feedback
    Pre: Juice Shop running
    Data: comment; 3 stars; solved CAPTCHA
    Steps: fill the contact form; submit
    Expected: "Thank you for your feedback."
    """
    shop.fill_feedback("Playwright feedback: easy to use.", 3)
    shop.page.locator("#submitButton").click()
    shop.snackbar(common.MSG_FEEDBACK)


@pytest.mark.negative
def test_feedback_needs_a_rating(shop):
    """TC-PW-011 | Feedback without a rating
    Pre: Juice Shop running
    Data: comment and CAPTCHA but no rating
    Steps: fill the form
    Expected: Submit button disabled
    """
    shop.fill_feedback("No rating chosen", None)
    expect(shop.page.locator("#submitButton")).to_be_disabled()


@pytest.mark.negative
def test_guarded_page_needs_login(shop):
    """TC-PW-012 | Open a protected page anonymously
    Pre: not logged in
    Data: /#/address/saved
    Steps: open the address
    Expected: "403" with "Please login to view this page."
    """
    shop.open("/address/saved")
    expect(shop.page.locator("app-error-page")).to_contain_text(common.MSG_LOGIN_REQUIRED)


@pytest.mark.positive
def test_logout(shop, customer):
    """TC-PW-013 | Log out
    Pre: logged in
    Data: valid account
    Steps: account menu; Logout; open account menu again
    Expected: token removed and the Login entry is offered
    """
    shop.login(customer.email, customer.password)
    shop.logout()
    shop.page.wait_for_function("window.localStorage.getItem('token') === null")
    shop.page.reload()
    shop.page.locator("#navbarAccount").click()
    expect(shop.page.locator("#navbarLoginButton")).to_be_visible()
    expect(shop.page.locator("#navbarLogoutButton")).to_have_count(0)


@pytest.mark.positive
def test_create_address(shop, api, customer):
    """TC-PW-014 | Multi-step: log in and save a new address
    Pre: logged-in customer without addresses
    Data: generated address
    Steps: log in; open Add New Address; fill the form; submit
    Expected: success message and the address stored once
    """
    data = data_factory.address()
    shop.login(customer.email, customer.password)
    shop.open("/address/create")
    for label, key in [("Country", "country"), ("Name", "fullName"), ("Mobile Number", "mobileNum"),
                       ("ZIP Code", "zipCode"), ("City", "city"), ("State", "state")]:
        shop.field(label).fill(str(data[key]))
    shop.page.locator("#address").fill(data["streetAddress"])
    shop.page.locator("#submitButton").click()
    shop.snackbar(f"The address at {data['city']} has been successfully added")
    stored = api.get("/api/Addresss", customer.token).json()["data"]
    assert [a["streetAddress"] for a in stored] == [data["streetAddress"]]


@pytest.mark.negative
def test_purchase_limit_message(shop, api, customer):
    """TC-PW-015 | Exceed the per-customer purchase limit in the UI
    Pre: basket already holds the maximum quantity of a limited product
    Data: one more unit
    Steps: log in; search; click Add to Basket
    Expected: "You can order only up to N items of this product." and quantity unchanged
    """
    product = pick_product(api, lambda p: p["limit"] and p["quantity"] > p["limit"], "limited with spare stock")
    api.add_to_basket(customer.token, customer.basket_id, product["id"], product["limit"]).raise_for_status()
    shop.login(customer.email, customer.password)
    shop.search(product["name"])
    shop.add_to_basket(product["name"])
    shop.snackbar(f"You can order only up to {product['limit']} items of this product.")
    assert basket_lines(api, customer) == {product["id"]: product["limit"]}


@pytest.mark.parametrize("email,password,enabled", [
    pytest.param("", "", False, id="R1-none"),
    pytest.param("a@example.test", "", False, id="R2-email-only"),
    pytest.param("", "secret", False, id="R3-password-only"),
    pytest.param("a@example.test", "secret", True, id="R4-both"),
])
def test_login_button_decision_table(shop, email, password, enabled):
    """TC-PW-016 | Decision table DT5: login button
    Pre: Juice Shop running
    Data: e-mail present x password present
    Steps: fill the form for each rule
    Expected: enabled only when both fields have a value
    """
    shop.fill_login(email, password)
    button = shop.page.locator("#loginButton")
    if enabled:
        expect(button).to_be_enabled()
    else:
        expect(button).to_be_disabled()


@pytest.mark.positive
def test_write_product_review(shop, api, customer):
    """TC-PW-017 | Multi-step: open a product and publish a review
    Pre: logged-in customer
    Data: unique review text
    Steps: log in; search; open the product; type a review; submit
    Expected: the review is stored for that product
    """
    product = unlimited_product(api, minimum_stock=1)
    message = f"Playwright review {data_factory.unique_email().split('@')[0]}"
    shop.login(customer.email, customer.password)
    shop.search(product["name"])
    shop.product_card(product["name"]).locator(PRODUCT_SECTION).click()
    dialog = shop.page.locator("mat-dialog-container")
    expect(dialog.locator("h1")).to_contain_text(product["name"])
    dialog.locator("textarea[aria-label='Text field to review a product']").fill(message)
    with shop.page.expect_response(lambda r: "/reviews" in r.url and r.request.method == "PUT"):
        dialog.locator("#submitButton").click()
    reviews = api.get(f"/rest/products/{product['id']}/reviews").json()["data"]
    assert message in [r["message"] for r in reviews]
