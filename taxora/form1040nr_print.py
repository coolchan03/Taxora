"""Draft line summary for the reviewed 2025 Form 1040-NR income chain.

This renderer intentionally stops at lines 1-11b. Tax, deductions, withholding,
treaty claims, and the official government layout remain outside this workpaper.
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form1040NRPrintError(DiagnosticError):
    """Structured refusal for incomplete Form 1040-NR draft output."""


def _refused(line, message, fix):
    raise Form1040NRPrintError(make("blocker", "Form 1040-NR", line, message, fix))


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


def _amount(line, value):
    if value is None:
        _refused(line, "Form 1040-NR output contains a missing amount.",
                 "Recalculate the reviewed Form 1040-NR result before printing.")
    try:
        return f"{Decimal(value):.2f}"
    except Exception:
        _refused(line, "Form 1040-NR output contains an invalid amount.",
                 "Recalculate the reviewed Form 1040-NR result before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict):
        _refused("result", "A reviewed Form 1040-NR result is required.",
                 "Provide the reviewed Form 1040-NR result before printing.")
    required = {key for key, _ in LINE_CAPTIONS} | {"non_effectively_connected"}
    missing = sorted(required - set(result))
    if missing:
        _refused("result", "Reviewed Form 1040-NR result is missing line(s): " + ", ".join(missing),
                 "Recalculate the reviewed Form 1040-NR result before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1040-NR income summary."]
    out += ["Form 1040-NR (2025)", "-" * 78]
    for line, caption in LINE_CAPTIONS:
        out.append(f"  Line {line:>2}  {caption:<54} {_amount(line, result[line]):>12}")
    out.append(f"  Non-ECI  Non-effectively connected income{'':<25} {_amount('non-ECI', result['non_effectively_connected']):>12}")
    return "\n".join(out) + "\n"
