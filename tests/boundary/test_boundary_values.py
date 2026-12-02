"""Boundary Value Analysis against limits found in the Juice Shop v20.3.0 source.

Rule sources
  address: models/address.ts    mobileNum 1000000..9999999999, zipCode 1..8, streetAddress 1..160
  card:    models/card.ts       cardNum 1000000000000000..9999999999999998, month 1..12, year 2080..2099
  basket:  routes/basketItems.ts quantity <= stock and <= limitPerUser
  feedback comment 160:         frontend contact form (maxlength=160)
  password 5..40:               frontend registration form
  search 200:                   routes/search.ts
"""
import pytest

from framework import data_factory
from framework.accounts import basket_lines, pick_product, unlimited_product

pytestmark = pytest.mark.regression


def case(value, valid, label):
    return pytest.param(value, valid, id=label)


def assert_accept_or_reject(response, valid):
    if valid:
        assert response.status_code == 201, f"valid boundary refused: {response.status_code} {response.text[:200]}"
    else:
        assert response.status_code == 400, f"invalid boundary not refused with 400: {response.status_code}"


@pytest.mark.parametrize("value,valid", [
    case(999999, False, "min-1"), case(1000000, True, "min"), case(1000001, True, "min+1"),
    case(9999999998, True, "max-1"), case(9999999999, True, "max"), case(10000000000, False, "max+1"),
    case(0, False, "zero"), case(-1, False, "negative"),
])
def test_address_mobile_number(api, customer, value, valid):
    """TC-BVA-001 | Mobile number range
    Pre: logged-in customer
    Data: 999999, 1000000, 1000001, 9999999998, 9999999999, 10000000000, 0, -1
    Steps: POST /api/Addresss
    Expected: 201 inside 1000000..9999999999, otherwise 400
    """
    response = api.post("/api/Addresss", customer.token, json=data_factory.address(mobileNum=value))
    assert_accept_or_reject(response, valid)


@pytest.mark.parametrize("length,valid", [
    case(0, False, "len0"), case(1, True, "len1"), case(2, True, "len2"),
    case(7, True, "len7"), case(8, True, "len8"), case(9, False, "len9"),
])
def test_address_zip_length(api, customer, length, valid):
    """TC-BVA-002 | ZIP code length 1..8
    Pre: logged-in customer
    Data: lengths 0,1,2,7,8,9
    Steps: POST /api/Addresss
    Expected: 201 for 1..8, otherwise 400
    """
    response = api.post("/api/Addresss", customer.token, json=data_factory.address(zipCode="1" * length))
    assert_accept_or_reject(response, valid)


@pytest.mark.parametrize("length,valid", [
    case(0, False, "len0"), case(1, True, "len1"), case(159, True, "len159"),
    case(160, True, "len160"), case(161, False, "len161"),
])
def test_address_street_length(api, customer, length, valid):
    """TC-BVA-003 | Street address length 1..160
    Pre: logged-in customer
    Data: lengths 0,1,159,160,161
    Steps: POST /api/Addresss
    Expected: 201 for 1..160, otherwise 400
    """
    response = api.post("/api/Addresss", customer.token, json=data_factory.address(streetAddress="a" * length))
    assert_accept_or_reject(response, valid)


@pytest.mark.parametrize("value,valid", [
    case(0, False, "min-1"), case(1, True, "min"), case(2, True, "min+1"),
    case(11, True, "max-1"), case(12, True, "max"), case(13, False, "max+1"),
])
def test_card_expiry_month(api, customer, value, valid):
    """TC-BVA-004 | Card expiry month 1..12
    Pre: logged-in customer
    Data: 0,1,2,11,12,13
    Steps: POST /api/Cards
    Expected: 201 for 1..12, otherwise 400
    """
    assert_accept_or_reject(api.post("/api/Cards", customer.token, json=data_factory.card(expMonth=value)), valid)


@pytest.mark.parametrize("value,valid", [
    case(2079, False, "min-1"), case(2080, True, "min"), case(2081, True, "min+1"),
    case(2098, True, "max-1"), case(2099, True, "max"), case(2100, False, "max+1"),
])
def test_card_expiry_year(api, customer, value, valid):
    """TC-BVA-005 | Card expiry year 2080..2099
    Pre: logged-in customer
    Data: 2079,2080,2081,2098,2099,2100
    Steps: POST /api/Cards
    Expected: 201 for 2080..2099, otherwise 400
    """
    assert_accept_or_reject(api.post("/api/Cards", customer.token, json=data_factory.card(expYear=value)), valid)


@pytest.mark.parametrize("value,valid", [
    case(999999999999999, False, "min-1"), case(1000000000000000, True, "min"),
    case(1000000000000001, True, "min+1"), case(9999999999999998, True, "max"),
    case(10000000000000000, False, "above-max"),
])
def test_card_number(api, customer, value, valid):
    """TC-BVA-006 | Card number range (16 digits)
    Pre: logged-in customer
    Data: 15 digits, lowest, lowest+1, highest, 17 digits
    Steps: POST /api/Cards
    Expected: 201 inside the model range, otherwise 400
    """
    assert_accept_or_reject(api.post("/api/Cards", customer.token, json=data_factory.card(cardNum=value)), valid)


@pytest.mark.parametrize("offset,valid", [case(-1, True, "limit-1"), case(0, True, "limit"),
                                          case(1, False, "limit+1")])
