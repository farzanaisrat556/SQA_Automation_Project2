"""Reliability: repeatability, behaviour after errors, and idempotent reads.

RELIABILITY_REPEAT (default 20) sets the number of repetitions. Reliability here means "same input,
same result, and recovery after bad input". It does not estimate mean time between failures.
"""
import pytest

from framework import data_factory

pytestmark = [pytest.mark.regression, pytest.mark.slow]


def test_repeated_login_is_stable(api, customer, settings):
    """TC-REL-001 | Repeated successful logins
    Pre: customer exists
    Data: same credentials N times
    Steps: log in N times
    Expected: every attempt returns 200 with a token
    """
    codes = [api.login(customer.email, customer.password).status_code for _ in range(settings.repeat_count)]
    assert codes == [200] * settings.repeat_count


def test_repeated_search_is_identical(api, settings):
    """TC-REL-002 | Repeated search gives identical answers
    Pre: Juice Shop running
    Data: "juice" N times
    Steps: search N times
    Expected: all responses identical
    """
    bodies = {api.search("juice").text for _ in range(settings.repeat_count)}
    assert len(bodies) == 1


def test_server_recovers_after_error_burst(api, settings):
    """TC-REL-003 | Recovery after a burst of invalid requests
    Pre: Juice Shop running
    Data: N malformed login bodies and N unknown routes
    Steps: send them, then a normal request
    Expected: the next normal request succeeds with 200 and normal latency (< 2 s)
    """
    for _ in range(settings.repeat_count):
        api.post("/rest/user/login", data="{bad json", headers={"Content-Type": "application/json"})
        api.get("/rest/does-not-exist")
    response = api.get("/api/Products")
    assert response.status_code == 200
    assert response.elapsed.total_seconds() < 2


def test_repeated_registration_creates_distinct_accounts(api, settings):
    """TC-REL-004 | Repeated registration
    Pre: Juice Shop running
    Data: N distinct accounts
    Steps: register N accounts
    Expected: N times 201 and N distinct ids
    """
    ids = []
    for _ in range(min(settings.repeat_count, 10)):
        response = api.register(data_factory.unique_email(), data_factory.strong_password())
        assert response.status_code == 201
        ids.append(response.json()["data"]["id"])
    assert len(set(ids)) == len(ids)


def test_same_basket_add_is_consistent(api, customer):
    """TC-REL-005 | Repeating "add to basket" accumulates correctly
    Pre: logged-in customer; unlimited product
    Data: 5 additions of one unit
    Steps: add five times
    Expected: basket shows 5 units in total (one line or several lines that sum to 5)
    """
    from framework.accounts import unlimited_product

    product = unlimited_product(api)
    for _ in range(5):
        assert api.add_to_basket(customer.token, customer.basket_id, product["id"]).status_code == 200
    data = api.basket(customer.basket_id, customer.token).json()["data"]
    assert sum(p["BasketItem"]["quantity"] for p in data["Products"]) == 5
