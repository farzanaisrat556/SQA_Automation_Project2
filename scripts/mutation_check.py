"""Small, honest mutation check of Juice Shop's routes/basketItems.ts (quantity rules).

A "mutant" is a deliberate small code change. If our unit tests start failing (compared to an unmutated
baseline run), the mutant is KILLED = our tests notice that change. If not, it SURVIVED = a gap in the tests.
Tests marked [finding] may already fail in the baseline; only NEW failures count as kills.

The file is backed up first and always restored (also on Ctrl+C). It is applied to YOUR local source
checkout only (JUICE_SHOP_SOURCE_DIR). Do not run it while other work uses that folder.
Usage: python scripts/mutation_check.py
"""
from __future__ import annotations

import datetime as dt
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_unit_tests import OUT, find_source, run_node_tests  # noqa: E402

TARGET = "routes/basketItems.ts"
MUTANTS = [
    ("limit check >= becomes >", "product.limitPerUser >= quantity", "product.limitPerUser > quantity"),
    ("stock check >= becomes >", "product.quantity >= quantity", "product.quantity > quantity"),
    ("stock check >= becomes <=", "product.quantity >= quantity", "product.quantity <= quantity"),
    ("limit ignored when set", "!product.limitPerUser ||", "true ||"),
    ("deluxe bypass always on", "security.isDeluxe(req)", "true"),
    ("deluxe bypass removed", "|| security.isDeluxe(req)", ""),
    ("limit message gets wrong status", "res.status(400).json({ error: res.__('You can order", "res.status(200).json({ error: res.__('You can order"),
    ("stock message gets wrong status", "res.status(400).json({ error: res.__('We are out", "res.status(200).json({ error: res.__('We are out"),
]


def failures(junit: Path) -> set[str]:
    root = ET.parse(junit).getroot()
    return {case.get("name", "") for case in root.iter("testcase")
            if case.find("failure") is not None or case.find("error") is not None}


def run(source: Path, label: str) -> set[str]:
    junit = OUT / f"mutation_{label}_{dt.datetime.now():%H%M%S}.xml"
    run_node_tests(source, source / "test" / "sqa", junit, coverage=False)
    return failures(junit)


def main() -> int:
    source = find_source()
    OUT.mkdir(parents=True, exist_ok=True)
    target = source / TARGET
    backup = target.with_suffix(".ts.sqa-backup")
    original = target.read_text(encoding="utf-8")
    if backup.exists():
        raise SystemExit(f"{backup} exists from an interrupted run. Restore it over {target.name}, then delete it.")
    shutil.copy2(target, backup)
    rows = []
    try:
        print("Baseline run (no mutation)...")
        baseline = run(source, "baseline")
        for number, (name, old, new) in enumerate(MUTANTS, 1):
            if original.count(old) != 1:
                rows.append((number, name, "NOT APPLIED (code text not found exactly once)"))
                continue
            target.write_text(original.replace(old, new), encoding="utf-8")
            print(f"Mutant {number}: {name}")
            new_failures = run(source, f"m{number}") - baseline
            rows.append((number, name, f"KILLED by {len(new_failures)} test(s)" if new_failures else "SURVIVED"))
    finally:
        shutil.copy2(backup, target)
        backup.unlink(missing_ok=True)
    applied = [r for r in rows if not r[2].startswith("NOT")]
    killed = [r for r in applied if r[2].startswith("KILLED")]
    lines = [f"# Mutation check of {TARGET}", f"Run: {dt.datetime.now():%Y-%m-%d %H:%M}", "",
             "| # | Mutant | Result |", "|---|--------|--------|"]
    lines += [f"| {n} | {name} | {res} |" for n, name, res in rows]
    score = f"{100 * len(killed) / len(applied):.0f}%" if applied else "n/a"
    lines += ["", f"Mutation score: {len(killed)}/{len(applied)} applied mutants killed ({score}).",
              "Survivors point to missing tests; equivalent mutants (same behaviour) can also survive."]
    report = OUT / f"mutation_report_{dt.datetime.now():%Y%m%d_%H%M%S}.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines), f"\nSaved: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
