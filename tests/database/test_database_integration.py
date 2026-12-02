"""API -> SQLite database checks (read-only).

Needs JUICE_SHOP_DIR in .env: the folder of the RUNNING local Juice Shop, containing
data/juiceshop.sqlite. With Docker this is not reachable and the tests report BLOCKED.
"""
import sqlite3
from pathlib import Path

import pytest

from framework import data_factory
from framework.accounts import unlimited_product

pytestmark = pytest.mark.regression


@pytest.fixture
def query(settings):
    path = Path(settings.juice_shop_dir or ".") / "data" / "juiceshop.sqlite"
    if not settings.juice_shop_dir or not path.exists():
        pytest.skip("BLOCKED: set JUICE_SHOP_DIR in .env to the running Juice Shop folder")

    def run(sql, parameters=()):
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)
        try:
            return connection.execute(sql, parameters).fetchall()
        finally:
            connection.close()
    return run


def test_registration_persists_user(api, customer, query):
    """TC-DB-001 | Registration -> Users table
    Pre: JUICE_SHOP_DIR configured
    Data: new customer
    Steps: register via API; select the row
    Expected: exactly one row with role customer
    """
    assert query("SELECT id, role FROM Users WHERE email = ?", (customer.email,)) == \
        [(customer.user_id, "customer")]


def test_password_not_stored_in_plain_text(api, customer, query):
    """TC-DB-002 | Stored password is transformed
    Pre: JUICE_SHOP_DIR configured
    Data: new customer
    Steps: read the password column
    Expected: not equal to the password
    """
    stored = query("SELECT password FROM Users WHERE email = ?", (customer.email,))[0][0]
    assert stored != customer.password


@pytest.mark.finding
def test_password_uses_strong_hash(api, customer, query):
    """TC-DB-003 | Password hashing algorithm
    Pre: JUICE_SHOP_DIR configured
    Data: new customer
    Steps: inspect the stored format
    Expected: salted adaptive hash format (bcrypt, scrypt, Argon2 or PBKDF2 marker).
    Basis: OWASP Password Storage guidance. lib/insecurity.ts uses plain MD5.
    """
    stored = query("SELECT password FROM Users WHERE email = ?", (customer.email,))[0][0]
    assert stored.startswith(("$2", "$argon2", "$scrypt", "pbkdf2")), f"length {len(stored)} unsalted-looking digest"


def test_basket_item_lifecycle_in_database(api, customer, query):
    """TC-DB-004 | Basket operations -> BasketItems table
    Pre: JUICE_SHOP_DIR configured
    Data: one item
    Steps: add; select; delete; select
    Expected: row appears with the quantity and then disappears
    """
    product = unlimited_product(api)
    item_id = api.add_to_basket(customer.token, customer.basket_id, product["id"], 3).json()["data"]["id"]
    sql = "SELECT ProductId, BasketId, quantity FROM BasketItems WHERE id = ?"
    assert query(sql, (item_id,)) == [(product["id"], customer.basket_id, 3)]
    api.delete(f"/api/BasketItems/{item_id}", customer.token).raise_for_status()
    assert query(sql, (item_id,)) == []


def test_invalid_address_not_stored(api, customer, query):
    """TC-DB-005 | Failed validation leaves no row
    Pre: JUICE_SHOP_DIR configured
    Data: zip code of 9 characters
    Steps: POST address; count rows for the user
    Expected: 400 and zero rows
    """
    response = api.post("/api/Addresss", customer.token, json=data_factory.address(zipCode="123456789"))
    assert response.status_code == 400
    assert query("SELECT COUNT(*) FROM Addresses WHERE UserId = ?", (customer.user_id,))[0][0] == 0


def test_referential_integrity(api, query):
    """TC-DB-006 | Foreign key consistency
    Pre: JUICE_SHOP_DIR configured
    Data: current database
    Steps: run PRAGMA foreign_key_check
    Expected: no violations
    """
    assert query("PRAGMA foreign_key_check") == []
