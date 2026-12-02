"""Regression testing: compare today's behaviour with a baseline YOU captured earlier.

    python scripts/create_baseline.py      (once, on a known-good instance)
    python -m pytest tests/regression      (after any change)

The full regression suite is every test marked `regression`:  python -m pytest -m regression
"""
import json

import pytest

from framework.baseline import BASELINE_FILE, capture

pytestmark = pytest.mark.regression


@pytest.fixture(scope="module")
def baseline():
    if not BASELINE_FILE.exists():
        pytest.skip("BLOCKED: no baseline yet (python scripts/create_baseline.py)")
    return json.loads(BASELINE_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def current(api, baseline):
    return capture(api)


@pytest.mark.parametrize("key", [
    "version", "products", "product_fields", "delivery_methods", "security_question_count", "status_codes",
])
def test_behaviour_unchanged(baseline, current, key):
    """TC-REG-001 | Compare with the saved baseline
    Pre: baseline captured; Juice Shop running (restart it first to reset data)
    Data: version, catalogue, product fields, delivery methods, question count, status codes
    Steps: capture again and compare
    Expected: identical; any difference must be explained or reported
    """
    assert current[key] == baseline[key]