def test_basket_per_user_limit(api, customer, offset, valid):
    """TC-BVA-007 | Per-user purchase limit
    Pre: a product with limitPerUser L>=2 and enough stock
    Data: L-1, L, L+1
    Steps: add to basket
    Expected: accepted up to L; 400 above L
    """
    product = pick_product(api, lambda p: p["limit"] and p["limit"] >= 2 and p["quantity"] > p["limit"],
                           "limited (limit >= 2) with spare stock")
    quantity = product["limit"] + offset
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], quantity)
    assert response.status_code == (200 if valid else 400)
    assert basket_lines(api, customer) == ({product["id"]: quantity} if valid else {})


@pytest.mark.parametrize("offset,valid", [case(-1, True, "stock-1"), case(0, True, "stock"),
                                          case(1, False, "stock+1")])
def test_basket_stock_limit(api, customer, offset, valid):
    """TC-BVA-008 | Stock boundary
    Pre: a product without per-user limit
    Data: stock-1, stock, stock+1
    Steps: add to basket
    Expected: accepted up to stock; 400 above it
    """
    product = unlimited_product(api, minimum_stock=2)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], product["quantity"] + offset)
    assert response.status_code == (200 if valid else 400)


def test_basket_out_of_stock_product(api, customer):
    """TC-BVA-009 | Zero stock
    Pre: a product with stock 0
    Data: quantity 1
    Steps: add to basket
    Expected: 400 out of stock
    """
    product = pick_product(api, lambda p: p["quantity"] == 0, "out of stock")
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], 1)
    assert response.status_code == 400
    assert "out of stock" in response.text.lower()


@pytest.mark.finding
@pytest.mark.parametrize("quantity", [0, -1])
def test_basket_non_positive_quantity_on_add(api, customer, quantity):
    """TC-BVA-010 | Lower boundary of quantity when adding
    Pre: logged-in customer
    Data: 0 and -1
    Steps: add to basket
    Expected: 400 and nothing stored.
    Basis: a basket line needs at least one unit.
    """
    product = unlimited_product(api)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], quantity)
    assert response.status_code == 400, f"quantity {quantity} got {response.status_code}"


@pytest.mark.finding
@pytest.mark.parametrize("quantity", [0, -1])
def test_basket_non_positive_quantity_on_update(api, customer, quantity):
    """TC-BVA-011 | Lower boundary of quantity when updating
    Pre: basket item with quantity 1
    Data: 0 and -1
    Steps: PUT quantity
    Expected: 400 and quantity stays 1.
    Basis: a basket line needs at least one unit.
    """
    product = unlimited_product(api)
    item = api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).json()["data"]
    response = api.put(f"/api/BasketItems/{item['id']}", customer.token, json={"quantity": quantity})
    assert response.status_code == 400
    assert basket_lines(api, customer) == {product["id"]: 1}


@pytest.mark.parametrize("rating", [1, 2, 4, 5])
def test_feedback_rating_inside_range(api, rating):
    """TC-BVA-012 | Valid star ratings
    Pre: Juice Shop running
    Data: 1,2,4,5 (the UI slider allows 1..5)
    Steps: POST feedback
    Expected: 201
    """
    assert api.feedback(f"SQA rating {rating}", rating).status_code == 201


@pytest.mark.finding
@pytest.mark.parametrize("rating", [0, 6, -1])
def test_feedback_rating_outside_range(api, rating):
    """TC-BVA-013 | Ratings outside 1..5
    Pre: Juice Shop running
    Data: 0, 6, -1
    Steps: POST feedback
    Expected: 400.
    Basis: the UI limits ratings to 1..5; the server should enforce the same rule.
    """
    assert api.feedback(f"SQA rating {rating}", rating).status_code == 400


@pytest.mark.parametrize("length", [1, 159, 160])
def test_feedback_comment_inside_limit(api, length):
    """TC-BVA-014 | Comment lengths up to the UI limit
    Pre: Juice Shop running
    Data: 1,159,160 characters
    Steps: POST feedback
    Expected: 201 and stored length unchanged
    """
    response = api.feedback("c" * length, 3)
    assert response.status_code == 201
    assert len(response.json()["data"]["comment"]) == length


@pytest.mark.finding
def test_feedback_comment_over_limit(api):
    """TC-BVA-015 | Comment longer than the UI limit
    Pre: Juice Shop running
    Data: 161 characters
    Steps: POST feedback directly to the API
    Expected: 400.
    Basis: server-side validation should match the 160 character UI limit.
    """
    assert api.feedback("c" * 161, 3).status_code == 400


@pytest.mark.parametrize("length", [5, 6, 39, 40])
def test_password_length_inside_rule(api, length):
    """TC-BVA-016 | Password lengths allowed by the UI rule
    Pre: Juice Shop running
    Data: 5,6,39,40 characters
    Steps: register and log in
    Expected: 201 then 200
    """
    email, password = data_factory.unique_email(), ("Aa1!" * 11)[:length]
    assert api.register(email, password).status_code == 201
    assert api.login(email, password).status_code == 200


@pytest.mark.finding
@pytest.mark.parametrize("length", [1, 4, 41])
def test_password_length_outside_rule(api, length):
    """TC-BVA-017 | Password lengths outside the UI rule
    Pre: Juice Shop running
    Data: 1,4,41 characters
    Steps: register directly through the API
    Expected: 400.
    Basis: the registration form states 5-40 characters.
    """
    response = api.register(data_factory.unique_email(), ("Aa1!" * 11)[:length])
    assert response.status_code == 400


@pytest.mark.parametrize("length", [0, 1, 199, 200, 201, 1000])
def test_search_term_length(api, length):
    """TC-BVA-018 | Search term around the 200 character cut-off
    Pre: Juice Shop running
    Data: lengths 0,1,199,200,201,1000
    Steps: search
    Expected: 200 with a list (the server truncates, it must not fail)
    """
    response = api.search("q" * length)
    assert response.status_code == 200
    assert isinstance(response.json()["data"], list)
