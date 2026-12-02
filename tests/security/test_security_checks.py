"""Security-related checks. SCOPE: defensive verification of a LOCAL instance with our own test accounts.

Not done here: exploitation (SQL injection to log in as others, token forging, brute force, denial of service).
Authorization/hardening expectations are written from common requirements (OWASP ASVS/Top 10 ideas);
a failing `finding` test is a CANDIDATE defect to reproduce and report. These are not functional negatives
(those are in tests/invalid_data): they check what a user must NOT be able to do or learn.
"""
import pytest

from framework import data_factory
from framework.accounts import unlimited_product

pytestmark = [pytest.mark.regression]


def test_basic_hardening_headers_present(api):
    """TC-SEC-001 | Headers that Juice Shop sets
    Pre: Juice Shop running
    Data: home page response
    Steps: read headers
    Expected: X-Content-Type-Options=nosniff and X-Frame-Options present
    """
    headers = api.get("/").headers
    assert headers.get("X-Content-Type-Options", "").lower() == "nosniff"
    assert "X-Frame-Options" in headers


@pytest.mark.finding
def test_content_security_policy_and_hsts(api):
    """TC-SEC-002 | CSP and HSTS headers
    Pre: Juice Shop running
    Data: home page response
    Steps: read headers
    Expected: Content-Security-Policy present.
    Basis: ASVS recommends CSP; HSTS only matters over HTTPS and is not required on local HTTP.
    """
    assert "Content-Security-Policy" in api.get("/").headers


@pytest.mark.finding
def test_cors_is_not_open_to_every_origin(api):
    """TC-SEC-003 | CORS policy
    Pre: Juice Shop running
    Data: Origin header of an unrelated site
    Steps: GET /api/Products with Origin: https://unrelated.example
    Expected: no wildcard Access-Control-Allow-Origin.
    Basis: an API with sessions should restrict origins.
    """
    allow = api.get("/api/Products", headers={"Origin": "https://unrelated.example"}).headers
    assert allow.get("Access-Control-Allow-Origin") not in ("*", "https://unrelated.example")


@pytest.mark.finding
def test_error_response_does_not_leak_internals(api):
    """TC-SEC-004 | Error pages hide stack traces and SQL text
    Pre: Juice Shop running
    Data: unknown API path; a single apostrophe in the login e-mail
    Steps: request both
    Expected: no stack trace ("at ", file paths), no SQL text in the body.
    Basis: ASVS V7 (error handling).
    """
    for response in (api.get("/rest/does-not-exist"), api.login("o'brien@example.test", "x")):
        text = response.text
        assert "node_modules" not in text and "SQLITE" not in text.upper() and "SELECT" not in text.upper(), text[:200]


def test_protected_endpoints_refuse_anonymous(api):
    """TC-SEC-005 | Authentication is required
    Pre: Juice Shop running
    Data: anonymous requests
    Steps: GET /api/Users, /rest/basket/1, /rest/order-history, /api/Complaints
    Expected: 401 for each
    """
    for path in ("/api/Users", "/rest/basket/1", "/rest/order-history", "/api/Complaints"):
        assert api.get(path).status_code == 401, path


def test_tampered_token_is_rejected(api, customer):
    """TC-SEC-006 | A modified token is not accepted
    Pre: logged-in customer
    Data: own token with the last signature character changed
    Steps: GET own basket with it
    Expected: 401
    """
    token = customer.token
    broken = token[:-1] + ("A" if token[-1] != "A" else "B")
    assert api.basket(customer.basket_id, broken).status_code == 401


@pytest.mark.finding
def test_basket_belongs_to_its_owner(api, customer, other_customer):
    """TC-SEC-007 | Horizontal access control on baskets
    Pre: two customers (both ours)
    Data: other_customer's basket id with customer's token
    Steps: GET /rest/basket/<other id>
    Expected: 401/403/404, not 200.
    Basis: ASVS V4 (a user must not read another user's data).
    """
    assert api.basket(other_customer.basket_id, customer.token).status_code in (401, 403, 404)


def test_cannot_add_items_to_foreign_basket(api, customer, other_customer):
    """TC-SEC-008 | Writing to another basket is refused
    Pre: two customers
    Data: foreign BasketId
    Steps: POST /api/BasketItems
    Expected: 401 and the foreign basket stays empty
    """
    product = unlimited_product(api)
    assert api.add_to_basket(customer.token, other_customer.basket_id, product["id"]).status_code == 401
    data = api.basket(other_customer.basket_id, other_customer.token).json()["data"]
    assert data["Products"] == []


@pytest.mark.finding
def test_customer_cannot_list_all_users(api, customer):
    """TC-SEC-009 | Vertical access control on the user list
    Pre: logged-in ordinary customer
    Data: customer token
    Steps: GET /api/Users
    Expected: 401/403.
    Basis: user lists are an administrative function.
    """
    assert api.get("/api/Users", customer.token).status_code in (401, 403)


