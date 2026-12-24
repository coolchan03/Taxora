"""Remove SSN/ITIN/EIN shaped text from everything that leaves the server."""
from __future__ import annotations

import re

REDACTED = "[redacted]"
_DASH = r"[-\u2010-\u2015 .]"
# Not inside a longer word or number; "123456789.00" is an amount and is kept.
_TIN = re.compile(
    rf"(?<![0-9A-Za-z])(?<!\d[.,])(?:\d{{3}}{_DASH}\d{{2}}{_DASH}\d{{4}}|\d{{2}}{_DASH}\d{{7}}|\d{{9}})(?![0-9A-Za-z]|[.,]\d)")


def redact_text(text: str) -> str:
    return _TIN.sub(REDACTED, text)


def redact(value):
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {redact_text(str(k)): redact(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value
