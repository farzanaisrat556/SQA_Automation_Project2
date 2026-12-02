"""Data-quality tests on the REAL downloaded UCI Online Retail file.

This is validation of test data. It does not test Juice Shop.
Run `python scripts/prepare_dataset.py all` first; otherwise these tests report BLOCKED.
"""
import json

import numpy as np
import pandas as pd
import pytest

from framework import dataset as ds

pytestmark = pytest.mark.dataset


@pytest.fixture(scope="module")
def raw():
    if not ds.RAW_FILE.exists():
        pytest.skip("BLOCKED: dataset not downloaded (python scripts/prepare_dataset.py all)")
    return ds.load_raw()


@pytest.fixture(scope="module")
def result(raw):
    return ds.clean(raw)


def test_schema_matches_documentation(raw):
    """TC-DQ-001 | Column names match the UCI description
    Pre: dataset downloaded
    Data: raw file
    Steps: compare columns
    Expected: exactly the eight documented columns
    """
    assert list(raw.columns) == ds.COLUMNS


def test_record_count_matches_documentation(raw):
    """TC-DQ-002 | Record count
    Pre: dataset downloaded
    Data: raw file
    Steps: count rows
    Expected: 541,909 rows as published on the UCI page
    """
    assert len(raw) == ds.DOCUMENTED_ROWS


@pytest.mark.parametrize("column", ds.COLUMNS)
def test_no_missing_values_as_documented(raw, column):
    """TC-DQ-003 | Completeness against the published claim
    Pre: dataset downloaded
    Data: every column
    Steps: count blank values
    Expected: zero, because the UCI page states there are no missing values.
    A failure is a data-quality finding about the dataset (not a Juice Shop defect).
    """
    missing = int(ds._blank(raw[column]).sum())
    assert missing == 0, f"{column}: {missing:,} missing values"


def test_no_exact_duplicates(raw):
    """TC-DQ-004 | Uniqueness
    Pre: dataset downloaded
    Data: raw file
    Steps: count fully duplicated rows
    Expected: none. A failure is a dataset finding.
    """
    count = int(raw.duplicated(keep="first").sum())
    assert count == 0, f"{count:,} duplicated rows"


def test_quantity_is_integer_and_price_is_numeric(raw):
    """TC-DQ-005 | Data types
    Pre: dataset downloaded
    Data: Quantity, UnitPrice
    Steps: check pandas types
    Expected: integer quantity and numeric price
    """
    assert pd.api.types.is_integer_dtype(raw["Quantity"])
    assert pd.api.types.is_numeric_dtype(raw["UnitPrice"])


def test_invoice_number_format(raw):
    """TC-DQ-006 | Format validity of InvoiceNo
    Pre: dataset downloaded
    Data: InvoiceNo
    Steps: match against 6 digits with optional leading C
    Expected: every value matches. A failure lists the unusual values.
    """
    values = raw["InvoiceNo"].astype(str)
    bad = values[~values.str.fullmatch(r"[Cc]?\d{6}")]
    assert bad.empty, f"{len(bad):,} unusual invoice numbers, e.g. {bad.unique()[:5].tolist()}"


def test_invoice_dates_in_documented_period(raw):
    """TC-DQ-007 | Date range
    Pre: dataset downloaded
    Data: InvoiceDate
    Steps: find minimum and maximum
    Expected: between 1 Dec 2010 and 9 Dec 2011 inclusive
    """
    dates = pd.to_datetime(raw["InvoiceDate"])
    assert dates.min() >= pd.Timestamp("2010-12-01")
    assert dates.max() < pd.Timestamp("2011-12-10")


def test_cancellations_have_negative_quantity(raw):
    """TC-DQ-008 | Business consistency rule
    Pre: dataset downloaded
    Data: cancelled invoices
    Steps: check quantity sign
    Expected: all cancellation lines are negative
    """
    cancelled = raw[raw["InvoiceNo"].astype(str).str.upper().str.startswith("C")]
    assert (cancelled["Quantity"] < 0).all()


def test_cleaning_reconciles_record_counts(raw, result):
    """TC-DQ-009 | No record is lost or invented by cleaning
    Pre: dataset downloaded
    Data: raw, cleaned, rejected
    Steps: add the counts and compare indexes
    Expected: cleaned + rejected = raw, without overlap
    """
    cleaned, rejected = result
    assert len(cleaned) + len(rejected) == len(raw)
    assert cleaned.index.intersection(rejected.index).empty


def test_cleaned_data_satisfies_rules(result):
    """TC-DQ-010 | Validation of the cleaned copy
    Pre: dataset downloaded
    Data: cleaned frame
    Steps: re-check every rejection rule
    Expected: positive quantity and price, no blank description, no cancellations, no duplicates
    """
    cleaned, _ = result
    assert (cleaned["Quantity"] > 0).all()
    assert (cleaned["UnitPrice"] > 0).all()
    assert not ds._blank(cleaned["Description"]).any()
    assert not cleaned["InvoiceNo"].astype(str).str.upper().str.startswith("C").any()
    assert not cleaned.duplicated(subset=ds.COLUMNS).any()


def test_every_rejected_row_has_a_reason(result):
    """TC-DQ-011 | Traceability
    Pre: dataset downloaded
    Data: rejected frame
    Steps: inspect RejectReasons
    Expected: never empty and only known rule names
    """
    _, rejected = result
    reasons = set(";".join(rejected["RejectReasons"].unique()).split(";")) - {""}
    assert (rejected["RejectReasons"] != "").all()
    assert reasons <= set(ds.REJECT_RULES)


def test_line_totals_are_consistent(result):
    """TC-DQ-012 | Derived value consistency
    Pre: dataset downloaded
    Data: cleaned frame
    Steps: recompute quantity x price
    Expected: LineTotal matches to the rounding used
    """
    cleaned, _ = result
    expected = (cleaned["Quantity"] * cleaned["UnitPrice"]).round(2)
    assert np.allclose(cleaned["LineTotal"], expected)


def test_outliers_are_reported(raw):
    """TC-DQ-013 | Outlier identification
    Pre: dataset downloaded
    Data: Quantity and UnitPrice
    Steps: apply 3 x IQR fences
    Expected: the extreme minimum or maximum quantity is among the flagged or rejected rows
    """
    masks = ds.issue_masks(raw)
    largest = raw["Quantity"].idxmax()
    smallest = raw["Quantity"].idxmin()
    assert masks["quantity_outlier"][largest]
    assert masks["non_positive_quantity"][smallest]


def test_generated_test_data_traces_to_source(result):
    """TC-DQ-014 | Test inputs come from genuine records
    Pre: testdata.json generated
    Data: dataset/processed/testdata.json
    Steps: look up sampled descriptions and countries in the cleaned data
    Expected: all present
    """
    if not ds.TESTDATA_FILE.exists():
        pytest.skip("BLOCKED: test data not generated")
    data = json.loads(ds.TESTDATA_FILE.read_text(encoding="utf-8"))
    cleaned, _ = result
    assert set(data["descriptions"]) <= set(cleaned["Description"])
    assert set(data["countries"]) <= set(cleaned["Country"])
