"""A thin HTTP client for the real Juice Shop endpoints, with redacted request logging.

No cookie jar is used on purpose: every request is authenticated only by what the test passes in,
so an "anonymous" request really is anonymous.
"""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import quote

import requests

SENSITIVE_KEYS = {
    "password", "passwordrepeat", "token", "tmptoken", "authorization", "cookie", "cardnum",
    "securityanswer", "answer", "current", "new", "repeat", "totpsecret", "deluxetoken",
}
_JWT = re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]*")
_QUERY_SECRET = re.compile(r"([?&](?:current|new|repeat|password)=)[^&]*", re.IGNORECASE)


def redact(value: Any) -> Any:
    """Remove passwords, tokens and card numbers before anything is written to evidence files."""
    if isinstance(value, dict):
        return {k: ("***" if str(k).lower() in SENSITIVE_KEYS else redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _QUERY_SECRET.sub(r"\1***", _JWT.sub("***JWT***", value))
    return value


def _redact_text(text: str | bytes | None, limit: int = 1500) -> str:
    if text is None:
        return ""
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    try:
        text = json.dumps(redact(json.loads(text)), ensure_ascii=False)
    except (ValueError, TypeError):
        text = redact(text)
    return text[:limit]


class JuiceShopClient:
    #: Shared exchange log; conftest clears it before each test and saves it when a test fails.
    log: list[dict] = []

    def __init__(self, base_url: str, timeout: float = 15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def request(self, method: str, path: str, token: str | None = None, **kwargs) -> requests.Response:
        headers = dict(kwargs.pop("headers", None) or {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        kwargs.setdefault("timeout", self.timeout)
        response = requests.request(method, self.base_url + path, headers=headers, **kwargs)
        self.log.append({
            "method": method,
            "url": redact(response.request.url),
            "request_headers": redact(dict(response.request.headers)),
            "request_body": _redact_text(response.request.body),
            "status": response.status_code,
            "response_headers": redact(dict(response.headers)),
            "response_body": _redact_text(response.text),
            "elapsed_ms": round(response.elapsed.total_seconds() * 1000, 1),
        })
        del self.log[:-40]
        return response

    def get(self, path, token=None, **kw):
        return self.request("GET", path, token, **kw)

    def post(self, path, token=None, **kw):
        return self.request("POST", path, token, **kw)

    def put(self, path, token=None, **kw):
        return self.request("PUT", path, token, **kw)

    def patch(self, path, token=None, **kw):
        return self.request("PATCH", path, token, **kw)

    def delete(self, path, token=None, **kw):
        return self.request("DELETE", path, token, **kw)

    # ---- real Juice Shop operations -------------------------------------------------------
    def register(self, email: Any, password: Any, **extra):
        body = {"email": email, "password": password, "passwordRepeat": password, **extra}
        return self.post("/api/Users", json=body)

    def login(self, email: Any, password: Any):
        return self.post("/rest/user/login", json={"email": email, "password": password})

    def search(self, term: str):
        return self.get("/rest/products/search?q=" + quote(term, safe=""))

    def basket(self, basket_id: int, token: str | None):
        return self.get(f"/rest/basket/{basket_id}", token)

    def add_to_basket(self, token: str | None, basket_id: Any, product_id: Any, quantity: Any = 1):
        return self.post("/api/BasketItems", token,
                         json={"ProductId": product_id, "BasketId": str(basket_id), "quantity": quantity})

    def captcha(self) -> dict:
        response = self.get("/rest/captcha")
        response.raise_for_status()
        return response.json()

    def feedback(self, comment: Any, rating: Any, token: str | None = None, **extra):
        """Submit feedback and solve the arithmetic CAPTCHA that the endpoint requires."""
        captcha = self.captcha()
        body = {"comment": comment, "rating": rating,
                "captchaId": captcha["captchaId"], "captcha": captcha["answer"], **extra}
        return self.post("/api/Feedbacks", token, json=body)

    def checkout(self, token: str, basket_id: int, address_id: int, payment_id: Any, delivery_id: int = 1):
        details = {"paymentId": str(payment_id), "addressId": str(address_id), "deliveryMethodId": delivery_id}
        return self.post(f"/rest/basket/{basket_id}/checkout", token,
                         json={"orderDetails": details}, timeout=60)
