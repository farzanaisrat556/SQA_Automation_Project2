"""Test data generated at run time. No passwords or tokens are stored in the repository."""
from __future__ import annotations

import base64
import datetime as dt
import secrets
import uuid
from urllib.parse import quote

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def unique_email() -> str:
    return f"sqa.{uuid.uuid4().hex[:12]}@example.test"


def strong_password() -> str:
    """Random password inside the UI rule of 5-40 characters."""
    return "Sq1!" + secrets.token_urlsafe(12)


def address(**overrides) -> dict:
    body = {
        "fullName": "SQA Tester",
        "mobileNum": 1712345678,
        "zipCode": "1205",
        "streetAddress": "12 Test Road",
        "city": "Dhaka",
        "state": "Dhaka",
        "country": "Bangladesh",
    }
    body.update(overrides)
    return body


def card(**overrides) -> dict:
    # A well-known dummy card number; Juice Shop never contacts a payment provider.
    body = {"fullName": "SQA Tester", "cardNum": 4111111111111111, "expMonth": 12, "expYear": 2090}
    body.update(overrides)
    return body


def coupon(discount: int, when: dt.date | None = None) -> str:
    """Build a coupon in the format used by lib/insecurity.ts: Z85('MMMYY-NN')."""
    if not 10 <= discount <= 99:
        raise ValueError("Z85 needs exactly 8 characters, so the discount must have two digits")
    when = when or dt.date.today()
    plain = f"{MONTHS[when.month - 1]}{when:%y}-{discount}"
    return base64.z85encode(plain.encode("ascii")).decode("ascii")


def coupon_path(code: str) -> str:
    """Encode a coupon for the URL. Express decodes once and routes/coupon.ts decodes again."""
    return quote(quote(code, safe=""), safe="")
