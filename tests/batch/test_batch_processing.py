"""Batch testing: many records driven through single-record endpoints.

Juice Shop has NO bulk import for these records, so "batch" here means a client-side batch run
by this test project. It checks counts, partial-failure behaviour and record integrity.
Record values come from the prepared UCI Online Retail data (see DatasetDocumentation.md);
the batches are reported as BLOCKED until `python scripts/prepare_dataset.py all` has been run.

Size: BATCH_SIZE environment variable, default 25.
"""
import json
import os
import re
import uuid

import pytest

from framework import data_factory
from framework import dataset as ds
from framework.accounts import basket_lines, catalogue

pytestmark = [pytest.mark.dataset, pytest.mark.slow]

BATCH_SIZE = max(1, min(int(os.getenv("BATCH_SIZE", "25")), 200))
PLAIN_TEXT = re.compile(r"^[A-Za-z0-9 ,.\-]+$")


@pytest.fixture(scope="module")
def testdata():
    if not ds.TESTDATA_FILE.exists():
        pytest.skip("BLOCKED: test data not prepared (python scripts/prepare_dataset.py all)")
    return json.loads(ds.TESTDATA_FILE.read_text(encoding="utf-8"))


def plain_descriptions(testdata, count):
    """Descriptions without characters that the HTML sanitiser would legitimately rewrite."""
    rows = [str(d).strip()[:100] for d in testdata["descriptions"] if PLAIN_TEXT.match(str(d).strip())]
    if len(rows) < count:
        pytest.skip(f"BLOCKED: only {len(rows)} plain descriptions available, {count} needed")
    return rows[:count]


def test_feedback_batch_is_stored_completely(api, testdata):
    """TC-BAT-001 | Submit a batch of feedback comments
    Pre: prepared dataset
    Data: BATCH_SIZE product descriptions
    Steps: POST one feedback per record; read each back from the list
    Expected: every record accepted and stored unchanged; no record lost
    """
    marker = uuid.uuid4().hex[:6]
    sent = {}
    failures = []
    for number, text in enumerate(plain_descriptions(testdata, BATCH_SIZE)):
        comment = f"{marker}-{number} {text}"
        response = api.feedback(comment, number % 5 + 1)
        if response.status_code == 201:
            sent[response.json()["data"]["id"]] = comment
        else:
            failures.append((number, response.status_code))
    assert not failures, f"refused records: {failures}"
    stored = {row["id"]: row["comment"] for row in api.get("/api/Feedbacks").json()["data"]}
    missing_or_changed = [key for key, value in sent.items() if stored.get(key) != value]
    assert not missing_or_changed, f"{len(missing_or_changed)} of {len(sent)} records missing or changed"


def test_mixed_batch_isolates_invalid_records(api, customer):
    """TC-BAT-002 | Valid and invalid address records in one batch
    Pre: logged-in customer; prepared countries
    Data: alternating valid records and records with an invalid mobile number
    Steps: POST each record
    Expected: valid ones 201, invalid ones 400, stored count equals the valid count
    """
    if not ds.TESTDATA_FILE.exists():
        pytest.skip("BLOCKED: test data not prepared (python scripts/prepare_dataset.py all)")
    countries = json.loads(ds.TESTDATA_FILE.read_text(encoding="utf-8"))["countries"]
    wrong = []
    valid_count = 0
    for number in range(BATCH_SIZE):
        valid = number % 2 == 0
        valid_count += valid
        body = data_factory.address(country=countries[number % len(countries)],
                                    fullName=f"Batch {number}",
                                    mobileNum=1712345678 if valid else 1)
        status = api.post("/api/Addresss", customer.token, json=body).status_code
        if status != (201 if valid else 400):
            wrong.append((number, valid, status))
    assert not wrong, f"(record, expected valid, status): {wrong}"
    stored = api.get("/api/Addresss", customer.token).json()["data"]
    assert len(stored) == valid_count


def test_invoice_batch_quantities(api, customer, testdata):
    """TC-BAT-003 | Basket batch shaped like real invoices
    Pre: logged-in customer; prepared invoices
    Data: number of lines and quantities of one dataset invoice (quantities capped to stock)
    Steps: map each line to a distinct unlimited Juice Shop product; add all; read basket
    Expected: basket holds exactly the lines and quantities that were sent.
    Note: UCI stock codes do not exist in Juice Shop; only the invoice SHAPE is reused.
    """
    available = [p for p in catalogue(api) if p["limit"] is None and p["quantity"] >= 5]
    invoice = next((i for i in testdata["invoices"] if len(i["lines"]) <= len(available)), None)
    if invoice is None:
        pytest.skip("BLOCKED: not enough unlimited products in stock for any prepared invoice")
    expected = {}
    for line, product in zip(invoice["lines"], available):
        quantity = max(1, min(line["quantity"], product["quantity"]))
        response = api.add_to_basket(customer.token, customer.basket_id, product["id"], quantity)
        assert response.status_code == 200, f"line {line['stock_code']}: {response.status_code}"
        expected[product["id"]] = quantity
    assert basket_lines(api, customer) == expected


def test_duplicate_records_in_a_batch(api, testdata):
    """TC-BAT-004 | The same account record submitted repeatedly
    Pre: prepared dataset (used for the batch size only)
    Data: one account record sent five times
    Steps: POST /api/Users five times
    Expected: first accepted, the other four refused with 400
    """
    email, password = data_factory.unique_email(), data_factory.strong_password()
    statuses = [api.register(email, password).status_code for _ in range(5)]
    assert statuses == [201, 400, 400, 400, 400]


def test_batch_search_processes_every_record(api, testdata):
    """TC-BAT-005 | Search batch from dataset words
    Pre: prepared dataset
    Data: up to BATCH_SIZE words from product descriptions
    Steps: search each word
    Expected: every request returns 200 with a list; processed count equals input count
    """
    words = testdata["search_words"][:BATCH_SIZE]
    statuses = {}
    for word in words:
        response = api.search(word)
        statuses[word] = response.status_code
        if response.status_code == 200:
            assert isinstance(response.json()["data"], list)
    assert len(statuses) == len(set(words))
    assert set(statuses.values()) == {200}, {w: s for w, s in statuses.items() if s != 200}


def test_special_character_batch_does_not_crash(api, testdata):
    """TC-BAT-006 | Descriptions with special characters
    Pre: prepared dataset
    Data: real descriptions containing & ' " + / % # < >
    Steps: submit each as a feedback comment
    Expected: no server error (5xx) for any record and the server still answers.
    (The sanitiser may rewrite such characters, so equality is not required here.)
    """
    records = testdata["descriptions_with_special_characters"][:BATCH_SIZE]
    if not records:
        pytest.skip("BLOCKED: prepared data has no special-character descriptions")
    errors = [(text, status) for text in records
              if (status := api.feedback(str(text)[:160], 3).status_code) >= 500]
    assert not errors, errors
    assert api.get("/rest/admin/application-version").status_code == 200
