"""Selenium functional scenarios. TC-SEL-nnn mirrors TC-PW-nnn in tests/playwright."""
import pytest
from selenium.webdriver.common.by import By

from framework import data_factory
from framework.accounts import add_address_and_card, basket_lines, unlimited_product
from framework.ui import common

pytestmark = [pytest.mark.browser, pytest.mark.regression]


@pytest.mark.positive
def test_login_with_valid_account(shop, customer):
    """TC-SEL-001 | Log in with a valid account
    Pre: Juice Shop running; account created for this test
    Data: its e-mail and password
    Steps: open login page; type credentials; click Log in; open account menu
    Expected: the account menu shows the e-mail address
    """
    shop.login(customer.email, customer.password)
    assert customer.email in shop.logged_in_email()


@pytest.mark.negative
def test_login_with_wrong_password(shop, customer):
    """TC-SEL-002 | Log in with a wrong password
    Pre: account exists
    Data: wrong password
    Steps: submit the login form
    Expected: "Invalid email or password." and the user stays on the login page
    """
    shop.fill_login(customer.email, "not-the-password")
    shop.click("#loginButton")
    shop.wait_text(".error", common.MSG_BAD_LOGIN)
    assert "/login" in shop.driver.current_url
    assert shop.driver.execute_script("return window.localStorage.getItem('token')") is None


@pytest.mark.negative
def test_login_button_needs_both_fields(shop):
    """TC-SEL-003 | Log in button state
    Pre: Juice Shop running
    Data: empty; e-mail only; both
    Steps: observe the button after each input
    Expected: disabled, disabled, enabled
    """
    shop.open("/login")
    assert not shop.is_enabled("#loginButton")
    shop.type("#email", "someone@example.test")
    assert not shop.is_enabled("#loginButton")
    shop.type("#password", "something")
    shop.wait.until(lambda _: shop.is_enabled("#loginButton"))


@pytest.mark.positive
def test_register_then_log_in(shop):
    """TC-SEL-004 | Multi-step: register a new account, then log in
    Pre: Juice Shop running
    Data: generated e-mail and password; first security question
    Steps: fill the registration form; submit; log in with the new account
    Expected: success message, redirect to login, successful login
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    shop.register(email, password, password)
    shop.click("#registerButton")
    shop.snackbar(common.MSG_REGISTERED)
    shop.wait.until(lambda d: "/login" in d.current_url)
    shop.login(email, password)
    assert email in shop.logged_in_email()


@pytest.mark.negative
def test_register_with_mismatched_passwords(shop):
    """TC-SEL-005 | Registration with different repeat password
    Pre: Juice Shop running
    Data: repeat password differs
    Steps: fill the form
    Expected: "Passwords do not match" and the Register button stays disabled
    """
    password = data_factory.strong_password()
    shop.register(data_factory.unique_email(), password, password + "x")
    shop.wait_text("mat-error", common.MSG_PASSWORD_MISMATCH)
    assert not shop.is_enabled("#registerButton")


@pytest.mark.positive
def test_search_shows_matching_product(shop, api):
    """TC-SEL-006 | Search for a product by name
    Pre: product in catalogue
    Data: its full name
    Steps: open search; type the name; press Enter
    Expected: the product is listed and the term is shown in the heading
    """
    product = unlimited_product(api, minimum_stock=1)
    shop.search(product["name"])
    shop.wait_for_product(product["name"])
    shop.wait_text("#searchValue", product["name"])


@pytest.mark.negative
def test_search_without_match(shop):
    """TC-SEL-007 | Search with no result
    Pre: Juice Shop running
    Data: random word
    Steps: search
    Expected: "No results found" and no product cards
    """
    shop.search("zzzqqqxyz")
    shop.wait_text(".noResultText", common.MSG_NO_RESULTS)
    assert shop.texts("app-product .name") == []


@pytest.mark.positive
def test_basket_workflow(shop, api, customer):
    """TC-SEL-008 | Multi-step: add, increase, decrease and remove a basket item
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
    shop.wait_quantities([1])
    shop.click(".fa-plus-square")
    shop.wait_quantities([2])
    shop.click(".fa-minus-square")
    shop.wait_quantities([1])
    shop.click(".fa-trash-alt")
    shop.wait_quantities([])
    shop.wait.until(lambda _: not shop.is_enabled("#checkoutButton"))
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
@pytest.mark.slow
def test_checkout_end_to_end(shop, api, customer):
    """TC-SEL-009 | Multi-step: buy a product from search to order confirmation
    Pre: customer with a saved address and card (created through the API)
    Data: one product
    Steps: log in; search; add; basket; Checkout; address; delivery; card; review; place order
    Expected: "Thank you for your purchase!" and an empty basket
    """
    product = unlimited_product(api)
    add_address_and_card(api, customer)
    shop.login(customer.email, customer.password)
    shop.search(product["name"])
    shop.add_to_basket(product["name"])
    shop.snackbar(f"Placed {product['name']} into basket.")
    shop.open("/basket")
    shop.wait_quantities([1])
    shop.click("#checkoutButton")
    shop.click("app-address mat-radio-button")
    shop.click("button[aria-label='Proceed to payment selection']")
    shop.wait.until(lambda d: "delivery-method" in d.current_url)
    shop.click("mat-radio-button")
    shop.click("button.nextButton")
    shop.wait.until(lambda d: "payment/shop" in d.current_url)
    shop.click("app-payment-method mat-radio-button")
    shop.click("button[aria-label='Proceed to review']")
    shop.wait.until(lambda d: "order-summary" in d.current_url)
    shop.click("#checkoutButton")
    shop.wait.until(lambda d: "order-completion" in d.current_url)
    shop.wait_text("body", common.MSG_ORDER_DONE)
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
def test_submit_feedback(shop):
    """TC-SEL-010 | Send customer feedback
    Pre: Juice Shop running
    Data: comment; 3 stars; solved CAPTCHA
    Steps: fill the contact form; submit
    Expected: "Thank you for your feedback."
    """
    shop.fill_feedback("Selenium feedback: easy to use.", 3)
    shop.click("#submitButton")
    shop.snackbar(common.MSG_FEEDBACK)


@pytest.mark.negative
def test_feedback_needs_a_rating(shop):
    """TC-SEL-011 | Feedback without a rating
    Pre: Juice Shop running
    Data: comment and CAPTCHA but no rating
    Steps: fill the form
    Expected: Submit button disabled
    """
    shop.fill_feedback("No rating chosen", None)
    assert not shop.is_enabled("#submitButton")


@pytest.mark.negative
def test_guarded_page_needs_login(shop):
    """TC-SEL-012 | Open a protected page anonymously
    Pre: not logged in
    Data: /#/address/saved
    Steps: open the address
    Expected: "403" with "Please login to view this page."
    """
    shop.open("/address/saved")
    shop.wait_text("app-error-page", common.MSG_LOGIN_REQUIRED)


@pytest.mark.positive
def test_logout(shop, customer):
    """TC-SEL-013 | Log out
    Pre: logged in
    Data: valid account
    Steps: account menu; Logout; open account menu again
    Expected: token removed and the Login entry is offered
    """
    shop.login(customer.email, customer.password)
    shop.logout()
    shop.wait.until(lambda d: d.execute_script("return window.localStorage.getItem('token')") is None)
    shop.driver.refresh()
    shop.open_account_menu()
    shop.visible("#navbarLoginButton")
    assert not shop.driver.find_elements(By.CSS_SELECTOR, "#navbarLogoutButton")
