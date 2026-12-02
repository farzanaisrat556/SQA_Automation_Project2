"""Integration tests: do connected Juice Shop components agree with each other?

Components involved are named in each test. (API tests check one endpoint's behaviour;
these check data flowing between components.)
"""
import uuid

import pytest

from framework import data_factory
from framework.accounts import add_address_and_card, basket_lines, catalogue, unlimited_product

pytestmark = pytest.mark.regression


def free_delivery_id(api):
    return next(m["id"] for m in api.get("/api/Deliverys").json()["data"] if m["price"] == 0)


def stock_of(api, product_id):
    return next(p["quantity"] for p in catalogue(api) if p["id"] == product_id)


@pytest.mark.positive
def test_registration_creates_account_basket_and_wallet(api, customer):
    """TC-INT-001 | Registration -> authentication -> basket -> wallet
    Pre: Juice Shop running
    Data: new customer
    Steps: register, log in, read basket and wallet
    Expected: basket belongs to the user and is empty; wallet exists with 0
    """
    basket = api.basket(customer.basket_id, customer.token).json()["data"]
    assert basket["UserId"] == customer.user_id and basket["Products"] == []
    assert api.get("/rest/wallet/balance", customer.token).json()["data"] == 0


@pytest.mark.positive
def test_basket_totals_follow_catalogue_prices(api, customer):
    """TC-INT-002 | Catalogue -> basket -> total
    Pre: logged-in customer
    Data: two products, quantities 2 and 3
    Steps: add both; read basket; compute total
    Expected: basket prices equal catalogue prices and the total equals the manual calculation
    """
    products = [p for p in catalogue(api) if p["limit"] is None and p["quantity"] >= 10][:2]
    assert len(products) == 2, "Precondition: two unlimited products in stock"
    for product, quantity in zip(products, (2, 3)):
        assert api.add_to_basket(customer.token, customer.basket_id, product["id"], quantity).status_code == 200
    lines = api.basket(customer.basket_id, customer.token).json()["data"]["Products"]
    total = sum(line["price"] * line["BasketItem"]["quantity"] for line in lines)
    assert total == pytest.approx(products[0]["price"] * 2 + products[1]["price"] * 3)


@pytest.mark.positive
def test_checkout_updates_stock_basket_history_and_tracking(api, customer):
    """TC-INT-003 | Basket -> order -> stock -> order history -> tracking -> wallet
    Pre: logged-in customer
    Data: 2 units of one product, own address and card, standard delivery
    Steps: record stock; add item; checkout; re-read all components
    Expected: confirmation id; basket empty; stock reduced by 2; order in history and trackable
    with the right total; wallet gains the bonus points
    """
    product = unlimited_product(api)
    address_id, card_id = add_address_and_card(api, customer)
    before = stock_of(api, product["id"])
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 2).raise_for_status()
    response = api.checkout(customer.token, customer.basket_id, address_id, card_id, free_delivery_id(api))
    assert response.status_code == 200
    order_id = response.json()["orderConfirmation"]

    assert basket_lines(api, customer) == {}
    assert stock_of(api, product["id"]) == before - 2
    history = api.get("/rest/order-history", customer.token).json()["data"]
    order = next(o for o in history if o["orderId"] == order_id)
    assert order["totalPrice"] == pytest.approx(product["price"] * 2)  # free delivery method chosen
    assert order["bonus"] == round_half_up(product["price"] / 10) * 2
    tracked = api.get(f"/rest/track-order/{order_id}").json()["data"][0]
    assert tracked["orderId"] == order_id
    assert api.get("/rest/wallet/balance", customer.token).json()["data"] == pytest.approx(order["bonus"])


def round_half_up(value: float) -> int:
    """Same rounding as JavaScript Math.round for positive numbers."""
    return int(value + 0.5)


@pytest.mark.positive
def test_coupon_reduces_order_total(api, customer):
    """TC-INT-004 | Coupon -> checkout calculation
    Pre: logged-in customer
    Data: 20 percent coupon, 2 units
    Steps: add item; apply coupon; checkout; read order
    Expected: total = items minus 20 percent; discount recorded
    """
    product = unlimited_product(api)
    address_id, card_id = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 2).raise_for_status()
    code = data_factory.coupon_path(data_factory.coupon(20))
    api.put(f"/rest/basket/{customer.basket_id}/coupon/{code}", customer.token).raise_for_status()
    order_id = api.checkout(customer.token, customer.basket_id, address_id, card_id,
                            free_delivery_id(api)).json()["orderConfirmation"]
    order = next(o for o in api.get("/rest/order-history", customer.token).json()["data"]
                 if o["orderId"] == order_id)
    items = product["price"] * 2
    discount = round(items * 0.20, 2)
    assert float(order["promotionalAmount"]) == pytest.approx(discount, abs=0.01)
    assert order["totalPrice"] == pytest.approx(items - discount, abs=0.01)


