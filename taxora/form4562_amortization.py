"""Reviewed 2025 Form 4562 Part VI amortization calculation.

The calculation applies a pinned list of common statutory periods to a reviewed
amortizable basis and start month. Statutory eligibility, elections, start dates,
and basis reductions remain review inputs; dispositions and special transition
adjustments are refused.
"""
from decimal import Decimal, ROUND_HALF_UP
import re

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from taxora.source_registry import require_verified

_FORM = require_verified("f4562", 2025)
_INSTRUCTIONS = require_verified("i4562", 2025)
SOURCE_EVIDENCE = {
    "form4562": {"url": _FORM.url, "sha256": _FORM.sha256},
    "instructions": {"url": _INSTRUCTIONS.url, "sha256": _INSTRUCTIONS.sha256},
}
CENT = Decimal("0.01")
_FIXED_PERIODS = {
    "167h": frozenset({24, 84}),
    "169": frozenset({60, 84}),
    "174-foreign": frozenset({180}),
    "194": frozenset({84}),
    "195": frozenset({180}),
    "197": frozenset({180}),
    "709": frozenset({180}),
    "248": frozenset({180}),
    "59e-173": frozenset({36}),
    "59e-263c": frozenset({60}),
    "59e-616": frozenset({120}),
    "59e-617": frozenset({120}),
    "59e-174A": frozenset({120}),
    "creative-property": frozenset({180}),
}
_ROW_FIELDS = frozenset({"description", "code_section", "amortizable_basis",
                         "start_date", "amortization_months",
                         "basis_and_treatment_reviewed", "disposed"})