@pytest.mark.finding
def test_registration_cannot_choose_a_role(api):
    """TC-SEC-010 | Privilege is not client-controlled
    Pre: Juice Shop running
    Data: registration body containing role "accounting" (a harmless non-admin privileged role)
    Steps: register; log in; read the account
    Expected: role stays "customer".
    Basis: mass assignment (OWASP API3).
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    created = api.register(email, password, role="accounting")
    assert created.status_code == 201
    assert created.json()["data"]["role"] == "customer"


@pytest.mark.finding
def test_customer_cannot_delete_foreign_feedback(api, customer):
    """TC-SEC-011 | Feedback written by someone else
    Pre: anonymous feedback created by this test; a logged-in unrelated customer
    Data: id of that feedback
    Steps: DELETE /api/Feedbacks/<id> as the customer
    Expected: 401/403.
    Basis: only the owner or an administrator should delete content.
    """
    created = api.feedback("SQA authorization probe (own record)", 3).json()["data"]
    response = api.delete(f"/api/Feedbacks/{created['id']}", customer.token)
    assert response.status_code in (401, 403), response.status_code


@pytest.mark.finding
def test_product_update_requires_authentication(api):
    """TC-SEC-012 | Anonymous product change
    Pre: a product created by our own customer in this test
    Data: new description
    Steps: create a product as a customer; update it anonymously
    Expected: 401.
    Basis: write operations need authentication. Only a product we created is modified.
    """
    owner_email, owner_password = data_factory.unique_email(), data_factory.strong_password()
    api.register(owner_email, owner_password)
    token = api.login(owner_email, owner_password).json()["authentication"]["token"]
    created = api.post("/api/Products", token, json={"name": "SQA probe " + owner_email[:12], "description": "own test product",
                                                       "price": 1, "image": "x.png"})
    if created.status_code != 200 and created.status_code != 201:
        pytest.skip(f"BLOCKED: could not create a test product ({created.status_code})")
    product_id = created.json()["data"]["id"]
    assert api.put(f"/api/Products/{product_id}", json={"description": "changed anonymously"}).status_code == 401


@pytest.mark.finding
def test_password_change_requires_current_password(api, customer):
    """TC-SEC-013 | Changing a password needs proof of the old one
    Pre: logged-in customer
    Data: new password without the "current" parameter
    Steps: GET /rest/user/change-password?new=..&repeat=..
    Expected: 401 and the old password still works.
    Basis: ASVS V2.1.5.
    """
    new = data_factory.strong_password()
    response = api.get("/rest/user/change-password", customer.token, params={"new": new, "repeat": new})
    assert response.status_code == 401
    assert api.login(customer.email, customer.password).status_code == 200


@pytest.mark.finding
def test_token_is_invalid_after_logout_or_password_change(api, customer):
    """TC-SEC-014 | Old session after a password change
    Pre: logged-in customer holding token T1
    Data: password change, then T1
    Steps: change password with T1; use T1 again
    Expected: 401 (session ended).
    Basis: ASVS V3.3 session termination.
    """
    new = data_factory.strong_password()
    api.get("/rest/user/change-password", customer.token,
            params={"current": customer.password, "new": new, "repeat": new}).raise_for_status()
    assert api.basket(customer.basket_id, customer.token).status_code == 401


@pytest.mark.finding
def test_password_is_not_stored_with_fast_hash(api):
    """TC-SEC-015 | Stored credential strength (black-box evidence)
    Pre: Juice Shop running
    Data: our own new account
    Steps: read own record from the registration response
    Expected: the stored value is not a 32-hex-digit MD5.
    Basis: ASVS V2.4 requires a slow salted hash. Only our own account is inspected.
    """
    created = api.register(data_factory.unique_email(), data_factory.strong_password())
    stored = created.json()["data"].get("password", "")
    assert not (len(stored) == 32 and all(c in "0123456789abcdef" for c in stored.lower()))


@pytest.mark.finding
@pytest.mark.parametrize("path", ["/metrics", "/ftp/"])
def test_operational_endpoints_are_not_public(api, path):
    """TC-SEC-016 | Monitoring and file listings
    Pre: Juice Shop running
    Data: /metrics and /ftp/
    Steps: anonymous GET
    Expected: 401/403/404.
    Basis: operational data and directory listings should not be public.
    """
    assert api.get(path).status_code in (401, 403, 404)


def test_html_in_feedback_is_neutralised(api):
    """TC-SEC-017 | Stored markup is sanitised
    Pre: Juice Shop running
    Data: comment containing a harmless <b> element and a script tag text
    Steps: submit; read back
    Expected: stored comment has no <script> tag
    """
    response = api.feedback("probe <b>bold</b> <script>1</script>", 3)
    assert response.status_code == 201
    assert "<script" not in response.json()["data"]["comment"].lower()
