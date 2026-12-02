"""Invalid-data and error-guessing tests: nulls, wrong types, missing fields, oversized and odd input.

Principle: bad input must be refused with a client error (4xx), nothing must be stored,
and the server must keep answering. A 500 response is treated as a failure of that principle.
"""
import pytest

from framework import data_factory
from framework.accounts import basket_lines, unlimited_product

pytestmark = [pytest.mark.negative, pytest.mark.regression]


def still_alive(api) -> bool:
    return api.get("/rest/admin/application-version").status_code == 200


def case(*values, id):
    return pytest.param(*values, id=id)


@pytest.mark.parametrize("body", [
    case({}, id="empty-object"),
    case({"email": None, "password": None}, id="both-null"),
    case({"email": "", "password": ""}, id="both-empty"),
    case({"email": "   ", "password": "   "}, id="spaces-only"),
    case({"email": ["a@example.test"], "password": "x"}, id="email-is-array"),
    case({"email": {"nested": True}, "password": "x"}, id="email-is-object"),
])
def test_login_refuses_unusable_values(api, body):
    """TC-INV-001 | Login with null, empty or wrongly structured values
    Pre: Juice Shop running
    Data: empty object, nulls, empty strings, spaces, array, object
    Steps: POST /rest/user/login
    Expected: a 4xx status, no token, server still answers
    """
    response = api.post("/rest/user/login", json=body)
    assert 400 <= response.status_code < 500, response.status_code
    assert '"token"' not in response.text
    assert still_alive(api)


@pytest.mark.finding
@pytest.mark.parametrize("password", [case(12345, id="number"), case(["a"], id="array"),
                                      case({"a": 1}, id="object")])
def test_login_wrong_password_type_is_client_error(api, password):
    """TC-INV-002 | Login with a password of the wrong type
    Pre: Juice Shop running
    Data: number, array, object
    Steps: POST /rest/user/login
    Expected: 4xx, not a server error.
    Basis: invalid client input is a client error.
    """
    response = api.post("/rest/user/login", json={"email": "a@example.test", "password": password})
    assert 400 <= response.status_code < 500, response.status_code


@pytest.mark.finding
@pytest.mark.parametrize("override", [
    case({"email": None}, id="email-null"),
    case({"email": 12345}, id="email-number"),
    case({"password": None, "passwordRepeat": None}, id="password-null"),
])
def test_registration_wrong_type_is_client_error(api, override):
    """TC-INV-003 | Registration with null or numeric values
    Pre: Juice Shop running
    Data: null e-mail, numeric e-mail, null password
    Steps: POST /api/Users
    Expected: 4xx, not a server error.
    Basis: invalid client input is a client error.
    """
    password = data_factory.strong_password()
    body = {"email": data_factory.unique_email(), "password": password, "passwordRepeat": password}
    body.update(override)
    response = api.post("/api/Users", json=body)
    assert 400 <= response.status_code < 500, response.status_code


@pytest.mark.finding
def test_registration_requires_credentials(api):
    """TC-INV-004 | Registration without e-mail and password fields
    Pre: Juice Shop running
    Data: {}
    Steps: POST /api/Users
    Expected: 4xx and no account is created.
    Basis: an account without credentials is meaningless; the form requires both.
    """
    response = api.post("/api/Users", json={})
    assert 400 <= response.status_code < 500, response.status_code


@pytest.mark.parametrize("content_type", ["text/plain", "application/xml"])
def test_login_with_wrong_content_type(api, customer, content_type):
    """TC-INV-005 | Correct credentials sent with the wrong content type
    Pre: customer exists
    Data: JSON text labelled text/plain or application/xml
    Steps: POST /rest/user/login
    Expected: no session is created; 4xx
    """
    import json

    body = json.dumps({"email": customer.email, "password": customer.password})
    response = api.post("/rest/user/login", data=body, headers={"Content-Type": content_type})
    assert 400 <= response.status_code < 500
    assert '"token"' not in response.text


def test_oversized_request_body_is_refused(api, customer):
    """TC-INV-006 | Request body far above the parser limit
    Pre: logged-in customer
    Data: about 300 KB of JSON
    Steps: POST /api/Addresss
    Expected: 4xx (normally 413) and the server still answers
    """
    response = api.post("/api/Addresss", customer.token,
                        json=data_factory.address(fullName="x" * 300_000))
    assert 400 <= response.status_code < 500, response.status_code
    assert still_alive(api)


