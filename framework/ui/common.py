"""Values shared by the Selenium and Playwright page objects (taken from the v20.3.0 front end)."""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

from framework.config import EVIDENCE_DIR

#: Cookies that stop the welcome and cookie banners from covering the page.
START_COOKIES = {"welcomebanner_status": "dismiss", "cookieconsent_status": "dismiss", "language": "en"}

PRODUCT_SECTION = "section[aria-label='Click for more information about the product']"
MSG_BAD_LOGIN = "Invalid email or password."
MSG_NO_RESULTS = "No results found"
MSG_PASSWORD_MISMATCH = "Passwords do not match"
MSG_REGISTERED = "Registration completed successfully"
MSG_FEEDBACK = "Thank you for your feedback."
MSG_LOGIN_REQUIRED = "Please login to view this page."
MSG_ORDER_DONE = "Thank you for your purchase!"


def screenshot_every_test() -> bool:
    """SCREENSHOTS=all (default) saves one final screenshot per browser test; 'failure' only on failure."""
    return os.getenv("SCREENSHOTS", "all").strip().lower() != "failure"


def evidence_path(folder: str, name: str, suffix: str) -> Path:
    directory = EVIDENCE_DIR / folder
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{name}_{dt.datetime.now():%Y%m%d_%H%M%S}{suffix}"


def solve_captcha(expression: str) -> str:
    """Juice Shop shows a small sum such as 7*3-2. Evaluate it safely (digits and + - * only)."""
    text = expression.strip()
    if not text or any(character not in "0123456789+-* " for character in text) or "**" in text:
        raise ValueError(f"Unexpected CAPTCHA expression: {expression!r}")
    return str(eval(text, {"__builtins__": {}}, {}))  # noqa: S307 - input restricted above
