"""Shared fixtures and automatic, genuine result recording for every pytest run.

Every real run writes evidence/execution_records/run_<timestamp>.json.
Nothing is written for `--collect-only`.
"""
from __future__ import annotations

import datetime as dt
import json
import platform
import re

import pytest
import requests

from framework.accounts import register_customer
from framework.api_client import JuiceShopClient
from framework.config import EVIDENCE_DIR, TARGET_COMMIT, TARGET_VERSION, load_settings, safe_name

_RESULTS: dict[str, dict] = {}
_ENVIRONMENT: dict[str, str] = {}
_STARTED = dt.datetime.now()


# ---------------------------------------------------------------- fixtures
@pytest.fixture(scope="session")
def settings():
    return load_settings()


@pytest.fixture(scope="session")
def api(settings) -> JuiceShopClient:
    """HTTP client. Tests are reported as BLOCKED (skipped) when Juice Shop is not running."""
    client = JuiceShopClient(settings.base_url, settings.http_timeout)
    try:
        response = client.get("/rest/admin/application-version")
        response.raise_for_status()
        _ENVIRONMENT["juice_shop_version_reported"] = response.json().get("version", "")
    except (requests.RequestException, ValueError) as error:
        pytest.skip(f"BLOCKED: Juice Shop is not reachable at {settings.base_url} ({type(error).__name__})")
    return client


@pytest.fixture
def customer(api):
    return register_customer(api)


@pytest.fixture
def other_customer(api):
    return register_customer(api)


@pytest.fixture(scope="session")
def environment_record():
    """Lets browser fixtures note the browser versions actually used."""
    return _ENVIRONMENT


@pytest.fixture(autouse=True)
def _fresh_http_log():
    JuiceShopClient.log.clear()
    yield


# ---------------------------------------------------------------- reporting hooks
def _tc_id(item) -> str:
    doc = getattr(getattr(item, "function", None), "__doc__", None) or ""
    match = re.search(r"TC-[A-Z0-9]+-\d{3}", doc)
    return match.group(0) if match else ""


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"report_{report.when}", report)

    record = _RESULTS.setdefault(item.nodeid, {
        "nodeid": item.nodeid, "tc_id": _tc_id(item), "outcome": "not_run", "duration_s": 0.0,
        "message": "", "evidence": [], "finding_probe": item.get_closest_marker("finding") is not None,
    })
    record["duration_s"] = round(record["duration_s"] + report.duration, 3)
    message = str(report.longrepr) if report.longrepr else ""

    if report.skipped:
        blocked = "BLOCKED" in message
        record["outcome"] = "blocked" if blocked else "not_run"
        record["message"] = message[-600:]
    elif report.when == "setup" and report.failed:
        record["outcome"] = "blocked"
        record["message"] = "Setup error: " + message[-800:]
    elif report.when == "call":
        record["outcome"] = "passed" if report.passed else "failed"
        record["message"] = message[-1500:]

    if report.failed and JuiceShopClient.log:
        folder = EVIDENCE_DIR / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{safe_name(item.nodeid)}_{_STARTED:%Y%m%d_%H%M%S}.json"
        path.write_text(json.dumps(JuiceShopClient.log, indent=2, ensure_ascii=False), encoding="utf-8")
        record["evidence"].append(path.relative_to(EVIDENCE_DIR.parent).as_posix())

    if report.when == "teardown":
        record["evidence"].extend(getattr(item, "evidence_files", []))


def pytest_sessionfinish(session, exitstatus):
    if session.config.option.collectonly or not _RESULTS:
        return
    folder = EVIDENCE_DIR / "execution_records"
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "started": _STARTED.isoformat(timespec="seconds"),
        "finished": dt.datetime.now().isoformat(timespec="seconds"),
        "command": " ".join(session.config.invocation_params.args),
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "target_version": TARGET_VERSION,
            "target_commit": TARGET_COMMIT,
            **_ENVIRONMENT,
        },
        "results": list(_RESULTS.values()),
    }
    path = folder / f"run_{_STARTED:%Y%m%d_%H%M%S_%f}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
