"""Smoke tests: run first. If these fail, do not continue with the other suites."""
import pytest

pytestmark = pytest.mark.smoke


def test_application_is_reachable(api):
    """TC-SMK-001 | Application answers
    Pre: Juice Shop started
    Data: version endpoint
    Steps: GET /rest/admin/application-version
    Expected: 200 with a version
    """
    response = api.get("/rest/admin/application-version")
    assert response.status_code == 200 and response.json()["version"]


def test_home_page_loads(api):
    """TC-SMK-002 | Front end is served
    Pre: Juice Shop started
    Data: /
    Steps: GET /
    Expected: 200 HTML containing the Angular root element
    """
    response = api.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("Content-Type", "")
    assert "<app-root" in response.text


def test_catalogue_has_products(api):
    """TC-SMK-003 | Product catalogue is seeded
    Pre: Juice Shop started
    Data: /api/Products
    Steps: GET
    Expected: 200 with at least one product
    """
    response = api.get("/api/Products")
    assert response.status_code == 200 and len(response.json()["data"]) > 0


def test_search_works(api):
    """TC-SMK-004 | Search is available
    Pre: Juice Shop started
    Data: "juice"
    Steps: search
    Expected: at least one result
    """
    response = api.search("juice")
    assert response.status_code == 200 and response.json()["data"]


def test_register_login_and_basket(api, customer):
    """TC-SMK-005 | Core customer path
    Pre: Juice Shop started
    Data: new customer
    Steps: register, log in (fixture), open basket
    Expected: 200 empty basket
    """
    response = api.basket(customer.basket_id, customer.token)
    assert response.status_code == 200
    assert response.json()["data"]["Products"] == []
