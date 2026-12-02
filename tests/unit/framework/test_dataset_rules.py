"""Unit tests for OUR data-cleaning code (framework/dataset.py).

These test the testing framework itself. They are NOT counted as Juice Shop unit tests
(those are in tests/unit/juice_shop/). The tiny frames below are hand-written fixtures,
not records from the UCI dataset. No application or dataset download is needed.
"""
import pandas as pd
import pytest

from framework import data_factory, dataset as ds
from framework.config import assert_authorized_target


def make_frame(**changes):
    row = {"InvoiceNo": "100001", "StockCode": "11111", "Description": "FIXTURE ITEM", "Quantity": 2,
           "InvoiceDate": "2011-01-05 10:00", "UnitPrice": 1.5, "CustomerID": 10000, "Country": "France"}
    row.update(changes)
    return pd.DataFrame([row])


def test_valid_row_is_kept_with_line_total():
    """TC-FWK-001 | A valid record survives cleaning
    Pre: none
    Data: one hand-written valid row
    Steps: call clean()
    Expected: 1 cleaned row, 0 rejected, LineTotal = quantity x price
    """
    cleaned, rejected = ds.clean(make_frame())
    assert len(cleaned) == 1 and rejected.empty
    assert cleaned.iloc[0]["LineTotal"] == pytest.approx(3.0)


@pytest.mark.parametrize("changes,reason", [
    ({"Quantity": 0}, "non_positive_quantity"),
    ({"Quantity": -1}, "non_positive_quantity"),
    ({"UnitPrice": 0}, "non_positive_price"),
    ({"UnitPrice": -0.01}, "non_positive_price"),
    ({"Description": None}, "missing_description"),
    ({"Description": "   "}, "missing_description"),
    ({"InvoiceNo": "C100001"}, "cancellation"),
    ({"InvoiceNo": "c100001"}, "cancellation"),
    ({"Quantity": "abc"}, "unparseable_number"),
    ({"InvoiceDate": "not a date"}, "unparseable_date"),
])
def test_invalid_rows_are_rejected_with_reason(changes, reason):
    """TC-FWK-002 | Invalid and boundary records are rejected with the right reason
    Pre: none
    Data: one row with a single defect per variant
    Steps: call clean()
    Expected: row moved to rejected and the reason recorded
    """
    cleaned, rejected = ds.clean(make_frame(**changes))
    assert cleaned.empty
    assert reason in rejected.iloc[0]["RejectReasons"]


def test_smallest_positive_values_are_accepted():
    """TC-FWK-003 | Lower boundary of quantity and price
    Pre: none
    Data: Quantity=1, UnitPrice=0.001
    Steps: call clean()
    Expected: accepted
    """
    cleaned, rejected = ds.clean(make_frame(Quantity=1, UnitPrice=0.001))
    assert len(cleaned) == 1 and rejected.empty


def test_exact_duplicate_keeps_first_copy_only():
    """TC-FWK-004 | Duplicate handling and record reconciliation
    Pre: none
    Data: the same row twice
    Steps: call clean()
    Expected: 1 cleaned + 1 rejected = 2 input rows
    """
    frame = pd.concat([make_frame(), make_frame()], ignore_index=True)
    cleaned, rejected = ds.clean(frame)
    assert (len(cleaned), len(rejected)) == (1, 1)
    assert "exact_duplicate" in rejected.iloc[0]["RejectReasons"]


def test_missing_customer_is_flagged_not_removed():
    """TC-FWK-005 | Missing CustomerID is flagged and the sale kept
    Pre: none
    Data: CustomerID empty
    Steps: call clean()
    Expected: row kept, flag_missing_customer_id is True
    """
    cleaned, _ = ds.clean(make_frame(CustomerID=None))
    assert bool(cleaned.iloc[0]["flag_missing_customer_id"])


def test_cleaning_does_not_modify_input():
    """TC-FWK-006 | Raw data stays untouched
    Pre: none
    Data: row with untrimmed text
    Steps: copy the frame, call clean(), compare
    Expected: input frame unchanged, output text trimmed
    """
    frame = make_frame(Description="  TWO   SPACES  ")
    before = frame.copy(deep=True)
    cleaned, _ = ds.clean(frame)
    pd.testing.assert_frame_equal(frame, before)
    assert cleaned.iloc[0]["Description"] == "TWO SPACES"


def test_missing_column_raises():
    """TC-FWK-007 | Exception handling for a wrong file structure
    Pre: none
    Data: frame without UnitPrice
    Steps: call issue_masks()
    Expected: ValueError naming the column
    """
    with pytest.raises(ValueError, match="UnitPrice"):
        ds.issue_masks(make_frame().drop(columns=["UnitPrice"]))


def test_load_raw_reports_missing_file(tmp_path):
    """TC-FWK-008 | Clear error when the dataset was not downloaded
    Pre: none
    Data: path that does not exist
    Steps: call load_raw()
    Expected: FileNotFoundError with the download command
    """
    with pytest.raises(FileNotFoundError, match="prepare_dataset"):
        ds.load_raw(tmp_path / "absent.xlsx")


def test_load_raw_uses_excel_reader(tmp_path, monkeypatch):
    """TC-FWK-009 | Dependency isolation with a mock
    Pre: none
    Data: empty placeholder file; pandas.read_excel replaced by a fake
    Steps: call load_raw(use_cache=False)
    Expected: reader called once with text types for the two code columns
    """
    path = tmp_path / "x.xlsx"
    path.write_bytes(b"")
    calls = []
    monkeypatch.setattr(ds.pd, "read_excel", lambda p, dtype: calls.append((p, dtype)) or make_frame())
    ds.load_raw(path, use_cache=False)
    assert calls == [(path, {"InvoiceNo": str, "StockCode": str})]


@pytest.mark.parametrize("url", ["https://demo.owasp-juice.shop", "http://example.com:3000",
                                 "http://127.0.0.1.example.com"])
def test_public_targets_are_refused(url, monkeypatch):
    """TC-FWK-010 | Safety guard blocks non-local targets
    Pre: SQA_AUTHORIZED_HOST not set
    Data: public or look-alike addresses
    Steps: call assert_authorized_target()
    Expected: ValueError
    """
    monkeypatch.delenv("SQA_AUTHORIZED_HOST", raising=False)
    with pytest.raises(ValueError):
        assert_authorized_target(url)


@pytest.mark.parametrize("discount", [9, 100, -10])
def test_coupon_helper_rejects_wrong_length(discount):
    """TC-FWK-011 | Coupon helper boundary
    Pre: none
    Data: one-digit, three-digit and negative discounts
    Steps: call coupon()
    Expected: ValueError
    """
    with pytest.raises(ValueError):
        data_factory.coupon(discount)
