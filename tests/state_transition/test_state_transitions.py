"""State Transition Testing. Diagrams are in documentation/TestDesignTechniques.md."""
import uuid

import pytest

from framework import data_factory
from framework.accounts import add_address_and_card, basket_lines, unlimited_product

pytestmark = pytest.mark.regression


def test_authentication_states(api, customer):
    """TC-ST-001 | Anonymous -> failed login -> authenticated -> anonymous
    Pre: customer exists
    Data: wrong then right password
    Steps: access basket in each state
    Expected: 401 when anonymous or after failed login; 200 with the token
    """
    path = f"/rest/basket/{customer.basket_id}"
    assert api.get(path).status_code == 401
    failed = api.login(customer.email, "wrong")
    assert failed.status_code == 401 and "authentication" not in failed.text
    token = api.login(customer.email, customer.password).json()["authentication"]["token"]
    assert api.get(path, token).status_code == 200
    assert api.get(path).status_code == 401  # a later request without the token is anonymous again


def test_password_states(api, customer):
    """TC-ST-002 | Old password valid -> changed -> only new password valid
    Pre: customer exists
    Data: new password
    Steps: login old; change; login old and new; try to change with the old password
    Expected: transitions as named; the old password cannot be used as "current" after re-login
    """
    new = data_factory.strong_password()
    assert api.login(customer.email, customer.password).status_code == 200
    api.get("/rest/user/change-password", customer.token,
            params={"current": customer.password, "new": new, "repeat": new}).raise_for_status()
    assert api.login(customer.email, customer.password).status_code == 401
    token = api.login(customer.email, new).json()["authentication"]["token"]
    again = api.get("/rest/user/change-password", token,
                    params={"current": customer.password, "new": "Another1!x", "repeat": "Another1!x"})
    assert again.status_code == 401


def test_basket_states(api, customer):
    """TC-ST-003 | Empty -> has item -> updated -> removed -> empty
    Pre: logged-in customer
    Data: one product
    Steps: add, update, delete
    Expected: basket content matches each state
    """
    product = unlimited_product(api)
    assert basket_lines(api, customer) == {}
    item_id = api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).json()["data"]["id"]
    assert basket_lines(api, customer) == {product["id"]: 1}
    api.put(f"/api/BasketItems/{item_id}", customer.token, json={"quantity": 3}).raise_for_status()
    assert basket_lines(api, customer) == {product["id"]: 3}
    api.delete(f"/api/BasketItems/{item_id}", customer.token).raise_for_status()
    assert basket_lines(api, customer) == {}


@pytest.mark.negative
def test_removed_item_cannot_be_updated(api, customer):
    """TC-ST-004 | Invalid transition: removed -> updated
    Pre: item added then deleted
    Data: quantity 2
    Steps: PUT the deleted item
    Expected: error status; basket stays empty
    """
    product = unlimited_product(api)
    item_id = api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).json()["data"]["id"]
    api.delete(f"/api/BasketItems/{item_id}", customer.token).raise_for_status()
    assert api.put(f"/api/BasketItems/{item_id}", customer.token, json={"quantity": 2}).status_code >= 400
    assert basket_lines(api, customer) == {}


def test_ordered_basket_can_be_reused(api, customer):
    """TC-ST-005 | Filled -> ordered -> empty -> filled again
    Pre: logged-in customer with address and card
    Data: same product twice
    Steps: add, checkout, add again
    Expected: basket empties after the order and accepts new items
    """
    product = unlimited_product(api)
    address_id, card_id = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).raise_for_status()
    api.checkout(customer.token, customer.basket_id, address_id, card_id).raise_for_status()
    assert basket_lines(api, customer) == {}
    assert api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).status_code == 200


@pytest.mark.negative
@pytest.mark.finding
def test_empty_basket_cannot_be_ordered(api, customer):
    """TC-ST-006 | Invalid transition: empty -> ordered
    Pre: logged-in customer, empty basket
    Data: valid address and card
    Steps: checkout
    Expected: rejected with a 4xx status.
    Basis: the UI disables Checkout for an empty basket; the server should refuse it too.
    """
    address_id, card_id = add_address_and_card(api, customer)
    response = api.checkout(customer.token, customer.basket_id, address_id, card_id)
    assert 400 <= response.status_code < 500


def test_review_like_states(api, customer):
    """TC-ST-007 | Review: not liked -> liked -> second like refused
    Pre: logged-in customer
    Data: new review on product 1
    Steps: like twice
    Expected: first 200 and count 1; second 403 and count stays 1
    """
    message = f"SQA like {uuid.uuid4().hex}"
    api.put("/rest/products/1/reviews", customer.token,
            json={"message": message, "author": customer.email}).raise_for_status()

    def review():
        return next(r for r in api.get("/rest/products/1/reviews").json()["data"] if r["message"] == message)

    review_id = review()["_id"]
    assert review()["likesCount"] == 0
    assert api.post("/rest/products/reviews", customer.token, json={"id": review_id}).status_code == 200
    assert review()["likesCount"] == 1
    assert api.post("/rest/products/reviews", customer.token, json={"id": review_id}).status_code == 403
    assert review()["likesCount"] == 1
