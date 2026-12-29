"""Schedule B (Form 1040), 2024 to 2026: interest and ordinary dividends, Part I and II, Part III gate.

Lines and the $1,500 Part III threshold are from the printed 2025 Schedule B
(https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf, sha256 dd1ec3719954532bd219343d81385a2ada3c8e9573fc755a3893f1fbbecc63e2).
For 2024 the source is the printed 2024 Schedule B (f1040sb--2024.pdf, sha256
03b72c78d75082ddd51901ca8a39e0ca2e982fdec2567b2dfb2fe4180f6aa93a): the same lines 1-8 and the same
$1,500 threshold. Pass ``year=2024``; the default stays 2025 and other years are refused.
For 2026: f1040sb--2026.pdf (sha256 f4b1827b1211...): the same lines and threshold.
Line 3 excludable interest is an input. Part III answers (7a, 7b, 8) are required when
line 4 or line 6 is over $1,500. Review-only; no return output.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora.money import money

THRESHOLD = Decimal("1500")


class ScheduleBError(DiagnosticError):
    default_form = 'Schedule B (Form 1040)'
    default_fix = 'Correct the Schedule B amount named in the message, then recalculate.'
    pass


def _amount(v, label):
    try:
        x = money(v)
    except ValueError as exc:
        raise ScheduleBError(f"{label}: {exc}") from None
    if x < 0:
        raise ScheduleBError(f"{label} cannot be negative.")
    return x


def schedule_b(*, interest, excludable, dividends, part3=None, year=2025) -> dict:
    if type(year) is not int or year not in (2024, 2025, 2026):
        raise ScheduleBError(f"Schedule B is not built for tax year {year!r}; use 2024, 2025 or 2026.")
    line1 = [(name, _amount(v, f"interest {name}")) for name, v in interest]
    line2 = sum((x for _, x in line1), Decimal("0"))
    line3 = _amount(excludable, "line 3 excludable interest")
    if line3 > line2:
        raise ScheduleBError("Line 3 cannot exceed line 2.")
    line4 = line2 - line3
    line5 = [(name, _amount(v, f"dividend {name}")) for name, v in dividends]
    line6 = sum((x for _, x in line5), Decimal("0"))
    required = line4 > THRESHOLD or line6 > THRESHOLD
    if required:
        if not isinstance(part3, dict) or not isinstance(part3.get("7a"), bool) or not isinstance(part3.get("8"), bool):
            raise ScheduleBError("Part III answers 7a and 8 are required when line 4 or line 6 is over $1,500.")
        if part3["7a"] and not isinstance(part3.get("7b"), bool):
            raise ScheduleBError("Line 7b (FinCEN Form 114) answer is required when 7a is Yes.")
    fmt = lambda d: f"{d:.2f}"
    extra = {"tax_year": year} if year != 2025 else {}
    return {**extra, "line2": fmt(line2), "line3": fmt(line3), "line4": fmt(line4),
            "line6": fmt(line6), "part3_required": required}
