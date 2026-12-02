"""Central configuration. Values come from environment variables or the .env file."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

DATASET_DIR = PROJECT_ROOT / "dataset"
EVIDENCE_DIR = PROJECT_ROOT / "evidence"
REPORTS_DIR = PROJECT_ROOT / "reports"

#: The Juice Shop release this project was written against (see application/juice_shop_setup.md).
TARGET_VERSION = "20.3.0"
TARGET_COMMIT = "f189f521266f42c6bd05884468292000cee852ed"

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


@dataclass(frozen=True)
class Settings:
    base_url: str
    browser: str
    headless: bool
    ui_timeout: float
    http_timeout: float
    juice_shop_dir: str
    juice_shop_source: str
    repeat_count: int
    response_time_p95_ms: float
    page_load_ms: float


def assert_authorized_target(url: str) -> str:
    """Refuse to test anything except a local (or explicitly authorised) instance."""
    host = (urlparse(url).hostname or "").lower()
    allowed = set(LOCAL_HOSTS)
    extra = os.getenv("SQA_AUTHORIZED_HOST", "").strip().lower()
    if extra:
        allowed.add(extra)
    if host not in allowed:
        raise ValueError(
            f"Refusing to test '{url}'. Only a local Juice Shop is allowed. "
            "For another system you are authorised to test, set SQA_AUTHORIZED_HOST to its host name."
        )
    return url.rstrip("/")


def safe_name(text: str) -> str:
    """Turn a pytest node id into a short, valid Windows file name."""
    return re.sub(r"[^\w.-]+", "_", text)[-100:]


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    return Settings(
        base_url=assert_authorized_target(os.getenv("JUICE_SHOP_URL", "http://127.0.0.1:3000")),
        browser=os.getenv("BROWSER", "chrome").strip().lower(),
        headless=_flag("HEADLESS", "true"),
        ui_timeout=float(os.getenv("UI_TIMEOUT_SECONDS", "20")),
        http_timeout=float(os.getenv("HTTP_TIMEOUT_SECONDS", "15")),
        juice_shop_dir=os.getenv("JUICE_SHOP_DIR", "").strip(),
        juice_shop_source=os.getenv("JUICE_SHOP_SOURCE_DIR", "").strip(),
        repeat_count=int(os.getenv("RELIABILITY_REPEAT", "20")),
        response_time_p95_ms=float(os.getenv("THRESHOLD_API_P95_MS", "1000")),
        page_load_ms=float(os.getenv("THRESHOLD_PAGE_LOAD_MS", "5000")),
    )
