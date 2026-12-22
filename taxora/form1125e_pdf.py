"""Fill the pinned Form 1125-E (Rev. October 2016) PDF from the officer compensation result.

Each reviewed officer is one printed row (line 1, columns (a)-(f)); the form has
20 rows, so a 21st officer is refused rather than dropped.  Lines 2, 3 and 4 are
reconciled to the row totals and to the calculated ``taxora.form1125e.compute``
result (line 2 is column (f) added up, line 4 is line 2 less line 3).  The header
Name and EIN come from the return header when given.  Every key is a mapped field
of ``data/pdf_field_maps/1125e-2025.json``; nothing is guessed.
"""
from decimal import Decimal

from taxora.individual_payroll import WorkpaperError, guided

ROWS = 20


def _header_text(value, label):
    if type(value) is not str or not value.strip():
        raise guided("Form 1125-E", f"Header {label}",
            f"Form 1125-E header {label} must be a non-empty line of text.",
            "Enter " + label + " as a non-empty line of text.")
    text = value.strip()
    if len(text) > 120 or any(ord(c) < 32 for c in text):
        raise guided("Form 1125-E", f"Header {label}",
            f"Form 1125-E header {label} must be one line of at most 120 characters.",
            "Shorten " + label + " to one line of at most 120 characters.")
    return text


def _percent_text(value, label):
    try:
        pct = Decimal(str(value))
    except Exception:
        raise guided("Form 1125-E", label,
            f"Form 1125-E {label} must be a percentage.",
            "Enter " + label + " as a percentage.") from None
    if not pct.is_finite() or not Decimal("0") <= pct <= Decimal("100"):
        raise guided("Form 1125-E", label,
            f"Form 1125-E {label} must be a percentage from 0 to 100.",
            "Enter " + label + " from 0 to 100.")
    if pct == pct.to_integral_value():
        return f"{pct:.0f}"
    return f"{pct.normalize():f}"


def _money_text(value, label):
    try:
        amount = Decimal(str(value))
    except Exception:
        raise guided("Form 1125-E", label,
            f"Form 1125-E {label} must be a money amount.",
            "Enter " + label + " as a money amount.") from None
    if not amount.is_finite() or amount < 0:
        raise guided("Form 1125-E", label,
            f"Form 1125-E {label} cannot be negative.",
            "Enter " + label + " as zero or more.")
    return f"{amount:.2f}"


def form_values(result, *, header=None):
    """Return {(1, key): text} for Form 1125-E from the ``form1125e.compute`` result."""
    if type(result) is not dict or not all(key in result for key in ("1", "2", "3", "4")):
        raise guided("Form 1125-E", "Lines 1 to 4",
            "Form 1125-E needs the calculated line 1 rows and lines 2-4.",
            "Pass the result of taxora.form1125e.compute.")
    rows = result["1"]
    if type(rows) is not list or not rows:
        raise guided("Form 1125-E", "Line 1",
            "Form 1125-E line 1 needs at least one officer.",
            "Add at least one officer.")
    if len(rows) > ROWS:
        raise guided("Form 1125-E", "Line 1",
            f"Form 1125-E prints {ROWS} officer rows; {len(rows)} officers need an attached statement, which is not built.",
            "Keep officers within the printed rows; prepare the attached statement outside the package.")
    out = {}
    total = Decimal("0.00")
    for index, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != set("abcdef"):
            raise guided("Form 1125-E", "Line 1",
                f"Form 1125-E officer row {index} needs columns a-f.",
                "Supply columns a through f for this officer.")
        for col in ("a", "b"):
            if type(row[col]) is not str or not row[col].strip():
                raise guided("Form 1125-E", "Line 1",
                    f"Form 1125-E officer {index} column ({col}) must be text.",
                    "Enter this column as text.")
            text = row[col].strip()
            if len(text) > 100 or any(ord(c) < 32 for c in text):
                raise guided("Form 1125-E", "Line 1",
                    f"Form 1125-E officer {index} column ({col}) must be one line of at most 100 characters.",
                    "Shorten this column to one line of at most 100 characters.")
            out[(1, f"r{index}.{col}")] = text
        for col, label in (("c", "(c)"), ("d", "(d)"), ("e", "(e)")):
            out[(1, f"r{index}.{col}")] = _percent_text(row[col], f"officer {index} column {label}")
        pay = Decimal(str(row["f"]))
        if not pay.is_finite() or pay < 0:
            raise guided("Form 1125-E", "Line 1 column (f)",
                f"Form 1125-E officer {index} column (f) cannot be negative.",
                "Enter compensation of zero or more.")
        total += pay
        out[(1, f"r{index}.f")] = _money_text(pay, f"officer {index} column (f)")
    line2, line3, line4 = (Decimal(str(result[k])) for k in ("2", "3", "4"))
    if line2 != total:
        raise guided("Form 1125-E", "Line 2",
            "Form 1125-E line 2 does not equal the column (f) amounts added up.",
            "Recalculate the result so line 2 equals the column (f) total.")
    if line3 < 0 or line3 > line2:
        raise guided("Form 1125-E", "Line 3",
            "Form 1125-E line 3 must be from zero to the line 2 total.",
            "Enter line 3 from zero up to line 2.")
    if line4 != line2 - line3:
        raise guided("Form 1125-E", "Line 4",
            "Form 1125-E line 4 does not equal line 2 less line 3.",
            "Recalculate the result so line 4 equals line 2 less line 3.")
    out[(1, "2")] = _money_text(line2, "line 2")
    out[(1, "3")] = _money_text(line3, "line 3")
    out[(1, "4")] = _money_text(line4, "line 4")
    if header is not None:
        if type(header) is not dict:
            raise guided("Form 1125-E", "Header",
                "Form 1125-E header must be an object.",
                "Supply the header as an object.")
        out[(1, "name")] = _header_text(header.get("name"), "name")
        out[(1, "ein")] = _header_text(header.get("ein"), "EIN")
    return out
