"""Run the Juice Shop unit and path tests (TypeScript) inside a Juice Shop SOURCE checkout.

The test files are copied to <source>/test/sqa, executed with Juice Shop's own runner
(node:test + tsx), measured with c8, and then removed. Application files are not changed.

Needs JUICE_SHOP_SOURCE_DIR in .env (see application/juice_shop_setup.md).
"""
from __future__ import annotations

import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from framework.config import TARGET_VERSION, load_settings  # noqa: E402

TESTS = ROOT / "tests" / "unit" / "juice_shop"
OUT = ROOT / "reports" / "unit"
COVERED = ["lib/insecurity.ts", "lib/utils.ts", "routes/basketItems.ts", "routes/delivery.ts",
           "routes/address.ts", "routes/payment.ts", "routes/coupon.ts", "routes/search.ts",
           "routes/changePassword.ts"]


def find_source() -> Path:
    configured = load_settings().juice_shop_source
    if not configured:
        raise SystemExit("Set JUICE_SHOP_SOURCE_DIR in .env to your Juice Shop source folder.")
    source = Path(configured)
    needed = [source / "package.json", source / "lib" / "insecurity.ts", source / "node_modules" / "tsx"]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise SystemExit("The source folder is not ready. Missing:\n  " + "\n  ".join(missing)
                         + "\nSee application/juice_shop_setup.md, section 'Source checkout for unit tests'.")
    version = (source / "package.json").read_text(encoding="utf-8")
    if f'"version": "{TARGET_VERSION}"' not in version:
        print(f"WARNING: the source checkout is not version {TARGET_VERSION}. Record this in your report.")
    return source


def run_node_tests(source: Path, destination: Path, junit: Path, coverage: bool) -> int:
    """Copy the tests into the checkout, run them, and always remove the copy again."""
    npx = shutil.which("npx")
    node = shutil.which("node")
    if not node or not npx:
        raise SystemExit("node and npx must be on PATH. Install Node.js 22 or 24 LTS.")
    if destination.exists():
        raise SystemExit(f"{destination} already exists. Delete it if it is left over from an interrupted run.")
    shutil.copytree(TESTS, destination)
    try:
        files = [p.relative_to(source).as_posix() for p in sorted(destination.glob("*.test.ts"))]
        command = [node, "--import", "./test/server/helpers/test-env.mjs", "--import", "tsx", "--test",
                   "--test-force-exit",
                   "--test-reporter=spec", "--test-reporter-destination=stdout",
                   "--test-reporter=junit", f"--test-reporter-destination={junit}", *files]
        if coverage:
            includes = [f"--include={name}" for name in COVERED]
            command = [npx, "--yes", "c8@10", "--reporter=text", "--reporter=html",
                       "--reporter=json-summary", f"--reports-dir={OUT / 'coverage'}", "--all=false",
                       *includes, "--exclude=test/**", *command]
        return subprocess.run(command, cwd=source).returncode
    finally:
        shutil.rmtree(destination, ignore_errors=True)


def main() -> int:
    coverage = "--no-coverage" not in sys.argv
    source = find_source()
    OUT.mkdir(parents=True, exist_ok=True)
    junit = OUT / f"juice_shop_unit_{dt.datetime.now():%Y%m%d_%H%M%S}.xml"
    code = run_node_tests(source, source / "test" / "sqa", junit, coverage)
    print(f"\nJUnit results : {junit}")
    if coverage:
        print(f"Coverage      : {OUT / 'coverage' / 'index.html'}")
    print("A non-zero exit code is expected if any test failed (including [finding] probes).")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
