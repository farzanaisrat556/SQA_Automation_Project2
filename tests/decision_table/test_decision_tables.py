"""Decision Table Testing. Each parameter row is one rule (column) of a table in
documentation/TestDesignTechniques.md."""
import pytest

from framework import data_factory
from framework.accounts import basket_lines, pick_product

pytestmark = pytest.mark.regression


def rule(*values, id):
    return pytest.param(*values, id=id)


@pytest.mark.parametrize("known_email,right_password,status", [
    rule(True, True, 200, id="R1"), rule(True, False, 401, id="R2"),
    rule(False, True, 401, id="R3"), rule(False, False, 401, id="R4"),
])
def test_login_table(api, customer, known_email, right_password, status):
    """TC-DT-001 | DT1 login: known e-mail x correct password
    Pre: customer exists
    Data: four combinations
    Steps: POST /rest/user/login
    Expected: 200 only when both are true
    """
    email = customer.email if known_email else data_factory.unique_email()
    password = customer.password if right_password else "wrong-password"
    assert api.login(email, password).status_code == status


@pytest.mark.parametrize("authenticated,own_basket,within_limit,in_stock,status", [
    rule(False, True, True, True, 401, id="R1-anonymous"),
    rule(True, False, True, True, 401, id="R2-foreign-basket"),
    rule(True, True, False, True, 400, id="R3-over-limit"),
    rule(True, True, True, False, 400, id="R4-no-stock"),
    rule(True, True, True, True, 200, id="R5-accepted"),
])
def test_add_to_basket_table(api, customer, other_customer, authenticated, own_basket,
                             within_limit, in_stock, status):
    """TC-DT-002 | DT2 add to basket: authentication x ownership x limit x stock
    Pre: two customers; a limited product and an out-of-stock product
    Data: five rules
    Steps: POST /api/BasketItems
    Expected: only rule R5 is accepted
    """
    if in_stock:
        product = pick_product(api, lambda p: p["limit"] and p["quantity"] > p["limit"], "limited with stock")
        quantity = 1 if within_limit else product["limit"] + 1
    else:
        product = pick_product(api, lambda p: p["quantity"] == 0, "out of stock")
        quantity = 1
    target = customer.basket_id if own_basket else other_customer.basket_id
    response = api.add_to_basket(customer.token if authenticated else None, target, product["id"], quantity)
    assert response.status_code == status
    if status != 200:
        assert basket_lines(api, customer) == {}
        assert basket_lines(api, other_customer) == {}


@pytest.mark.parametrize("current_ok,new_present,repeat_ok,status", [
    rule(True, True, True, 200, id="R1"), rule(False, True, True, 401, id="R2"),
    rule(True, True, False, 401, id="R3"), rule(True, False, True, 401, id="R4"),
    rule(False, False, False, 401, id="R5"),
])
def test_change_password_table(api, customer, current_ok, new_present, repeat_ok, status):
    """TC-DT-003 | DT3 password change: current x new x repeat
    Pre: logged-in customer
    Data: five rules
    Steps: GET /rest/user/change-password
    Expected: success only for R1; otherwise old password still valid
    """
    new = data_factory.strong_password() if new_present else ""
    params = {"current": customer.password if current_ok else "wrong",
              "new": new, "repeat": new if repeat_ok else new + "x"}
    response = api.get("/rest/user/change-password", customer.token, params=params)
    assert response.status_code == status
    if status != 200:
        assert api.login(customer.email, customer.password).status_code == 200


@pytest.mark.parametrize("captcha_ok,rating_present,status", [
    rule(True, True, 201, id="R1"), rule(True, False, 400, id="R2"),
    rule(False, True, 401, id="R3"), rule(False, False, 401, id="R4"),
])
def test_feedback_table(api, captcha_ok, rating_present, status):
    """TC-DT-004 | DT4 feedback: CAPTCHA x rating
    Pre: Juice Shop running
    Data: four rules
    Steps: POST /api/Feedbacks
    Expected: CAPTCHA is checked first (401), then the rating (400), else 201
    """
    captcha = api.captcha()
    body = {"comment": "SQA decision table", "captchaId": captcha["captchaId"],
            "captcha": captcha["answer"] if captcha_ok else "wrong",
            "rating": 3 if rating_present else None}
    assert api.post("/api/Feedbacks", json=body).status_code == status