@pytest.mark.finding
def test_address_requires_mandatory_fields(api, customer):
    """TC-INV-007 | Address with no fields
    Pre: logged-in customer
    Data: {}
    Steps: POST /api/Addresss
    Expected: 400.
    Basis: the address form marks name, mobile, ZIP, address, city and country as required.
    """
    assert api.post("/api/Addresss", customer.token, json={}).status_code == 400


@pytest.mark.parametrize("override", [
    case({"cardNum": "not-a-number"}, id="card-text"),
    case({"expMonth": "June"}, id="month-text"),
    case({"expYear": None, "expMonth": 99}, id="month-out-of-range-null-year"),
])
def test_card_refuses_wrong_types(api, customer, override):
    """TC-INV-008 | Payment card with wrong data types
    Pre: logged-in customer
    Data: text instead of numbers; impossible month
    Steps: POST /api/Cards
    Expected: 400
    """
    assert api.post("/api/Cards", customer.token, json=data_factory.card(**override)).status_code == 400


@pytest.mark.finding
@pytest.mark.parametrize("body", [
    case({"quantity": 1}, id="missing-product"),
    case({"ProductId": "abc", "quantity": 1}, id="product-text"),
    case({"ProductId": 999999, "quantity": 1}, id="product-unknown"),
])
def test_basket_bad_product_is_client_error(api, customer, body):
    """TC-INV-009 | Basket request with a missing, non-numeric or unknown product
    Pre: logged-in customer
    Data: three bad product references
    Steps: POST /api/BasketItems
    Expected: 4xx, nothing stored.
    Basis: invalid client input is a client error.
    """
    response = api.post("/api/BasketItems", customer.token,
                        json={"BasketId": str(customer.basket_id), **body})
    assert basket_lines(api, customer) == {}
    assert 400 <= response.status_code < 500, response.status_code


@pytest.mark.finding
def test_basket_null_quantity_is_refused(api, customer):
    """TC-INV-010 | Basket request with a null quantity
    Pre: logged-in customer
    Data: quantity null
    Steps: POST /api/BasketItems
    Expected: 4xx, nothing stored.
    Basis: a basket line needs a number of units.
    """
    product = unlimited_product(api)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], None)
    assert 400 <= response.status_code < 500, response.status_code
    assert basket_lines(api, customer) == {}


@pytest.mark.parametrize("path", ["/api/Products/abc", "/api/Products/-1", "/api/Products/999999999999"])
def test_bad_resource_identifier(api, path):
    """TC-INV-011 | Impossible resource identifiers
    Pre: Juice Shop running
    Data: text, negative and huge identifiers
    Steps: GET
    Expected: 4xx and the server still answers
    """
    response = api.get(path)
    assert 400 <= response.status_code < 500, response.status_code
    assert still_alive(api)


@pytest.mark.parametrize("query", [
    case("", id="no-parameter"),
    case("?q=%00", id="null-byte"),
    case("?q=a&q=b", id="repeated-parameter"),
    case("?q=%F0%9F%98%80", id="emoji"),
])
def test_search_odd_queries_do_not_break_the_server(api, query):
    """TC-INV-012 | Unusual query strings
    Pre: Juice Shop running
    Data: missing, null byte, repeated parameter, emoji
    Steps: GET /rest/products/search
    Expected: no server crash; a response arrives and the next request succeeds
    """
    response = api.get("/rest/products/search" + query)
    assert response.status_code < 600
    assert still_alive(api)


def test_unicode_comment_is_preserved(api):
    """TC-INV-013 | Non-ASCII text survives storage
    Pre: Juice Shop running
    Data: accented, Chinese, Bangla and emoji characters
    Steps: POST feedback
    Expected: 201 and the stored comment is identical
    """
    comment = "Unicode ñ é 漢字 বাংলা 😀"
    response = api.feedback(comment, 4)
    assert response.status_code == 201
    assert response.json()["data"]["comment"] == comment


@pytest.mark.finding
def test_email_uniqueness_ignores_letter_case(api, customer):
    """TC-INV-014 | Duplicate account that differs only in letter case
    Pre: customer exists
    Data: the same address in upper case
    Steps: POST /api/Users
    Expected: refused (400).
    Basis: users treat e-mail addresses as case-insensitive; two accounts invite confusion.
    """
    response = api.register(customer.email.upper(), data_factory.strong_password())
    assert response.status_code == 400
