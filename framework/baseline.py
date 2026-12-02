"""Capture the stable, observable behaviour of an instance so that later runs can be compared to it."""
from __future__ import annotations

from framework.api_client import JuiceShopClient
from framework.config import PROJECT_ROOT

BASELINE_FILE = PROJECT_ROOT / "tests" / "regression" / "baseline.json"


def capture(api: JuiceShopClient) -> dict:
    """Read-only. Stock levels and other values that normal use changes are left out."""

    def data(path: str):
        response = api.get(path)
        response.raise_for_status()
        return response.json()["data"]

    products = data("/api/Products")
    probes = {
        "GET /": api.get("/").status_code,
        "GET /api/Products/1": api.get("/api/Products/1").status_code,
        "GET /api/Products/999999": api.get("/api/Products/999999").status_code,
        "GET /rest/basket/1 (anonymous)": api.get("/rest/basket/1").status_code,
        "GET /api/Users (anonymous)": api.get("/api/Users").status_code,
        "POST /rest/user/login (wrong)": api.login("nobody@example.test", "wrong").status_code,
    }
    return {
        "version": api.get("/rest/admin/application-version").json()["version"],
        "products": sorted(({"id": p["id"], "name": p["name"], "price": p["price"]} for p in products),
                           key=lambda p: p["id"]),
        "product_fields": sorted(products[0].keys()),
        "delivery_methods": sorted(({"name": d["name"], "price": d["price"], "eta": d["eta"]}
                                    for d in data("/api/Deliverys")), key=lambda d: d["name"]),
        "security_question_count": len(data("/api/SecurityQuestions")),
        "status_codes": probes,
    }
