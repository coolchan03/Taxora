"""Draft line summary for the reviewed 2025 Form 1040-NR income chain.

This renderer intentionally stops at lines 1-11b. Tax, deductions, withholding,
treaty claims, and the official government layout remain outside this workpaper.
"""
from decimal import Decimal


LINE_CAPTIONS = (
    ("1a", "Wages, salaries, tips, etc."),
    ("1b", "Household employee wages not reported on Form W-2"),
    ("1c", "Tip income not reported on line 1a"),
    ("1d", "Medicaid waiver payments not reported on Form W-2"),
    ("1e", "Dependent care benefits from Form W-2"),
    ("1f", "Employer-provided adoption benefits from Form W-2"),
    ("1g", "Wages from Form 8919"),
    ("1h", "Other earned income"),
    ("1z", "Total wages, salaries, tips, etc."),
    ("2b", "Taxable interest"),
    ("3b", "Ordinary dividends"),
    ("4b", "IRA distributions"),
    ("5b", "Pensions and annuities"),
    ("7a", "Capital gain or (loss)"),
    ("8", "Schedule 1, line 8 additional income"),
    ("9", "Effectively connected income"),
    ("10", "Adjustments to income"),
    ("11a", "Taxable income"),
    ("11b", "Effectively connected taxable income"),
)


def _amount(value):
    if value is None:
        raise ValueError("Form 1040-NR output contains a missing amount.")
    try:
        return f"{Decimal(value):.2f}"
    except Exception as exc:
        raise ValueError("Form 1040-NR output contains an invalid amount.") from exc


def render(result, *, fileable=False):
    if not isinstance(result, dict):
        raise ValueError("A reviewed Form 1040-NR result is required.")
    required = {key for key, _ in LINE_CAPTIONS} | {"non_effectively_connected"}
    missing = sorted(required - set(result))
    if missing:
        raise ValueError("Reviewed Form 1040-NR result is missing line(s): " + ", ".join(missing))
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1040-NR income summary."]
    out += ["Form 1040-NR (2025)", "-" * 78]
    for line, caption in LINE_CAPTIONS:
        out.append(f"  Line {line:>2}  {caption:<54} {_amount(result[line]):>12}")
    out.append(f"  Non-ECI  Non-effectively connected income{'':<25} {_amount(result['non_effectively_connected']):>12}")
    return "\n".join(out) + "\n"
