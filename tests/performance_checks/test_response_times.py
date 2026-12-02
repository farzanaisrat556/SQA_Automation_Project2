"""Small, safe timing checks inside pytest. Larger load/stress/soak/spike/volume runs use k6 (performance/).

Thresholds are configurable: THRESHOLD_API_P95_MS (default 1000), THRESHOLD_PAGE_LOAD_MS (default 5000).
The sample is small (SAMPLES, default 30, sent one request at a time), so percentiles are rough indicators only.
"""
import math
import os
import statistics

import pytest

pytestmark = [pytest.mark.regression, pytest.mark.slow]
SAMPLES = max(10, min(int(os.getenv("SAMPLES", "30")), 200))


def p95(values):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


@pytest.mark.parametrize("path", ["/rest/admin/application-version", "/api/Products", "/rest/products/search?q=juice"])
def test_api_p95_latency(api, settings, path):
    """TC-PERF-001 | API response time (sequential)
    Pre: Juice Shop running locally
    Data: three read endpoints
    Steps: send SAMPLES sequential requests each
    Expected: all 200 and 95th percentile below the threshold
    """
    times = []
    for _ in range(SAMPLES):
        response = api.get(path)
        assert response.status_code == 200
        times.append(response.elapsed.total_seconds() * 1000)
    print(f"{path}: median {statistics.median(times):.0f} ms, p95 {p95(times):.0f} ms, max {max(times):.0f} ms")
    assert p95(times) <= settings.response_time_p95_ms


def test_login_p95_latency(api, customer, settings):
    """TC-PERF-002 | Login response time
    Pre: customer exists
    Data: valid credentials
    Steps: SAMPLES sequential logins
    Expected: 95th percentile below the threshold
    """
    times = [api.login(customer.email, customer.password).elapsed.total_seconds() * 1000 for _ in range(SAMPLES)]
    assert p95(times) <= settings.response_time_p95_ms


@pytest.mark.browser
def test_home_page_load_time(shop, settings):
    """TC-PERF-003 | Page load time in a real browser
    Pre: Juice Shop running locally
    Data: home page
    Steps: open; read Navigation Timing (load event end)
    Expected: load completes within THRESHOLD_PAGE_LOAD_MS
    """
    shop.page.goto(shop.base_url + "/")
    shop.page.wait_for_load_state("load")
    elapsed = shop.page.evaluate("() => { const n = performance.getEntriesByType('navigation')[0]; return n.loadEventEnd - n.startTime }")
    print(f"home page load: {elapsed:.0f} ms")
    assert 0 < elapsed <= settings.page_load_ms


def test_search_time_does_not_degrade_with_long_terms(api):
    """TC-PERF-004 | Long search term cost
    Pre: Juice Shop running
    Data: 1 and 200 character terms
    Steps: time 10 requests each
    Expected: the long term takes less than 5 times the short term plus 200 ms
    """
    def avg(term):
        return statistics.mean(api.search(term).elapsed.total_seconds() * 1000 for _ in range(10))

    short, long_ = avg("a"), avg("a" * 200)
    assert long_ <= short * 5 + 200, f"short {short:.0f} ms, long {long_:.0f} ms"
