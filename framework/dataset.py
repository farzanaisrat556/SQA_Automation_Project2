"""Pure functions for the UCI Online Retail dataset: load, check, clean and derive test data.

The dataset is TEST DATA ONLY. OWASP Juice Shop has no feature that imports it.
Nothing here ever writes to the raw file.
"""
from __future__ import annotations

import hashlib
import random
from pathlib import Path

import pandas as pd

from framework.config import DATASET_DIR

SOURCE_PAGE = "https://archive.ics.uci.edu/dataset/352/online+retail"
DOWNLOAD_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
LICENCE = "CC BY 4.0"
CITATION = "Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33."
DOCUMENTED_ROWS = 541_909  # figure published on the UCI page; the analysis compares the real file against it

RAW_FILE = DATASET_DIR / "raw" / "Online Retail.xlsx"
PROCESSED_DIR = DATASET_DIR / "processed"
ANALYSIS_DIR = DATASET_DIR / "analysis"
CACHE_FILE = PROCESSED_DIR / "raw_cache.pkl"
CLEAN_FILE = PROCESSED_DIR / "online_retail_clean.csv"
REJECTED_FILE = PROCESSED_DIR / "online_retail_rejected.csv"
TESTDATA_FILE = PROCESSED_DIR / "testdata.json"

COLUMNS = ["InvoiceNo", "StockCode", "Description", "Quantity",
           "InvoiceDate", "UnitPrice", "CustomerID", "Country"]

#: Rows matching any of these rules are moved to the rejected file, with the reason.
REJECT_RULES = ["unparseable_number", "unparseable_date", "exact_duplicate", "missing_description",
                "cancellation", "non_positive_quantity", "non_positive_price"]
#: These are reported (and flagged) but the row is kept, because it can be a legitimate sale.
FLAG_RULES = ["missing_customer_id", "non_standard_stock_code", "quantity_outlier",
              "price_outlier", "unspecified_country"]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_raw(path: Path = RAW_FILE, use_cache: bool = True) -> pd.DataFrame:
    """Read the original workbook. Reading 500k+ rows from Excel is slow, so a cache is kept."""
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python scripts/prepare_dataset.py download")
    if use_cache and CACHE_FILE.exists() and CACHE_FILE.stat().st_mtime >= path.stat().st_mtime:
        return pd.read_pickle(CACHE_FILE)
    frame = pd.read_excel(path, dtype={"InvoiceNo": str, "StockCode": str})
    if use_cache:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        frame.to_pickle(CACHE_FILE)
    return frame


def missing_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in COLUMNS if column not in frame.columns]


def _blank(series: pd.Series) -> pd.Series:
    return series.isna() | (series.astype(str).str.strip() == "")


def iqr_bounds(values: pd.Series, k: float = 3.0) -> tuple[float, float]:
    """Tukey fences. k=3 marks only extreme values."""
    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    spread = q3 - q1
    return float(q1 - k * spread), float(q3 + k * spread)


def issue_masks(frame: pd.DataFrame) -> dict[str, pd.Series]:
    """One boolean column per data-quality rule (True = the row has the issue)."""
    absent = missing_columns(frame)
    if absent:
        raise ValueError(f"Missing required columns: {absent}")
    quantity = pd.to_numeric(frame["Quantity"], errors="coerce")
    price = pd.to_numeric(frame["UnitPrice"], errors="coerce")
    dates = pd.to_datetime(frame["InvoiceDate"], errors="coerce")
    invoice = frame["InvoiceNo"].astype(str).str.strip().str.upper()
    stock = frame["StockCode"].astype(str).str.strip()
    q_low, q_high = iqr_bounds(quantity[quantity > 0]) if (quantity > 0).any() else (0.0, 0.0)
    p_low, p_high = iqr_bounds(price[price > 0]) if (price > 0).any() else (0.0, 0.0)
    return {
        "unparseable_number": quantity.isna() | price.isna(),
        "unparseable_date": dates.isna(),
        "exact_duplicate": frame.duplicated(subset=COLUMNS, keep="first"),
        "missing_description": _blank(frame["Description"]),
        "cancellation": invoice.str.startswith("C"),
        "non_positive_quantity": quantity <= 0,
        "non_positive_price": price <= 0,
        "missing_customer_id": _blank(frame["CustomerID"]),
        "non_standard_stock_code": ~stock.str.fullmatch(r"\d{5}[A-Za-z]*"),
        "quantity_outlier": (quantity > q_high) | ((quantity > 0) & (quantity < q_low)),
        "price_outlier": (price > p_high) | ((price > 0) & (price < p_low)),
        "unspecified_country": frame["Country"].astype(str).str.strip().str.lower() == "unspecified",
    }


