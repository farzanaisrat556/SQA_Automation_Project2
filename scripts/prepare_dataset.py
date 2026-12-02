"""Download, analyse, clean and sample the UCI Online Retail dataset.

Usage (from the project folder):
    python scripts/prepare_dataset.py all
    python scripts/prepare_dataset.py download | analyze | clean | testdata
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import requests  # noqa: E402

from framework import dataset as ds  # noqa: E402


def download(force: bool = False) -> None:
    ds.RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    if ds.RAW_FILE.exists() and not force:
        print(f"Raw file already present, not overwriting: {ds.RAW_FILE}")
    else:
        print(f"Downloading from the official UCI address:\n  {ds.DOWNLOAD_URL}")
        response = requests.get(ds.DOWNLOAD_URL, timeout=300)
        response.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".xlsx")]
            if not names:
                raise SystemExit(f"No .xlsx file inside the download. Contents: {archive.namelist()}")
            ds.RAW_FILE.write_bytes(archive.read(names[0]))
    record = {
        "source_page": ds.SOURCE_PAGE, "download_url": ds.DOWNLOAD_URL, "licence": ds.LICENCE,
        "citation": ds.CITATION, "recorded_at": dt.datetime.now().isoformat(timespec="seconds"),
        "file": ds.RAW_FILE.name, "bytes": ds.RAW_FILE.stat().st_size, "sha256": ds.sha256_of(ds.RAW_FILE),
    }
    checksum = ds.RAW_FILE.parent / "checksum.json"
    if checksum.exists():
        previous = json.loads(checksum.read_text(encoding="utf-8"))
        if previous["sha256"] != record["sha256"]:
            raise SystemExit("The raw file differs from the one recorded earlier. Delete it and download again.")
        print("Raw file checksum matches the first recorded value.")
        return
    checksum.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"Saved {ds.RAW_FILE} ({record['bytes']:,} bytes). Checksum recorded in {checksum.name}.")


def analyze() -> None:
    report = ds.quality_report(ds.load_raw())
    ds.ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    (ds.ANALYSIS_DIR / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = ["# Dataset quality report (generated from your downloaded file)", "",
             f"Generated: {dt.datetime.now():%Y-%m-%d %H:%M}", "",
             f"- Rows in file: {report['rows']:,}",
             f"- Rows stated on the UCI page: {report['documented_rows_on_uci_page']:,}", "",
             "## Missing values per column", "", "| Column | Missing | Unique | Type |", "|---|---:|---:|---|"]
    for column in report["columns"]:
        lines.append(f"| {column} | {report['missing_values_per_column'][column]:,} | "
                     f"{report['unique_values_per_column'][column]:,} | {report['dtypes'][column]} |")
    lines += ["", "## Data-quality rules", "", "| Rule | Rows | % | Action |", "|---|---:|---:|---|"]
    for name, info in report["issues"].items():
        lines.append(f"| {name} | {info['rows']:,} | {info['percent']} | {info['action']} |")
    lines += ["", "One row can match several rules, so the rows column does not add up to the file total.",
              "", "## Consistency checks", ""]
    lines += [f"- {k.replace('_', ' ')}: {v:,}" for k, v in report["consistency"].items()]
    lines += ["", "## Numeric summary", ""]
    for name, summary in report["numeric_summary"].items():
        lines.append(f"- **{name}**: " + ", ".join(f"{k}={v:,.2f}" for k, v in summary.items()))
    (ds.ANALYSIS_DIR / "quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pd.ExcelWriter(ds.ANALYSIS_DIR / "quality_report.xlsx", engine="openpyxl") as writer:
        pd.DataFrame([{"rule": k, **v} for k, v in report["issues"].items()]).to_excel(
            writer, sheet_name="Rules", index=False)
        pd.DataFrame({"missing": report["missing_values_per_column"],
                      "unique": report["unique_values_per_column"],
                      "dtype": report["dtypes"]}).to_excel(writer, sheet_name="Columns")
        pd.DataFrame(report["numeric_summary"]).to_excel(writer, sheet_name="Numeric")
        pd.DataFrame([report["consistency"]]).T.to_excel(writer, sheet_name="Consistency", header=["rows"])
    print(f"Quality report written to {ds.ANALYSIS_DIR}")


def clean() -> None:
    raw = ds.load_raw()
    cleaned, rejected = ds.clean(raw)
    ds.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(ds.CLEAN_FILE, index=False, encoding="utf-8")
    rejected.to_csv(ds.REJECTED_FILE, index=False, encoding="utf-8")
    print(f"Raw rows      : {len(raw):,}\nCleaned rows  : {len(cleaned):,}\nRejected rows : {len(rejected):,}")
    print(f"Reconciles    : {len(cleaned) + len(rejected) == len(raw)}")


def testdata() -> None:
    if not ds.CLEAN_FILE.exists():
        raise SystemExit("Run the 'clean' step first.")
    kinds = {"InvoiceNo": str, "StockCode": str}
    cleaned = pd.read_csv(ds.CLEAN_FILE, dtype=kinds, low_memory=False)
    rejected = pd.read_csv(ds.REJECTED_FILE, dtype=kinds, low_memory=False)
    data = ds.derive_test_data(cleaned, rejected)
    ds.TESTDATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Test data written to {ds.TESTDATA_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["download", "analyze", "clean", "testdata", "all"])
    parser.add_argument("--force", action="store_true", help="download again even if the raw file exists")
    args = parser.parse_args()
    steps = ["download", "analyze", "clean", "testdata"] if args.step == "all" else [args.step]
    for step in steps:
        print(f"\n=== {step} ===")
        if step == "download":
            if args.force:
                (ds.RAW_FILE.parent / "checksum.json").unlink(missing_ok=True)
            download(args.force)
        else:
            {"analyze": analyze, "clean": clean, "testdata": testdata}[step]()


if __name__ == "__main__":
    main()
