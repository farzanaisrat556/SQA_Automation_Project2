"""Deployment and installation checks of the running instance. See application/juice_shop_setup.md."""
import shutil

import pytest

from framework.config import PROJECT_ROOT, TARGET_VERSION

pytestmark = pytest.mark.regression


def test_reported_version_is_the_documented_one(api):
    """TC-DEP-001 | Running version equals the version this project documents
    Pre: Juice Shop running
    Data: /rest/admin/application-version
    Steps: read the version
    Expected: equals TARGET_VERSION (20.3.0). A mismatch means selectors and expectations may be out of date.
    """
    assert api.get("/rest/admin/application-version").json()["version"] == TARGET_VERSION


def test_front_end_assets_are_served(api):
    """TC-DEP-002 | Installed front-end bundle is complete
    Pre: Juice Shop running
    Data: home page references
    Steps: read script references from the home page; request each
    Expected: every referenced local script returns 200
    """
    import re

    html = api.get("/").text
    scripts = re.findall(r'src="([^"]+\.js)"', html)
    assert scripts, "no scripts referenced"
    bad = [s for s in scripts if not s.startswith("http") and api.get("/" + s.lstrip("/")).status_code != 200]
    assert not bad, bad


def test_api_documentation_is_available(api):
    """TC-DEP-003 | Swagger UI is deployed
    Pre: Juice Shop running
    Data: /api-docs
    Steps: GET
    Expected: 200 HTML
    """
    response = api.get("/api-docs/")
    assert response.status_code == 200 and "swagger" in response.text.lower()


def test_database_is_seeded(api):
    """TC-DEP-004 | Initial data exists after a fresh start
    Pre: freshly started instance
    Data: catalogue, delivery methods, security questions
    Steps: read each list
    Expected: all non-empty
    """
    for path in ("/api/Products", "/api/Deliverys", "/api/SecurityQuestions"):
        assert api.get(path).json()["data"], path


def test_health_check_latency(api):
    """TC-DEP-005 | Instance answers promptly after start
    Pre: Juice Shop running
    Data: version endpoint
    Steps: time one request
    Expected: under 1 second on localhost
    """
    assert api.get("/rest/admin/application-version").elapsed.total_seconds() < 1


def test_project_dependencies_are_installed():
    """TC-DEP-006 | Python environment matches requirements.txt
    Pre: virtual environment active
    Data: requirements.txt
    Steps: compare installed distributions with the pinned ones
    Expected: no missing and no different version
    """
    from importlib import metadata

    problems = []
    for line in (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, wanted = line.split("==")[0].split("[")[0], line.split("==")[1].split(";")[0].strip()
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            problems.append(f"{name} missing")
            continue
        if installed != wanted:
            problems.append(f"{name} {installed} != {wanted}")
    assert not problems, problems


def test_required_tools_are_present():
    """TC-DEP-007 | Tools used by other suites are installed
    Pre: setup completed
    Data: node, npm, git, k6
    Steps: look each up on PATH
    Expected: all found. A missing optional tool means the dependent suite cannot run.
    """
    missing = [tool for tool in ("node", "npm", "git", "k6") if shutil.which(tool) is None]
    assert not missing, f"not on PATH: {missing}"


def test_playwright_browsers_installed():
    """TC-DEP-008 | Playwright browsers are downloaded
    Pre: `python -m playwright install` done
    Data: chromium
    Steps: launch headless chromium
    Expected: launches
    """
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Error as error:
            pytest.fail(f"chromium cannot start: {str(error)[:200]}")
        browser.close()
