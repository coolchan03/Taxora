"""Schedule B (Form 1040), 2025: interest and ordinary dividends, Part I and II, Part III gate.

Lines and the $1,500 Part III threshold are from the printed 2025 Schedule B
(https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf, sha256 dd1ec3719954532bd219343d81385a2ada3c8e9573fc755a3893f1fbbecc63e2).
Line 3 excludable interest is an input. Part III answers (7a, 7b, 8) are required when
line 4 or line 6 is over $1,500. Review-only; no return output.
"""
from decimal import Decimal
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

THRESHOLD = Decimal("1500")


class ScheduleBError(DiagnosticError):
    """Backward-compatible structured refusal for invalid Schedule B inputs."""


def _refused(line, message, fix):
    raise ScheduleBError(make("blocker", "Schedule B", line, message, fix))


def _amount(v, label):
    try:
        x = money(v)
    except ValueError as exc:
        _refused(label, f"{label}: {exc}", "Enter a valid reviewed dollar amount for this Schedule B line.")
    if x < 0:
        _refused(label, f"{label} cannot be negative.", "Enter a nonnegative reviewed amount.")
    return x


def schedule_b(*, interest, excludable, dividends, part3=None) -> dict:
    line1 = [(name, _amount(v, f"interest {name}")) for name, v in interest]
    line2 = sum((x for _, x in line1), Decimal("0"))
    line3 = _amount(excludable, "line 3 excludable interest")
    if line3 > line2:
        _refused("3", "Line 3 cannot exceed line 2.", "Review excludable interest so it does not exceed total interest.")
    line4 = line2 - line3
    line5 = [(name, _amount(v, f"dividend {name}")) for name, v in dividends]
    line6 = sum((x for _, x in line5), Decimal("0"))
    required = line4 > THRESHOLD or line6 > THRESHOLD
    if required:
        if not isinstance(part3, dict) or not isinstance(part3.get("7a"), bool) or not isinstance(part3.get("8"), bool):
            _refused("Part III", "Part III answers 7a and 8 are required when line 4 or line 6 is over $1,500.",
                     "Complete Schedule B Part III answers 7a and 8.")
        if part3["7a"] and not isinstance(part3.get("7b"), bool):
            _refused("7b", "Line 7b (FinCEN Form 114) answer is required when 7a is Yes.",
                     "Answer Schedule B line 7b for the foreign-account disclosure.")
    fmt = lambda d: f"{d:.2f}"
    return {"line2": fmt(line2), "line3": fmt(line3), "line4": fmt(line4),
            "line6": fmt(line6), "part3_required": required}


def review_record(record):
    """Validate and normalize a reviewed Schedule B record."""
    if not isinstance(record, dict) or set(record) != {"interest", "excludable", "dividends", "part3"}:
        _refused("record", "Schedule B review fields are incomplete or unsupported.",
                 "Provide interest, excludable interest, dividends, and Part III answers.")
    return schedule_b(**record)
