"""API tests for create, read, update and delete operations: basket, address, card, feedback, reviews."""
import uuid

import pytest

from framework import data_factory
from framework.accounts import basket_lines, unlimited_product

pytestmark = pytest.mark.regression


@pytest.fixture
def item(api, customer):
    """One basket item (quantity 2) owned by the customer."""
    product = unlimited_product(api)
    response = api.add_to_basket(customer.token, customer.basket_id, product["id"], 2)
    assert response.status_code == 200, "Precondition failed: could not add basket item"
    return response.json()["data"]


@pytest.mark.positive
def test_basket_item_create_and_read(api, customer, item):
    """TC-API-031 | Create and read a basket item
    Pre: logged-in customer
    Data: unlimited product, quantity 2
    Steps: POST /api/BasketItems; GET /api/BasketItems/{id}
    Expected: 200; same product, basket and quantity
    """
    response = api.get(f"/api/BasketItems/{item['id']}", customer.token)
    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["ProductId"], data["quantity"]) == (item["ProductId"], 2)
    assert int(data["BasketId"]) == customer.basket_id


@pytest.mark.positive
def test_basket_item_update(api, customer, item):
    """TC-API-032 | Update quantity with PUT
    Pre: basket item exists
    Data: quantity 4
    Steps: PUT /api/BasketItems/{id}; read basket
    Expected: 200 and basket shows 4
    """
    response = api.put(f"/api/BasketItems/{item['id']}", customer.token, json={"quantity": 4})
    assert response.status_code == 200
    assert basket_lines(api, customer) == {item["ProductId"]: 4}


@pytest.mark.positive
def test_basket_item_delete_changes_state(api, customer, item):
    """TC-API-033 | Delete a basket item
    Pre: basket item exists
    Data: item id
    Steps: DELETE; read it again; delete again
    Expected: 200, then 404 for both; basket empty
    """
    path = f"/api/BasketItems/{item['id']}"
    assert api.delete(path, customer.token).status_code == 200
    assert api.get(path, customer.token).status_code == 404
    assert api.delete(path, customer.token).status_code == 404
    assert basket_lines(api, customer) == {}


@pytest.mark.negative
def test_same_product_cannot_be_added_twice(api, customer, item):
    """TC-API-034 | Repeated create request
    Pre: item already in basket
    Data: same product again
    Steps: POST /api/BasketItems
    Expected: rejected (error status); quantity unchanged
    """
    response = api.add_to_basket(customer.token, customer.basket_id, item["ProductId"], 1)
    assert response.status_code >= 400
    assert basket_lines(api, customer) == {item["ProductId"]: 2}


@pytest.mark.negative
@pytest.mark.parametrize("method,path", [("GET", "/rest/basket/1"), ("GET", "/api/BasketItems"),
                                         ("POST", "/api/BasketItems"), ("DELETE", "/api/BasketItems/1")])
def test_basket_endpoints_require_token(api, method, path):
    """TC-API-035 | Basket endpoints need authentication
    Pre: Juice Shop running
    Data: no token
    Steps: call each endpoint
    Expected: 401
    """
    assert api.request(method, path, json={}).status_code == 401


@pytest.mark.negative
def test_add_unknown_product_rejected(api, customer):
    """TC-API-036 | Unknown product
    Pre: logged-in customer
    Data: ProductId 999999
    Steps: add to basket
    Expected: error status; basket stays empty
    """
    assert api.add_to_basket(customer.token, customer.basket_id, 999999, 1).status_code >= 400
    assert basket_lines(api, customer) == {}


@pytest.mark.positive
def test_address_crud(api, customer):
    """TC-API-037 | Full address life cycle
    Pre: logged-in customer
    Data: valid address, updated city
    Steps: POST, GET list, PUT, GET by id, DELETE, GET by id
    Expected: 201, listed, updated, then deleted (400 on read)
    """
    created = api.post("/api/Addresss", customer.token, json=data_factory.address())
    assert created.status_code == 201
    address_id = created.json()["data"]["id"]
    listed = api.get("/api/Addresss", customer.token).json()["data"]
    assert [a["id"] for a in listed] == [address_id]
    updated = api.put(f"/api/Addresss/{address_id}", customer.token,
                      json=data_factory.address(city="Chattogram"))
    assert updated.status_code == 200
    assert api.get(f"/api/Addresss/{address_id}", customer.token).json()["data"]["city"] == "Chattogram"
    assert api.delete(f"/api/Addresss/{address_id}", customer.token).status_code == 200
    assert api.get(f"/api/Addresss/{address_id}", customer.token).status_code == 400


@pytest.mark.negative
def test_address_of_other_customer_not_readable(api, customer, other_customer):
    """TC-API-038 | Address isolation
    Pre: two customers
    Data: address of customer A
    Steps: customer B reads and deletes it
    Expected: 400 both times; A still has it
    """
    address_id = api.post("/api/Addresss", customer.token, json=data_factory.address()).json()["data"]["id"]
    assert api.get(f"/api/Addresss/{address_id}", other_customer.token).status_code == 400
    assert api.delete(f"/api/Addresss/{address_id}", other_customer.token).status_code == 400
    assert api.get(f"/api/Addresss/{address_id}", customer.token).status_code == 200


