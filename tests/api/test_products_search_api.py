"""API tests for the product catalogue and search endpoints."""
import datetime as dt

import pytest

from framework import data_factory

pytestmark = pytest.mark.regression


@pytest.mark.smoke
@pytest.mark.positive
def test_list_products_returns_catalogue(api):
    """TC-API-001 | Retrieve the product catalogue
    Pre: Juice Shop running
    Data: none
    Steps: GET /api/Products
    Expected: 200, JSON, status=success, non-empty list with id, name, price
    """
    response = api.get("/api/Products")
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("application/json")
    body = response.json()
    assert body["status"] == "success" and body["data"]
    for product in body["data"]:
        assert {"id", "name", "price"} <= product.keys()
        assert isinstance(product["id"], int) and product["price"] > 0


@pytest.mark.positive
def test_get_single_product_matches_list(api):
    """TC-API-002 | Retrieve one product
    Pre: Juice Shop running
    Data: first product in the list
    Steps: GET /api/Products then GET /api/Products/{id}
    Expected: 200 and the same name and price
    """
    first = api.get("/api/Products").json()["data"][0]
    response = api.get(f"/api/Products/{first['id']}")
    assert response.status_code == 200
    single = response.json()["data"]
    assert (single["name"], single["price"]) == (first["name"], first["price"])


@pytest.mark.negative
@pytest.mark.parametrize("product_id", [0, -1, 999999, "abc"])
def test_unknown_product_is_not_found(api, product_id):
    """TC-API-003 | Request a product that does not exist
    Pre: Juice Shop running
    Data: ids 0, -1, 999999, abc
    Steps: GET /api/Products/{id}
    Expected: 404 and no product data
    """
    response = api.get(f"/api/Products/{product_id}")
    assert response.status_code == 404
    assert "price" not in response.text


@pytest.mark.smoke
@pytest.mark.positive
def test_search_finds_known_product(api):
    """TC-API-004 | Search by a product name
    Pre: Juice Shop running
    Data: q=apple
    Steps: GET /rest/products/search?q=apple
    Expected: 200; every hit mentions "apple" in name or description
    """
    response = api.search("apple")
    assert response.status_code == 200
    hits = response.json()["data"]
    assert hits
    assert all("apple" in (h["name"] + h["description"]).lower() for h in hits)


@pytest.mark.positive
def test_search_is_case_insensitive(api):
    """TC-API-005 | Case variants give the same result
    Pre: Juice Shop running
    Data: apple, APPLE, ApPlE
    Steps: search three times
    Expected: identical sets of product ids
    """
    ids = [sorted(h["id"] for h in api.search(term).json()["data"]) for term in ("apple", "APPLE", "ApPlE")]
    assert ids[0] and ids[0] == ids[1] == ids[2]


@pytest.mark.negative
def test_search_without_match_is_empty(api):
    """TC-API-006 | Search term with no match
    Pre: Juice Shop running
    Data: q=zzqxnomatch
    Steps: search
    Expected: 200 and an empty list
    """
    response = api.search("zzqxnomatch")
    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.positive
def test_empty_search_returns_all_visible_products(api):
    """TC-API-007 | Empty search term
    Pre: Juice Shop running
    Data: q empty
    Steps: compare search result ids with /api/Products ids
    Expected: same set
    """
    searched = {h["id"] for h in api.search("").json()["data"]}
    listed = {p["id"] for p in api.get("/api/Products").json()["data"]}
    assert searched == listed


def test_search_response_is_consistent(api):
    """TC-API-008 | Repeated requests are consistent
    Pre: Juice Shop running
    Data: q=juice, 5 repetitions
    Steps: send the same request repeatedly
    Expected: identical status and data each time
    """
    responses = [api.search("juice") for _ in range(5)]
    assert {r.status_code for r in responses} == {200}
    assert all(r.json() == responses[0].json() for r in responses)


def test_delivery_methods_have_expected_fields(api):
    """TC-API-009 | Delivery methods
    Pre: Juice Shop running
    Data: none
    Steps: GET /api/Deliverys
    Expected: 200; three methods with id, name, price, eta
    """
    response = api.get("/api/Deliverys")
    assert response.status_code == 200
    methods = response.json()["data"]
    assert len(methods) == 3
    assert all({"id", "name", "price", "eta"} <= m.keys() for m in methods)


@pytest.mark.negative
def test_unknown_delivery_method_rejected(api):
    """TC-API-010 | Unknown delivery method
    Pre: Juice Shop running
    Data: id 999
    Steps: GET /api/Deliverys/999
    Expected: 400 (behaviour in routes/delivery.ts)
    """
    response = api.get("/api/Deliverys/999")
    assert response.status_code == 400
    assert response.json()["status"] == "error"


@pytest.mark.negative
def test_product_creation_requires_login(api):
    """TC-API-011 | Anonymous product creation is refused
    Pre: Juice Shop running
    Data: product body without token
    Steps: POST /api/Products
    Expected: 401
    """
    response = api.post("/api/Products", json={"name": "SQA-ANON", "price": 1})
    assert response.status_code == 401


@pytest.mark.negative
def test_product_cannot_be_deleted(api, customer):
    """TC-API-012 | DELETE on products is blocked
    Pre: logged-in customer
    Data: product 1
    Steps: DELETE /api/Products/1 then GET it
    Expected: 401 and the product still exists
    """
    assert api.delete("/api/Products/1", customer.token).status_code == 401
    assert api.get("/api/Products/1").status_code == 200


def test_coupon_applies_to_own_basket(api, customer):
    """TC-API-013 | Apply a current coupon
    Pre: logged-in customer
    Data: coupon for the current month, 10 percent
    Steps: PUT /rest/basket/{bid}/coupon/{code}
    Expected: 200 and discount 10
    """
    code = data_factory.coupon_path(data_factory.coupon(10))
    response = api.put(f"/rest/basket/{customer.basket_id}/coupon/{code}", customer.token)
    assert response.status_code == 200
    assert response.json() == {"discount": 10}


@pytest.mark.negative
def test_invalid_coupon_is_refused(api, customer):
    """TC-API-014 | Invalid coupon
    Pre: logged-in customer
    Data: NOTACOUPON
    Steps: PUT /rest/basket/{bid}/coupon/NOTACOUPON
    Expected: 404 "Invalid coupon."
    """
    response = api.put(f"/rest/basket/{customer.basket_id}/coupon/NOTACOUPON", customer.token)
    assert response.status_code == 404
    assert "Invalid coupon" in response.text


@pytest.mark.negative
def test_expired_coupon_is_refused(api, customer):
    """TC-API-015 | Expired coupon
    Pre: logged-in customer
    Data: coupon dated January 2000
    Steps: apply it
    Expected: 404
    """
    code = data_factory.coupon_path(data_factory.coupon(50, dt.date(2000, 1, 1)))
    assert api.put(f"/rest/basket/{customer.basket_id}/coupon/{code}", customer.token).status_code == 404


@pytest.mark.negative
@pytest.mark.finding
def test_unknown_api_path_returns_404(api):
    """TC-API-016 | Unknown API route
    Pre: Juice Shop running
    Data: /rest/does-not-exist
    Steps: GET it
    Expected: 404 Not Found.
    Basis: HTTP semantics (RFC 9110). routes/angular.ts raises a generic error instead.
    """
    assert api.get("/rest/does-not-exist").status_code == 404
