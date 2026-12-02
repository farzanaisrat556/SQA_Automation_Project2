"""Sanity tests: a narrow, quick check of ONE area after a change to that area.

Run one area:   python -m pytest tests/sanity -k auth     (or: search, basket, checkout)
"""
import pytest

from framework.accounts import add_address_and_card, basket_lines, unlimited_product

pytestmark = pytest.mark.sanity


def test_auth_wrong_then_right_password(api, customer):
    """TC-SAN-001 | Auth area
    Pre: customer exists
    Data: wrong and right password
    Steps: log in twice
    Expected: 401 then 200
    """
    assert api.login(customer.email, "wrong").status_code == 401
    assert api.login(customer.email, customer.password).status_code == 200


def test_search_filters_results(api):
    """TC-SAN-002 | Search area
    Pre: seeded catalogue
    Data: "apple"
    Steps: search and compare with the full list
    Expected: a non-empty subset in which every item mentions the term
    """
    everything = api.search("").json()["data"]
    hits = api.search("apple").json()["data"]
    assert 0 < len(hits) < len(everything)
    assert all("apple" in (p["name"] + p["description"]).lower() for p in hits)


def test_basket_add_and_remove(api, customer):
    """TC-SAN-003 | Basket area
    Pre: logged-in customer
    Data: one product
    Steps: add, remove
    Expected: item appears then disappears
    """
    product = unlimited_product(api)
    item = api.add_to_basket(customer.token, customer.basket_id, product["id"]).json()["data"]
    assert basket_lines(api, customer) == {product["id"]: 1}
    api.delete(f"/api/BasketItems/{item['id']}", customer.token).raise_for_status()
    assert basket_lines(api, customer) == {}


def test_checkout_returns_confirmation(api, customer):
    """TC-SAN-004 | Checkout area
    Pre: logged-in customer
    Data: one product, address, card
    Steps: add, checkout
    Expected: order confirmation id
    """
    product = unlimited_product(api)
    address_id, card_id = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"]).raise_for_status()
    response = api.checkout(customer.token, customer.basket_id, address_id, card_id)
    assert response.status_code == 200 and response.json()["orderConfirmation"]