@pytest.mark.positive
def test_card_number_is_masked_on_read(api, customer):
    """TC-API-039 | Saved card is masked
    Pre: logged-in customer
    Data: dummy card ending 1111
    Steps: POST /api/Cards; GET list and single
    Expected: only the last four digits visible when read
    """
    created = api.post("/api/Cards", customer.token, json=data_factory.card())
    assert created.status_code == 201
    card_id = created.json()["data"]["id"]
    listed = api.get("/api/Cards", customer.token).json()["data"][0]
    single = api.get(f"/api/Cards/{card_id}", customer.token).json()["data"]
    assert listed["cardNum"] == single["cardNum"] == "*" * 12 + "1111"


@pytest.mark.negative
def test_card_update_is_not_allowed(api, customer):
    """TC-API-040 | PUT on cards is blocked
    Pre: saved card
    Data: new expiry month
    Steps: PUT /api/Cards/{id}
    Expected: 401
    """
    card_id = api.post("/api/Cards", customer.token, json=data_factory.card()).json()["data"]["id"]
    assert api.put(f"/api/Cards/{card_id}", customer.token, json={"expMonth": 1}).status_code == 401


@pytest.mark.positive
def test_feedback_created_and_listed(api):
    """TC-API-041 | Submit anonymous feedback with a solved CAPTCHA
    Pre: Juice Shop running
    Data: unique comment, rating 4
    Steps: GET /rest/captcha; POST /api/Feedbacks; GET /api/Feedbacks
    Expected: 201 and the comment appears in the list
    """
    comment = f"SQA feedback {uuid.uuid4().hex}"
    created = api.feedback(comment, 4)
    assert created.status_code == 201
    listed = api.get("/api/Feedbacks").json()["data"]
    assert any(f["comment"] == comment and f["rating"] == 4 for f in listed)


@pytest.mark.negative
def test_feedback_wrong_captcha_rejected(api):
    """TC-API-042 | Wrong CAPTCHA
    Pre: Juice Shop running
    Data: answer "wrong"
    Steps: POST /api/Feedbacks
    Expected: 401 and comment not stored
    """
    captcha = api.captcha()
    comment = f"SQA rejected {uuid.uuid4().hex}"
    response = api.post("/api/Feedbacks", json={"comment": comment, "rating": 3,
                        "captchaId": captcha["captchaId"], "captcha": "wrong"})
    assert response.status_code == 401
    assert comment not in api.get("/api/Feedbacks").text


@pytest.mark.negative
def test_feedback_without_rating_rejected(api):
    """TC-API-043 | Missing required rating
    Pre: Juice Shop running
    Data: rating null
    Steps: POST /api/Feedbacks
    Expected: 400 validation error
    """
    response = api.feedback("SQA no rating", None)
    assert response.status_code == 400
    assert "rating" in response.text.lower()


@pytest.mark.negative
def test_feedback_cannot_be_modified(api, customer):
    """TC-API-044 | PUT on feedback is blocked
    Pre: own feedback exists
    Data: new comment
    Steps: PUT /api/Feedbacks/{id}
    Expected: 401
    """
    feedback_id = api.feedback("SQA fixed", 3, customer.token,
                               UserId=customer.user_id).json()["data"]["id"]
    assert api.put(f"/api/Feedbacks/{feedback_id}", customer.token,
                   json={"comment": "changed"}).status_code == 401


@pytest.mark.positive
def test_review_create_read_edit(api, customer):
    """TC-API-045 | Product review life cycle
    Pre: logged-in customer
    Data: unique message on product 1
    Steps: PUT /rest/products/1/reviews; GET; PATCH /rest/products/reviews; GET
    Expected: 201; visible; edited text visible
    """
    message = f"SQA review {uuid.uuid4().hex}"
    created = api.put("/rest/products/1/reviews", customer.token,
                      json={"message": message, "author": customer.email})
    assert created.status_code == 201
    review = next(r for r in api.get("/rest/products/1/reviews").json()["data"] if r["message"] == message)
    edited = api.patch("/rest/products/reviews", customer.token,
                       json={"id": review["_id"], "message": message + " edited"})
    assert edited.status_code == 200 and edited.json()["modified"] == 1
    messages = [r["message"] for r in api.get("/rest/products/1/reviews").json()["data"]]
    assert message + " edited" in messages


@pytest.mark.positive
def test_wallet_starts_empty_and_needs_valid_card(api, customer):
    """TC-API-046 | Wallet rules
    Pre: new customer without cards
    Data: top-up with unknown payment id
    Steps: GET balance; PUT balance with paymentId 999999
    Expected: balance 0; top-up refused with 402; balance unchanged
    """
    assert api.get("/rest/wallet/balance", customer.token).json()["data"] == 0
    refused = api.put("/rest/wallet/balance", customer.token, json={"balance": 10, "paymentId": 999999})
    assert refused.status_code == 402
    assert api.get("/rest/wallet/balance", customer.token).json()["data"] == 0


@pytest.mark.negative
def test_order_history_needs_session(api):
    """TC-API-047 | Anonymous order history
    Pre: Juice Shop running
    Data: no token
    Steps: GET /rest/order-history
    Expected: error status and no order data
    """
    response = api.get("/rest/order-history")
    assert response.status_code >= 400
    assert '"orderId"' not in response.text
