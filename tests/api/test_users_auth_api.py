"""API tests for registration, login, session information and password change."""
import pytest

from framework import data_factory

pytestmark = pytest.mark.regression


@pytest.mark.positive
def test_register_new_customer(api):
    """TC-API-017 | Register a customer
    Pre: Juice Shop running
    Data: unique e-mail, random password
    Steps: POST /api/Users
    Expected: 201; id, email, role=customer; password never returned
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    response = api.register(email, password)
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["email"] == email and data["role"] == "customer" and isinstance(data["id"], int)
    assert "password" not in data
    assert password not in response.text


@pytest.mark.negative
def test_register_duplicate_email_rejected(api, customer):
    """TC-API-018 | Duplicate registration
    Pre: customer exists
    Data: same e-mail
    Steps: POST /api/Users again
    Expected: 400 mentioning uniqueness
    """
    response = api.register(customer.email, data_factory.strong_password())
    assert response.status_code == 400
    assert "unique" in response.text.lower()


@pytest.mark.negative
@pytest.mark.parametrize("email,password", [("", "Abcdef1!"), ("empty-pass@example.test", "")])
def test_register_empty_fields_rejected(api, email, password):
    """TC-API-019 | Empty e-mail or password
    Pre: Juice Shop running
    Data: one empty field per variant
    Steps: POST /api/Users
    Expected: 400
    """
    assert api.register(email, password).status_code == 400


@pytest.mark.positive
def test_registered_email_is_trimmed(api):
    """TC-API-020 | Surrounding spaces are removed
    Pre: Juice Shop running
    Data: e-mail with leading and trailing spaces
    Steps: register, then log in with the clean address
    Expected: stored trimmed; login succeeds
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    created = api.register(f"  {email}  ", password)
    assert created.status_code == 201
    assert created.json()["data"]["email"] == email
    assert api.login(email, password).status_code == 200


@pytest.mark.smoke
@pytest.mark.positive
def test_login_returns_token_and_basket(api, customer):
    """TC-API-021 | Successful login
    Pre: customer exists
    Data: correct credentials
    Steps: POST /rest/user/login
    Expected: 200 with token, bid and umail
    """
    response = api.login(customer.email, customer.password)
    assert response.status_code == 200
    auth = response.json()["authentication"]
    assert auth["token"].count(".") == 2
    assert auth["umail"] == customer.email
    assert auth["bid"] == customer.basket_id


@pytest.mark.negative
@pytest.mark.parametrize("case", ["wrong_password", "unknown_user", "password_case_changed", "empty_body"])
def test_login_refused(api, customer, case):
    """TC-API-022 | Refused logins
    Pre: customer exists
    Data: wrong password, unknown user, changed case, empty body
    Steps: POST /rest/user/login
    Expected: 401 "Invalid email or password." and no token
    """
    bodies = {
        "wrong_password": {"email": customer.email, "password": "not-the-password"},
        "unknown_user": {"email": data_factory.unique_email(), "password": customer.password},
        "password_case_changed": {"email": customer.email, "password": customer.password.swapcase()},
        "empty_body": {},
    }
    response = api.post("/rest/user/login", json=bodies[case])
    assert response.status_code == 401
    assert "Invalid email or password" in response.text
    assert "authentication" not in response.text


@pytest.mark.negative
def test_login_malformed_json_gives_no_session(api):
    """TC-API-023 | Malformed JSON
    Pre: Juice Shop running
    Data: truncated JSON text
    Steps: POST /rest/user/login
    Expected: error status (4xx or 5xx) and no token
    """
    response = api.post("/rest/user/login", data='{"email": "a@b.c", "password":',
                        headers={"Content-Type": "application/json"})
    assert response.status_code >= 400
    assert '"token"' not in response.text


@pytest.mark.negative
@pytest.mark.finding
def test_login_malformed_json_returns_400(api):
    """TC-API-024 | Malformed JSON status code
    Pre: Juice Shop running
    Data: truncated JSON text
    Steps: POST /rest/user/login
    Expected: 400 Bad Request.
    Basis: a client syntax error should not be reported as a server error.
    """
    response = api.post("/rest/user/login", data="{bad", headers={"Content-Type": "application/json"})
    assert response.status_code == 400


