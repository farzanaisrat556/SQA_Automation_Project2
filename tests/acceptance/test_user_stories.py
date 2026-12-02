"""Acceptance tests written from the shopper's point of view (Given / When / Then).

These stories are OUR assumptions for coursework; there is no real customer sign-off.
"""

from framework import data_factory
from framework.accounts import add_address_and_card, basket_lines, unlimited_product


def test_story_new_shopper_can_buy(api):
    """TC-ACC-001 | As a new shopper I can create an account and buy a product
    Pre: Juice Shop running
    Data: new account, one product
    Steps: register; log in; find product by search; add; checkout; open history
    Expected: the order appears in my history with the product I chose
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    assert api.register(email, password).status_code == 201
    auth = api.login(email, password).json()["authentication"]
    product = unlimited_product(api)
    assert product["id"] in {p["id"] for p in api.search(product["name"]).json()["data"]}
    api.add_to_basket(auth["token"], auth["bid"], product["id"]).raise_for_status()
    address = api.post("/api/Addresss", auth["token"], json=data_factory.address()).json()["data"]
    card = api.post("/api/Cards", auth["token"], json=data_factory.card()).json()["data"]
    confirmation = api.checkout(auth["token"], auth["bid"], address["id"], card["id"]).json()["orderConfirmation"]
    history = api.get("/rest/order-history", auth["token"]).json()["data"]
    order = next(o for o in history if o["orderId"] == confirmation)
    assert [line["name"] for line in order["products"]] == [product["name"]]


def test_story_shopper_can_correct_the_basket(api, customer):
    """TC-ACC-002 | As a shopper I can change my mind before paying
    Pre: logged-in customer
    Data: one product
    Steps: add 3; reduce to 1; remove
    Expected: the basket always shows my latest choice
    """
    product = unlimited_product(api)
    item = api.add_to_basket(customer.token, customer.basket_id, product["id"], 3).json()["data"]
    api.put(f"/api/BasketItems/{item['id']}", customer.token, json={"quantity": 1}).raise_for_status()
    assert basket_lines(api, customer) == {product["id"]: 1}
    api.delete(f"/api/BasketItems/{item['id']}", customer.token).raise_for_status()
    assert basket_lines(api, customer) == {}


def test_story_shopper_cannot_pay_without_funds(api, customer):
    """TC-ACC-003 | As a shopper I am not charged when my wallet is too low
    Pre: new customer with empty wallet
    Data: wallet payment
    Steps: add product; pay by wallet
    Expected: payment refused and the basket kept
    """
    product = unlimited_product(api)
    address_id, _ = add_address_and_card(api, customer)
    api.add_to_basket(customer.token, customer.basket_id, product["id"]).raise_for_status()
    response = api.checkout(customer.token, customer.basket_id, address_id, "wallet")
    assert response.status_code >= 400
    assert basket_lines(api, customer) == {product["id"]: 1}


def test_story_visitor_can_leave_feedback(api):
    """TC-ACC-004 | As a visitor I can tell the shop what I think
    Pre: Juice Shop running
    Data: comment, 4 stars
    Steps: solve CAPTCHA and submit
    Expected: feedback accepted
    """
    assert api.feedback("The checkout was clear and quick.", 4).status_code == 201