@pytest.mark.positive
def test_delivery_price_added_to_total(api, customer):
    """TC-INT-005 | Delivery method -> order total
    Pre: logged-in customer
    Data: delivery method 1
    Steps: read its price; place order
    Expected: order total = item price + delivery price
    """
    product = unlimited_product(api)
    price = api.get("/api/Deliverys/1", customer.token).json()["data"]["price"]
    address_id, card_id = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).raise_for_status()
    order_id = api.checkout(customer.token, customer.basket_id, address_id, card_id, 1).json()["orderConfirmation"]
    order = next(o for o in api.get("/rest/order-history", customer.token).json()["data"]
                 if o["orderId"] == order_id)
    assert order["deliveryPrice"] == pytest.approx(price)
    assert order["totalPrice"] == pytest.approx(product["price"] + price)


@pytest.mark.negative
def test_wallet_payment_without_funds_keeps_state(api, customer):
    """TC-INT-006 | Failed payment -> basket and history unchanged
    Pre: new customer with empty wallet
    Data: paymentId "wallet"
    Steps: add item; checkout with wallet
    Expected: checkout fails; basket still holds the item; no order in history
    """
    product = unlimited_product(api)
    address_id, _ = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).raise_for_status()
    response = api.checkout(customer.token, customer.basket_id, address_id, "wallet")
    assert response.status_code >= 400
    assert basket_lines(api, customer) == {product["id"]: 1}
    assert api.get("/rest/order-history", customer.token).json()["data"] == []


@pytest.mark.negative
@pytest.mark.finding
def test_failed_payment_keeps_stock(api, customer):
    """TC-INT-007 | Failed payment must not consume stock
    Pre: new customer with empty wallet
    Data: 1 unit
    Steps: record stock; fail a wallet checkout; re-read stock
    Expected: stock unchanged.
    Basis: atomic order processing. routes/order.ts reduces stock before checking the wallet.
    """
    product = unlimited_product(api)
    address_id, _ = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"], 1).raise_for_status()
    before = stock_of(api, product["id"])
    assert api.checkout(customer.token, customer.basket_id, address_id, "wallet").status_code >= 400
    assert stock_of(api, product["id"]) == before


@pytest.mark.negative
def test_rejected_basket_item_is_not_stored(api, customer):
    """TC-INT-008 | Quantity rule -> persistence
    Pre: logged-in customer
    Data: quantity above stock
    Steps: add; read basket
    Expected: 400 and nothing stored
    """
    product = unlimited_product(api)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], product["quantity"] + 1000)
    assert response.status_code == 400
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
def test_feedback_is_linked_to_logged_in_user(api, customer):
    """TC-INT-009 | Authentication -> feedback -> list
    Pre: logged-in customer
    Data: unique comment with own UserId
    Steps: post feedback; list feedback
    Expected: stored entry carries the customer's UserId
    """
    comment = f"SQA linked {uuid.uuid4().hex}"
    api.feedback(comment, 5, customer.token, UserId=customer.user_id).raise_for_status()
    entry = next(f for f in api.get("/api/Feedbacks").json()["data"] if f["comment"] == comment)
    assert entry["UserId"] == customer.user_id


@pytest.mark.positive
def test_password_change_takes_effect_on_login(api, customer):
    """TC-INT-010 | Account update -> authentication
    Pre: logged-in customer
    Data: new password
    Steps: change password; log in again; open the basket with the new token
    Expected: same basket id and access with the new session
    """
    new = data_factory.strong_password()
    api.get("/rest/user/change-password", customer.token,
            params={"current": customer.password, "new": new, "repeat": new}).raise_for_status()
    auth = api.login(customer.email, new).json()["authentication"]
    assert auth["bid"] == customer.basket_id
    assert api.basket(auth["bid"], auth["token"]).status_code == 200


@pytest.mark.negative
@pytest.mark.finding
def test_rejected_registration_is_not_persisted(api, customer):
    """TC-INT-011 | Validation error -> database state
    Pre: logged-in customer (to list users)
    Data: registration with an empty e-mail
    Steps: submit; list users through GET /api/Users
    Expected: 400 and no account with an empty e-mail.
    Basis: rejected input must not be stored. server.ts sends 400 but still calls next().
    """
    assert api.register("", "Abcdef1!x").status_code == 400
    users = api.get("/api/Users", customer.token)
    assert users.status_code == 200, "Precondition: user list needed to inspect persisted state"
    assert all(u["email"] != "" for u in users.json()["data"])