@pytest.mark.positive
def test_whoami_with_session_cookie(api, customer):
    """TC-API-025 | Current user from the session cookie
    Pre: logged-in customer
    Data: cookie token
    Steps: GET /rest/user/whoami
    Expected: 200 with own id and e-mail, no password
    """
    response = api.get("/rest/user/whoami", cookies={"token": customer.token})
    user = response.json()["user"]
    assert response.status_code == 200
    assert (user["id"], user["email"]) == (customer.user_id, customer.email)
    assert "password" not in user


@pytest.mark.negative
def test_whoami_anonymous_is_empty(api):
    """TC-API-026 | Anonymous whoami
    Pre: Juice Shop running
    Data: no cookie
    Steps: GET /rest/user/whoami
    Expected: 200 with an empty user object
    """
    response = api.get("/rest/user/whoami")
    assert response.status_code == 200
    assert not response.json()["user"].get("email")


def change_password(api, token, current, new, repeat):
    return api.get("/rest/user/change-password", token,
                   params={"current": current, "new": new, "repeat": repeat})


@pytest.mark.positive
def test_change_password_updates_login(api, customer):
    """TC-API-027 | Change the password (state change)
    Pre: logged-in customer
    Data: new random password
    Steps: change, then log in with old and new
    Expected: 200; old refused; new accepted
    """
    new = data_factory.strong_password()
    assert change_password(api, customer.token, customer.password, new, new).status_code == 200
    assert api.login(customer.email, customer.password).status_code == 401
    assert api.login(customer.email, new).status_code == 200


@pytest.mark.negative
@pytest.mark.parametrize("current_ok,new,repeat,message", [
    (False, "Newpass123!", "Newpass123!", "Current password is not correct"),
    (True, "Newpass123!", "Different123!", "do not match"),
    (True, "", "", "cannot be empty"),
])
def test_change_password_refused(api, customer, current_ok, new, repeat, message):
    """TC-API-028 | Refused password changes
    Pre: logged-in customer
    Data: wrong current password, mismatch, empty
    Steps: GET /rest/user/change-password
    Expected: 401 with the matching message; old password still works
    """
    current = customer.password if current_ok else "wrong-current"
    response = change_password(api, customer.token, current, new, repeat)
    assert response.status_code == 401
    assert message in response.text
    assert api.login(customer.email, customer.password).status_code == 200


@pytest.mark.positive
def test_security_question_and_reset(api, customer):
    """TC-API-029 | Password reset through the security question
    Pre: customer with a stored security answer
    Data: question 2, answer "sqa-answer"
    Steps: POST /api/SecurityAnswers, GET question, POST reset with wrong then right answer
    Expected: question returned; wrong answer 401; right answer 200; new password works
    """
    saved = api.post("/api/SecurityAnswers",
                     json={"UserId": customer.user_id, "SecurityQuestionId": 2, "answer": "sqa-answer"})
    assert saved.status_code == 201
    question = api.get("/rest/user/security-question", params={"email": customer.email})
    assert question.json()["question"]["id"] == 2
    new = data_factory.strong_password()
    body = {"email": customer.email, "answer": "wrong", "new": new, "repeat": new}
    assert api.post("/rest/user/reset-password", json=body).status_code == 401
    body["answer"] = "sqa-answer"
    assert api.post("/rest/user/reset-password", json=body).status_code == 200
    assert api.login(customer.email, new).status_code == 200


@pytest.mark.negative
def test_security_question_unknown_email(api):
    """TC-API-030 | Security question for an unknown address
    Pre: Juice Shop running
    Data: unused e-mail
    Steps: GET /rest/user/security-question
    Expected: 200 with an empty object
    """
    response = api.get("/rest/user/security-question", params={"email": data_factory.unique_email()})
    assert response.status_code == 200 and response.json() == {}
