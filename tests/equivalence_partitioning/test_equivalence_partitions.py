"""Equivalence Partitioning: one representative per input class (see documentation/TestDesignTechniques.md)."""
import pytest

from framework import data_factory
from framework.accounts import basket_lines, unlimited_product

pytestmark = pytest.mark.regression


def part(*values, id):
    return pytest.param(*values, id=id)


@pytest.mark.parametrize("term,expects_hits", [
    part("juice", True, id="V1-matching-word"),
    part("JUICE", True, id="V2-upper-case"),
    part("uic", True, id="V3-partial-word"),
    part("zzzzqqqq", False, id="I1-no-match"),
    part("9876543210", False, id="I2-unmatched-number"),
    part("ñ漢字", False, id="I3-non-latin"),
])
def test_search_partitions(api, term, expects_hits):
    """TC-EP-001 | Search term classes
    Pre: Juice Shop running
    Data: matching, upper case, partial, no match, number, non-Latin
    Steps: search
    Expected: 200; hits only for matching classes
    """
    response = api.search(term)
    assert response.status_code == 200
    assert bool(response.json()["data"]) is expects_hits


@pytest.mark.parametrize("override,valid", [
    part({"mobileNum": 1712345678}, True, id="V1-mobile-in-range"),
    part({"mobileNum": 12345}, False, id="I1-mobile-too-short"),
    part({"mobileNum": 123456789012}, False, id="I2-mobile-too-long"),
    part({"mobileNum": "abcdefgh"}, False, id="I3-mobile-not-numeric"),
    part({"mobileNum": 1712345.5}, False, id="I4-mobile-decimal"),
    part({"zipCode": "AB-12"}, True, id="V2-zip-alphanumeric"),
    part({"zipCode": "123456789012"}, False, id="I5-zip-too-long"),
    part({"streetAddress": "Road 7, House 12/B"}, True, id="V3-street-punctuation"),
    part({"streetAddress": "x" * 500}, False, id="I6-street-too-long"),
])
def test_address_partitions(api, customer, override, valid):
    """TC-EP-002 | Address input classes
    Pre: logged-in customer
    Data: representative valid and invalid values per field
    Steps: POST /api/Addresss
    Expected: 201 for valid classes, 400 for invalid classes
    """
    response = api.post("/api/Addresss", customer.token, json=data_factory.address(**override))
    assert response.status_code == (201 if valid else 400)


@pytest.mark.parametrize("quantity,valid", [
    part(1, True, id="V1-within-stock"),
    part(100000, False, id="I1-above-stock"),
    part("many", False, id="I2-text"),
])
def test_quantity_partitions(api, customer, quantity, valid):
    """TC-EP-003 | Basket quantity classes
    Pre: unlimited product in stock
    Data: 1, 100000, "many"
    Steps: add to basket
    Expected: only the valid class is stored
    """
    product = unlimited_product(api)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], quantity)
    assert (response.status_code == 200) is valid
    assert (product["id"] in basket_lines(api, customer)) is valid


@pytest.mark.finding
@pytest.mark.parametrize("email", [
    part("{u}.example.test", id="I1-no-at-sign"),
    part("@{u}.example.test", id="I2-no-local-part"),
    part("{u}@", id="I3-no-domain"),
    part("two {u}@example.test", id="I4-space-inside"),
])
def test_registration_rejects_invalid_email_classes(api, email):
    """TC-EP-004 | Invalid e-mail classes at the API
    Pre: Juice Shop running
    Data: four malformed addresses (made unique per run)
    Steps: POST /api/Users
    Expected: 400.
    Basis: the registration form validates e-mail format; the API should too.
    """
    address = email.format(u=data_factory.unique_email().split("@")[0])
    assert api.register(address, data_factory.strong_password()).status_code == 400


@pytest.mark.parametrize("email", [
    part("{u}@example.test", id="V1-simple"),
    part("{u}+tag@example.test", id="V2-plus-tag"),
    part("first.{u}@sub.example.test", id="V3-dots-subdomain"),
])
def test_registration_accepts_valid_email_classes(api, email):
    """TC-EP-005 | Valid e-mail classes
    Pre: Juice Shop running
    Data: simple, plus tag, dotted with subdomain
    Steps: POST /api/Users
    Expected: 201
    """
    address = email.format(u=data_factory.unique_email().split("@")[0])
    assert api.register(address, data_factory.strong_password()).status_code == 201