class Form4562AmortizationError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent amortization inputs."""


def _refused(line, message, fix):
    raise Form4562AmortizationError(make("blocker", "Form 4562", line, message, fix))


def _period(code_section, value, line):
    if code_section == "178":
        if type(value) is not int or value < 1:
            _refused(line, "Section 178 lease amortization term must be at least one month.",
                     "Enter the reviewed lease term in months, including applicable renewal periods.")
        return
    if code_section == "174A-domestic":
        if type(value) is not int or value < 60:
            _refused(line, "Domestic section 174A elected amortization period must be at least 60 months.",
                     "Enter the reviewed election period of 60 months or more, or 120 months.")
        return
    allowed = _FIXED_PERIODS.get(code_section)
    if allowed is None:
        _refused(line, "Form 4562 amortization code section is unsupported.",
                 "Select a supported amortization category or complete a source review for the requested treatment.")
    if type(value) is not int or value not in allowed:
        options = ", ".join(str(item) for item in sorted(allowed))
        _refused(line, f"Amortization period for code section {code_section} must be {options} months.",
                 "Use the period specified by the verified instructions and reviewed election.")


def _row(raw, position, tax_year):
    line = f"Part VI row {position}"
    if not isinstance(raw, dict) or set(raw) != _ROW_FIELDS:
        _refused(line, "Amortization rows must contain exactly the reviewed Part VI fields.",
                 "Provide description, code section, amortizable basis, start month, period, review confirmation, and disposition status.")
    description = raw["description"]
    if not isinstance(description, str) or not description.strip() or len(description.strip()) > 200:
        _refused(f"{line} column (a)", "Amortization cost description must contain 1 to 200 characters.",
                 "Enter a concise description of the amortized cost.")
    code_section = raw["code_section"]
    if not isinstance(code_section, str):
        _refused(f"{line} column (d)", "Amortization code section must be text.",
                 "Enter the reviewed Code section or supported amortization category.")
    _period(code_section, raw["amortization_months"], f"{line} column (e)")
    try:
        basis = money(raw["amortizable_basis"])
    except (TypeError, ValueError):
        _refused(f"{line} column (c)", "Amortizable basis is invalid.",
                 "Enter a finite dollar amount with no more than two decimal places.")
    if basis <= 0:
        _refused(f"{line} column (c)", "Amortizable basis must be greater than zero.",
                 "Enter the reviewed basis remaining after current deductions and other basis reductions.")
    if raw["basis_and_treatment_reviewed"] is not True:
        _refused(line, "Amortizable basis, statutory eligibility, and tax treatment must be reviewed.",
                 "Confirm the supported Code section, eligibility, basis, election, and start date.")
    if type(raw["disposed"]) is not bool or raw["disposed"]:
        _refused(line, "Disposed amortization property requires a separate disposition and basis review.",
                 "Complete the disposition calculation before including this cost in Part VI.")
    start_text = raw["start_date"]
    if (not isinstance(start_text, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", start_text)):
        _refused(f"{line} column (b)", "Amortization start date must use YYYY-MM format.",
                 "Enter the first month of the reviewed amortization period.")
    start_year, start_month = (int(part) for part in start_text.split("-"))
    if start_year < 1900 or start_year > tax_year:
        _refused(f"{line} column (b)", "Amortization start date must be a plausible month no later than the selected tax year.",
                 "Enter the month amortization legally began.")
    if code_section in {"167h", "174-foreign"} and start_month != 7:
        _refused(f"{line} column (b)", "This amortization category begins at the midpoint of the calendar tax year.",
                 "Use July as the reviewed midpoint start month for this 2025 calendar-year calculation.")
    if code_section == "174A-domestic" and start_year != tax_year:
        _refused(f"{line} column (b)", "The supported domestic section 174A amortization election applies to 2025 costs.",
                 "Use the separate reviewed transition workpaper for domestic research costs from prior tax years.")
    months = raw["amortization_months"]
    elapsed_before_year = (tax_year - start_year - 1) * 12 + (13 - start_month)
    elapsed_before_year = max(0, elapsed_before_year)
    months_available = 13 - start_month if start_year == tax_year else 12
    months_in_year = min(months_available, max(0, months - elapsed_before_year))
    amount = (basis * Decimal(months_in_year) / Decimal(months)).quantize(
        CENT, rounding=ROUND_HALF_UP)
    return {
        "description": description.strip(), "code_section": code_section,
        "start_date": start_text, "amortizable_basis": f"{basis:.2f}",
        "amortization_months": months, "months_in_tax_year": months_in_year,
        "current_year_amortization": f"{amount:.2f}",
        "line": "43" if start_year < tax_year or code_section == "59e-174A" else "42",
    }


def compute(*, tax_year, amortizations):
    """Compute Form 4562 Part VI lines 42-44 from reviewed amortization schedules."""
    if type(tax_year) is not int or tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 4562 amortization rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if not isinstance(amortizations, list) or len(amortizations) > 500:
        _refused("Part VI", "Amortization schedules must be a list of at most 500 reviewed costs.",
                 "Provide a list of reviewed Part VI cost schedules.")
    rows = [_row(raw, position, tax_year)
            for position, raw in enumerate(amortizations, start=1)]
    new_costs = [row for row in rows if row["line"] == "42"]
    line43_costs = [row for row in rows if row["line"] == "43"]
    prior_costs = [row for row in line43_costs
                   if int(row["start_date"][:4]) < tax_year]
    line42_cents = sum((money(row["current_year_amortization"]) for row in new_costs), Decimal(0))
    line43_cents = sum((money(row["current_year_amortization"]) for row in line43_costs), Decimal(0))
    line44_cents = line42_cents + line43_cents
    return {"tax_year": tax_year, "line42": f"{line42_cents:.2f}",
            "line43": f"{line43_cents:.2f}", "line44": f"{line44_cents:.2f}",
            "new_costs": new_costs, "prior_costs": prior_costs,
            "line43_costs": line43_costs,
            "source_evidence": SOURCE_EVIDENCE}


def review_record(record):
    """Validate and calculate a reviewed 2025 Form 4562 Part VI record."""
    if not isinstance(record, dict) or set(record) != {"tax_year", "amortizations"}:
        _refused("review record", "Form 4562 amortization review requires tax_year and amortizations.",
                 "Provide exactly the 2025 tax year and reviewed amortization schedules.")
    return compute(**record)
