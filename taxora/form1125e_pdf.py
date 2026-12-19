"""Fill the pinned Form 1125-E (Rev. October 2016) PDF from the officer compensation result.

Each reviewed officer is one printed row (line 1, columns (a)-(f)); the form has
20 rows, so a 21st officer is refused rather than dropped.  Lines 2, 3 and 4 are
reconciled to the row totals and to the calculated ``taxora.form1125e.compute``
result (line 2 is column (f) added up, line 4 is line 2 less line 3).  The header
Name and EIN come from the return header when given.  Every key is a mapped field
of ``data/pdf_field_maps/1125e-2025.json``; nothing is guessed.
"""
from decimal import Decimal

from taxora.individual_payroll import WorkpaperError

ROWS = 20


def _header_text(value, label):
    if type(value) is not str or not value.strip():
        raise WorkpaperError(f"Form 1125-E header {label} must be a non-empty line of text.")
    text = value.strip()
    if len(text) > 120 or any(ord(c) < 32 for c in text):
        raise WorkpaperError(f"Form 1125-E header {label} must be one line of at most 120 characters.")
    return text


def _percent_text(value, label):
    try:
        pct = Decimal(str(value))
    except Exception:
        raise WorkpaperError(f"Form 1125-E {label} must be a percentage.") from None
    if not pct.is_finite() or not Decimal("0") <= pct <= Decimal("100"):
        raise WorkpaperError(f"Form 1125-E {label} must be a percentage from 0 to 100.")
    if pct == pct.to_integral_value():
        return f"{pct:.0f}"
    return f"{pct.normalize():f}"


def _money_text(value, label):
    try:
        amount = Decimal(str(value))
    except Exception:
        raise WorkpaperError(f"Form 1125-E {label} must be a money amount.") from None
    if not amount.is_finite() or amount < 0:
        raise WorkpaperError(f"Form 1125-E {label} cannot be negative.")
    return f"{amount:.2f}"


def form_values(result, *, header=None):
    """Return {(1, key): text} for Form 1125-E from the ``form1125e.compute`` result."""
    if type(result) is not dict or not all(key in result for key in ("1", "2", "3", "4")):
        raise WorkpaperError("Form 1125-E needs the calculated line 1 rows and lines 2-4.")
    rows = result["1"]
    if type(rows) is not list or not rows:
        raise WorkpaperError("Form 1125-E line 1 needs at least one officer.")
    if len(rows) > ROWS:
        raise WorkpaperError(f"Form 1125-E prints {ROWS} officer rows; {len(rows)} officers need an attached statement, which is not built.")
    out = {}
    total = Decimal("0.00")
    for index, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != set("abcdef"):
            raise WorkpaperError(f"Form 1125-E officer row {index} needs columns a-f.")
        for col in ("a", "b"):
            if type(row[col]) is not str or not row[col].strip():
                raise WorkpaperError(f"Form 1125-E officer {index} column ({col}) must be text.")
            text = row[col].strip()
            if len(text) > 100 or any(ord(c) < 32 for c in text):
                raise WorkpaperError(f"Form 1125-E officer {index} column ({col}) must be one line of at most 100 characters.")
            out[(1, f"r{index}.{col}")] = text
        for col, label in (("c", "(c)"), ("d", "(d)"), ("e", "(e)")):
            out[(1, f"r{index}.{col}")] = _percent_text(row[col], f"officer {index} column {label}")
        pay = Decimal(str(row["f"]))
        if not pay.is_finite() or pay < 0:
            raise WorkpaperError(f"Form 1125-E officer {index} column (f) cannot be negative.")
        total += pay
        out[(1, f"r{index}.f")] = _money_text(pay, f"officer {index} column (f)")
    line2, line3, line4 = (Decimal(str(result[k])) for k in ("2", "3", "4"))
    if line2 != total:
        raise WorkpaperError("Form 1125-E line 2 does not equal the column (f) amounts added up.")
    if line3 < 0 or line3 > line2:
        raise WorkpaperError("Form 1125-E line 3 must be from zero to the line 2 total.")
    if line4 != line2 - line3:
        raise WorkpaperError("Form 1125-E line 4 does not equal line 2 less line 3.")
    out[(1, "2")] = _money_text(line2, "line 2")
    out[(1, "3")] = _money_text(line3, "line 3")
    out[(1, "4")] = _money_text(line4, "line 4")
    if header is not None:
        if type(header) is not dict:
            raise WorkpaperError("Form 1125-E header must be an object.")
        out[(1, "name")] = _header_text(header.get("name"), "name")
        out[(1, "ein")] = _header_text(header.get("ein"), "EIN")
    return out
