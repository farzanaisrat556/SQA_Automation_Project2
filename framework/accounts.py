"""Creation of disposable customer accounts and lookup of catalogue data."""
from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from framework import data_factory
from framework.api_client import JuiceShopClient


@dataclass
class Customer:
    email: str
    user_id: int
    basket_id: int
    password: str = field(repr=False)
    token: str = field(repr=False)


def register_customer(client: JuiceShopClient) -> Customer:
    """Register and log in a fresh customer. Raises (so the test is 'blocked') if that is impossible."""
    email, password = data_factory.unique_email(), data_factory.strong_password()
    created = client.register(email, password)
    assert created.status_code == 201, f"Precondition failed: registration returned {created.status_code}"
    logged_in = client.login(email, password)
    assert logged_in.status_code == 200, f"Precondition failed: login returned {logged_in.status_code}"
    auth = logged_in.json()["authentication"]
    return Customer(email=email, password=password, user_id=created.json()["data"]["id"],
                    basket_id=auth["bid"], token=auth["token"])


def catalogue(client: JuiceShopClient) -> list[dict]:
    """Visible products joined with their stock level and per-user limit."""
    products = client.get("/api/Products").json()["data"]
    stock = {row["ProductId"]: row for row in client.get("/api/Quantitys").json()["data"]}
    return [
        {"id": p["id"], "name": p["name"], "price": p["price"],
         "quantity": stock[p["id"]]["quantity"], "limit": stock[p["id"]]["limitPerUser"]}
        for p in products if p["id"] in stock
    ]


def pick_product(client: JuiceShopClient, predicate, description: str) -> dict:
    for product in catalogue(client):
        if predicate(product):
            return product
    pytest.skip(f"BLOCKED: no product in the current database is {description}; restart Juice Shop to reset stock")


def unlimited_product(client: JuiceShopClient, minimum_stock: int = 10) -> dict:
    return pick_product(client, lambda p: p["limit"] is None and p["quantity"] >= minimum_stock,
                        f"unlimited with at least {minimum_stock} in stock")


def basket_lines(client: JuiceShopClient, customer: Customer) -> dict[int, int]:
    """Return {product_id: quantity} for the customer's basket."""
    data = client.basket(customer.basket_id, customer.token).json()["data"]
    return {p["id"]: p["BasketItem"]["quantity"] for p in data["Products"]}


def add_address_and_card(client: JuiceShopClient, customer: Customer) -> tuple[int, int]:
    address = client.post("/api/Addresss", customer.token, json=data_factory.address())
    card = client.post("/api/Cards", customer.token, json=data_factory.card())
    assert address.status_code == 201 and card.status_code == 201, \
        f"Precondition failed: address={address.status_code}, card={card.status_code}"
    return address.json()["data"]["id"], card.json()["data"]["id"]
