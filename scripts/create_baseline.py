"""Save the current behaviour of your local Juice Shop as the regression baseline.

Run this ONCE against a freshly started, known-good instance, review the file, then keep it.
Usage: python scripts/create_baseline.py [--force]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402

from framework.api_client import JuiceShopClient  # noqa: E402
from framework.baseline import BASELINE_FILE, capture  # noqa: E402
from framework.config import load_settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace an existing baseline")
    args = parser.parse_args()
    if BASELINE_FILE.exists() and not args.force:
        print(f"A baseline already exists: {BASELINE_FILE}\nUse --force only if the change is intended.")
        return 1
    settings = load_settings()
    try:
        snapshot = capture(JuiceShopClient(settings.base_url, settings.http_timeout))
    except requests.RequestException as error:
        print(f"Cannot reach Juice Shop at {settings.base_url}: {type(error).__name__}. Start it first.")
        return 1
    snapshot["captured_at"] = dt.datetime.now().isoformat(timespec="seconds")
    BASELINE_FILE.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Baseline written to {BASELINE_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
