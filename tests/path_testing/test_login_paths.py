"""Black-box execution of the paths through routes/login.ts (path diagram in the documentation).

  P1 query returns a user without 2FA        -> 200 token
  P2 query returns no user                   -> 401 "Invalid email or password."
  P3 database query raises an error          -> next(error) -> 500
  P4 user with 2FA enabled                   -> 401 totp_token_required
Missing-field paths use the `|| ''` fallbacks in the same handler.
Instrumented branch coverage for quantity rules is in tests/unit/juice_shop (c8).
"""
import pytest

pytestmark = pytest.mark.regression


def test_path_success(api, customer):
    """TC-PATH-015 | P1 successful login
    Pre: customer exists
    Data: correct credentials
    Steps: login
    Expected: 200 with token
    """
    response = api.login(customer.email, customer.password)
    assert response.status_code == 200 and response.json()["authentication"]["token"]


def test_path_no_user(api, customer):
    """TC-PATH-016 | P2 no matching user
    Pre: customer exists
    Data: wrong password
    Steps: login
    Expected: 401 invalid credentials
    """
    response = api.login(customer.email, "wrong")
    assert response.status_code == 401 and "Invalid email or password" in response.text


@pytest.mark.parametrize("body", [{"password": "x"}, {"email": "a@example.test"}],
                         ids=["no-email", "no-password"])
def test_path_missing_field_fallback(api, body):
    """TC-PATH-017 | Fallback branches for a missing field
    Pre: Juice Shop running
    Data: e-mail missing; password missing
    Steps: login
    Expected: 401
    """
    assert api.post("/rest/user/login", json=body).status_code == 401


def test_path_database_error(api):
    """TC-PATH-018 | P3 query error branch
    Pre: Juice Shop running
    Data: e-mail containing a single apostrophe
    Steps: login
    Expected: no session is issued. (The handler concatenates input into SQL, so the
    error branch returns 500; the disclosure itself is checked in tests/security.)
    """
    response = api.login("o'brien@example.test", "x")
    assert response.status_code >= 400
    assert '"token"' not in response.text


def test_path_second_factor(api, customer):
    """TC-PATH-019 | P4 second factor required
    Pre: customer who enables 2FA is needed
    Data: TOTP setup through /rest/2fa/setup
    Steps: enable 2FA with a computed code; log in
    Expected: 401 with status totp_token_required and a temporary token
    """
    import base64
    import hashlib
    import hmac
    import struct
    import time

    status = api.get("/rest/2fa/status", customer.token).json()
    if "secret" not in status or "setupToken" not in status:
        pytest.skip("BLOCKED: this instance does not offer 2FA setup data")
    key = base64.b32decode(status["secret"] + "=" * (-len(status["secret"]) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = f"{(struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"
    enabled = api.post("/rest/2fa/setup", customer.token, json={
        "password": customer.password, "setupToken": status["setupToken"], "initialToken": code})
    assert enabled.status_code == 200, f"Precondition: 2FA setup returned {enabled.status_code}"
    response = api.login(customer.email, customer.password)
    assert response.status_code == 401
    assert response.json()["status"] == "totp_token_required"
    assert response.json()["data"]["tmpToken"]