def clean(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (cleaned, rejected). The input frame is not modified.

    Every input row ends up in exactly one of the two outputs, so
    len(cleaned) + len(rejected) == len(frame).
    """
    masks = issue_masks(frame)
    reasons = pd.Series("", index=frame.index, dtype=object)
    for rule in REJECT_RULES:
        reasons = reasons.where(~masks[rule], reasons + rule + ";")
    rejected_rows = reasons != ""

    rejected = frame.loc[rejected_rows].copy()
    rejected["RejectReasons"] = reasons.loc[rejected_rows].str.rstrip(";")

    cleaned = frame.loc[~rejected_rows].copy()
    cleaned["Description"] = cleaned["Description"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    cleaned["Country"] = cleaned["Country"].astype(str).str.strip()
    cleaned["InvoiceDate"] = pd.to_datetime(cleaned["InvoiceDate"])
    cleaned["Quantity"] = pd.to_numeric(cleaned["Quantity"]).astype("int64")
    cleaned["UnitPrice"] = pd.to_numeric(cleaned["UnitPrice"]).astype("float64")
    cleaned["CustomerID"] = pd.to_numeric(cleaned["CustomerID"], errors="coerce").astype("Int64")
    for rule in FLAG_RULES:
        cleaned[f"flag_{rule}"] = masks[rule].loc[cleaned.index]
    cleaned["LineTotal"] = (cleaned["Quantity"] * cleaned["UnitPrice"]).round(2)
    return cleaned, rejected


def quality_report(frame: pd.DataFrame) -> dict:
    masks = issue_masks(frame)
    total = len(frame)
    quantity = pd.to_numeric(frame["Quantity"], errors="coerce")
    price = pd.to_numeric(frame["UnitPrice"], errors="coerce")
    cancelled = masks["cancellation"]
    descriptions_per_code = frame.dropna(subset=["Description"]).groupby("StockCode")["Description"].nunique()
    return {
        "rows": total,
        "documented_rows_on_uci_page": DOCUMENTED_ROWS,
        "columns": list(frame.columns),
        "dtypes": {c: str(t) for c, t in frame.dtypes.items()},
        "missing_values_per_column": {c: int(_blank(frame[c]).sum()) for c in frame.columns},
        "unique_values_per_column": {c: int(frame[c].nunique()) for c in frame.columns},
        "issues": {name: {"rows": int(mask.sum()),
                          "percent": round(float(mask.sum()) * 100 / total, 3) if total else 0.0,
                          "action": "rejected" if name in REJECT_RULES else "kept and flagged"}
                   for name, mask in masks.items()},
        "numeric_summary": {
            "Quantity": {k: float(v) for k, v in quantity.describe().items()},
            "UnitPrice": {k: float(v) for k, v in price.describe().items()},
        },
        "consistency": {
            "cancellations_with_positive_quantity": int((cancelled & (quantity > 0)).sum()),
            "non_cancellations_with_negative_quantity": int((~cancelled & (quantity < 0)).sum()),
            "stock_codes_with_more_than_one_description": int((descriptions_per_code > 1).sum()),
        },
    }


def derive_test_data(cleaned: pd.DataFrame, rejected: pd.DataFrame, seed: int = 352, size: int = 200) -> dict:
    """Deterministic subsets of genuine records, mapped only to fields Juice Shop really has."""
    rng = random.Random(seed)
    descriptions = sorted(cleaned["Description"].dropna().unique().tolist())
    countries = sorted(cleaned["Country"].dropna().unique().tolist())
    words = sorted({w for d in descriptions for w in str(d).split() if w.isalpha() and len(w) >= 3})
    quantities = cleaned["Quantity"]
    sample = rng.sample(descriptions, min(size, len(descriptions)))

    positive_invoices = cleaned.groupby("InvoiceNo").filter(lambda g: 2 <= g["StockCode"].nunique() <= 5)
    invoice_ids = sorted(positive_invoices["InvoiceNo"].unique().tolist())
    invoices = []
    for invoice in rng.sample(invoice_ids, min(10, len(invoice_ids))):
        lines = positive_invoices[positive_invoices["InvoiceNo"] == invoice].drop_duplicates("StockCode")
        invoices.append({"invoice_no": str(invoice),
                         "lines": [{"stock_code": str(r.StockCode), "quantity": int(r.Quantity)}
                                   for r in lines.itertuples()]})

    def records(frame: pd.DataFrame, count: int) -> list[dict]:
        if frame.empty:
            return []
        picked = frame.sample(min(count, len(frame)), random_state=seed)
        return [{"invoice_no": str(r.InvoiceNo), "stock_code": str(r.StockCode),
                 "description": None if pd.isna(r.Description) else str(r.Description),
                 "quantity": None if pd.isna(r.Quantity) else int(r.Quantity),
                 "unit_price": None if pd.isna(r.UnitPrice) else float(r.UnitPrice),
                 "country": str(r.Country),
                 "reason": getattr(r, "RejectReasons", "")}
                for r in picked.itertuples()]

    invalid = []
    for rule in REJECT_RULES:
        if not rejected.empty:
            invalid += records(rejected[rejected["RejectReasons"].str.contains(rule)], 5)

    return {
        "source": SOURCE_PAGE,
        "licence": LICENCE,
        "citation": CITATION,
        "seed": seed,
        "descriptions": sample,
        "longest_descriptions": sorted(descriptions, key=len, reverse=True)[:10],
        "shortest_descriptions": sorted(descriptions, key=len)[:10],
        "descriptions_with_special_characters":
            [d for d in descriptions if any(c in str(d) for c in "&'\"+/%#<>")][:40],
        "search_words": rng.sample(words, min(50, len(words))),
        "countries": countries,
        "quantity_profile": {"min": int(quantities.min()), "median": int(quantities.median()),
                             "p95": int(quantities.quantile(0.95)), "max": int(quantities.max())},
        "invoices": invoices,
        "valid_records": records(cleaned, size),
        "invalid_records": invalid,
    }
