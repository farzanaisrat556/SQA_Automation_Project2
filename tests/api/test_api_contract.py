"""Contract tests.

TC-API-048/049 use the OpenAPI file shipped with Juice Shop (swagger.yml, B2B orders).
TC-API-050 uses schemas we wrote from observed responses: they are stated assumptions, not
a published specification.
"""
import pytest
from jsonschema import Draft202012Validator, FormatChecker

pytestmark = pytest.mark.regression

# Transcribed from swagger.yml -> components.schemas.OrderConfirmation
ORDER_CONFIRMATION = {
    "type": "object",
    "required": ["cid", "orderNo", "paymentDue"],
    "properties": {"cid": {"type": "string"}, "orderNo": {"type": "string"},
                   "paymentDue": {"type": "string"}},
}

ASSUMED = {
    "/api/Products": {"type": "object", "required": ["status", "data"], "properties": {"data": {
        "type": "array", "minItems": 1, "items": {
            "type": "object", "required": ["id", "name", "description", "price", "image"],
            "properties": {"id": {"type": "integer"}, "name": {"type": "string"},
                           "price": {"type": "number"}}}}}},
    "/api/Quantitys": {"type": "object", "required": ["status", "data"], "properties": {"data": {
        "type": "array", "items": {"type": "object", "required": ["ProductId", "quantity"],
                                   "properties": {"ProductId": {"type": "integer"},
                                                  "quantity": {"type": "integer"}}}}}},
    "/rest/admin/application-version": {"type": "object", "required": ["version"],
                                        "properties": {"version": {"type": "string"}}},
}


def errors_of(schema, body):
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [error.message for error in validator.iter_errors(body)]


def test_b2b_order_matches_openapi(api, customer):
    """TC-API-048 | B2B order response follows the OpenAPI schema
    Pre: logged-in customer
    Data: cid SQA001
    Steps: POST /b2b/v2/orders
    Expected: 200 and body valid against OrderConfirmation; cid echoed
    """
    response = api.post("/b2b/v2/orders", customer.token, json={"cid": "SQA001", "orderLinesData": "[]"})
    assert response.status_code == 200
    assert errors_of(ORDER_CONFIRMATION, response.json()) == []
    assert response.json()["cid"] == "SQA001"


@pytest.mark.negative
def test_b2b_order_requires_bearer_token(api):
    """TC-API-049 | OpenAPI security requirement
    Pre: Juice Shop running
    Data: no token
    Steps: POST /b2b/v2/orders
    Expected: 401
    """
    assert api.post("/b2b/v2/orders", json={"cid": "SQA001"}).status_code == 401


@pytest.mark.parametrize("path", list(ASSUMED))
def test_response_schema(api, path):
    """TC-API-050 | Response structure (assumed schema)
    Pre: Juice Shop running
    Data: three public GET endpoints
    Steps: validate each body
    Expected: no schema violations
    """
    response = api.get(path)
    assert response.status_code == 200
    assert errors_of(ASSUMED[path], response.json()) == []
