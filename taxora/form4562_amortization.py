"""2025 Form 4562 Part VI amortization (lines 42-44) and Part V Section C employer exceptions (lines 37-41).

Transcribed from the pinned 2025 Form 4562 and Instructions for Form 4562:
- Part VI line 42: costs whose amortization period begins during the 2025 tax year;
  line 43: costs whose amortization began before the 2025 tax year;
  line 44: total of column (f) on lines 42 and 43.
- Column (f) (Instructions, page 19): either (1) column (c) divided by the number of months
  over which the costs are amortized, multiplied by the number of months in the amortization
  period included in the 2025 tax year, or (2) column (c) multiplied by the percentage in
  column (e). Amounts are rounded to cents, half up.
- Part V Section C (Instructions, pages 16-17): a "Yes" on any of lines 37-41 lets an
  employer leave out Section B for vehicles used by employees who are not more than 5%
  owners or related persons. The line 38 policy (personal use except commuting) is not
  available for a commuting employee who is an officer, director or 1% or more owner.

Refused (DiagnosticError): missing or unknown row fields, negative or zero amounts, bad dates,
a line 42 date outside 2025, a line 43 date in 2025 or a period already ended before 2025,
both or neither of period months and percentage, and a Section C answer other than Yes or No.
The legal conditions behind each Section C question remain reviewed attestations.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse

FORM = "Form 4562"
CENTS = Decimal("0.01")
ROW_FIELDS = ("description", "date_amortization_begins", "amortizable_amount", "code_section",
              "period_months", "percentage")
C_QUESTIONS = ("37", "38", "39", "40", "41")


def _date(value, line):
    if type(value) is not str:
        raise refuse(FORM, line, "The amortization start date is missing.", "Use YYYY-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise refuse(FORM, line, f"{value!r} is not a calendar date.", "Use YYYY-MM-DD.") from None
    if parsed.isoformat() != value:
        raise refuse(FORM, line, f"{value!r} is not a calendar date.", "Use YYYY-MM-DD.")
    return parsed


def _amount(value, line):
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise refuse(FORM, line, "The amortizable amount is not a number.", "Enter the amount as a decimal string.")
    try:
        amount = Decimal(str(value))
    except Exception:
        raise refuse(FORM, line, "The amortizable amount is not a number.", "Enter the amount as a decimal string.") from None
    if not amount.is_finite() or amount <= 0:
        raise refuse(FORM, line, "The amortizable amount must be more than zero.", "Enter the amount being amortized.")
    cents = amount.quantize(CENTS, rounding=ROUND_HALF_UP)
    if cents != amount:
        raise refuse(FORM, line, "The amortizable amount has more than two decimals.", "Use whole cents.")
    return cents


def _percentage(value, line):
    if isinstance(value, bool) or value is None:
        return None
    if not isinstance(value, (str, Decimal)):
        raise refuse(FORM, line, "Column (e) percentage is not a number.", "Enter the percentage as a decimal fraction, such as 0.10.")
    try:
        pct = Decimal(str(value))
    except Exception:
        raise refuse(FORM, line, "Column (e) percentage is not a number.", "Enter the percentage as a decimal fraction, such as 0.10.") from None
    if not pct.is_finite() or pct <= 0 or pct > 1:
        raise refuse(FORM, line, "Column (e) percentage must be more than 0 and at most 1.", "Enter 0.10 for 10%.")
    return pct


def _rows(raw, line, *, in_current_year, tax_year):
    if type(raw) is not list:
        raise refuse(FORM, f"Part VI line {line}", "Amortization rows must be a list.", f"List each cost on line {line}, or use an empty list.")
    out = []
    for n, row in enumerate(raw, 1):
        label = f"Part VI line {line} row {n}"
        if type(row) is not dict or set(row) != set(ROW_FIELDS):
            raise refuse(FORM, label, "A Part VI row has missing or unknown fields.",
                         "Give exactly: description, date_amortization_begins, amortizable_amount, code_section, period_months, percentage.")
        text = row["description"]
        if type(text) is not str or not text.strip() or len(text.strip()) > 120:
            raise refuse(FORM, label, "Describe the cost in 1 to 120 characters.", "In the column (a) description.")
        start = _date(row["date_amortization_begins"], label)
        if in_current_year and not (start.year == tax_year):
            raise refuse(FORM, label, f"Line 42 is only for costs whose amortization period begins in {tax_year}.",
                         f"Put a period that began before {tax_year} on line 43.")
        if not in_current_year and start >= date(tax_year, 1, 1):
            raise refuse(FORM, label, f"Line 43 is only for costs whose amortization period began before {tax_year}.",
                         f"Put a period that begins in {tax_year} on line 42.")
        amount = _amount(row["amortizable_amount"], label)
        code = row["code_section"]
        if type(code) not in (str, int) or not str(code).strip() or len(str(code).strip()) > 20:
            raise refuse(FORM, label, "Enter the Code section in column (d).", "For example, 195, 197 or 174A.")
        months, pct = row["period_months"], _percentage(row["percentage"], label)
        if (months is None) == (pct is None):
            raise refuse(FORM, label, "Give exactly one of the period in months or the percentage.",
                         "Use period_months for column (f) method 1, or percentage for method 2.")
        if months is not None:
            if isinstance(months, bool) or type(months) is not int or not 1 <= months <= 600:
                raise refuse(FORM, label, "The amortization period must be a whole number of months from 1 to 600.",
                             "Enter the months over which the cost is amortized.")
            if start.year == tax_year:
                included = 13 - start.month
            else:
                jan_tax = tax_year * 12
                elapsed = jan_tax - (start.year * 12 + start.month - 1)
                if elapsed >= months:
                    raise refuse(FORM, label, f"The amortization period ended before {tax_year}, so nothing is left to amortize on line 43.",
                                 "Remove the fully amortized cost.")
                included = min(12, months - elapsed)
            deduction = (amount / Decimal(months) * Decimal(included)).quantize(CENTS, rounding=ROUND_HALF_UP)
            period = f"{months} months"
        else:
            deduction = (amount * pct).quantize(CENTS, rounding=ROUND_HALF_UP)
            period = f"{(pct * 100).normalize():f}%"
        out.append({"a": text.strip(), "b": start.isoformat(), "c": f"{amount:.2f}", "d": str(code).strip(),
                    "e": period, "f": f"{deduction:.2f}"})
    return out


def part_vi(*, current_year=None, prior_year=None, tax_year=2025) -> dict:
    """Figure Form 4562 Part VI lines 42-44 from reviewed amortization rows.

    Supports tax_year 2024 and 2025.  The line 42/43 split and column (f) rules are the same in
    the pinned 2024 instructions (i4562--2024.pdf, "Line 42" and "Line 43").
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(FORM, "Part VI line 42", "Amortization rules are built for 2024 and 2025 only.",
                     "Use the Form 4562 instructions for the other year.")
    rows_42 = _rows([] if current_year is None else current_year, 42, in_current_year=True, tax_year=tax_year)
    rows_43 = _rows([] if prior_year is None else prior_year, 43, in_current_year=False, tax_year=tax_year)
    total = sum((Decimal(r["f"]) for r in rows_42 + rows_43), Decimal("0.00"))
    return {"line42": rows_42, "line43": rows_43, "line44": f"{total:.2f}",
            "source": f"Instructions for Form 4562 ({tax_year}), Part VI lines 42-44"}


def section_c(answers, *, officer_or_owner_commuter=False, tax_year=2025) -> dict:
    """Form 4562 Part V Section C lines 37-41 employer vehicle questions.

    answers: {"37": "Yes"|"No", ... "41": "Yes"|"No"}. Returns the exception lines answered
    Yes, whether Section B can be skipped for covered employee vehicles, and whether a line 38
    commuting exception is unavailable because the commuting employee is an officer, director
    or 1% or more owner.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(FORM, "Part V Section C", "Employer exception rules are built for 2024 and 2025 only.",
                     "Use the Form 4562 instructions for the other year.")
    if type(answers) is not dict or set(answers) != set(C_QUESTIONS):
        raise refuse(FORM, "Part V Section C", "Section C needs answers to lines 37, 38, 39, 40 and 41.",
                     "Answer each question Yes or No.")
    if type(officer_or_owner_commuter) is not bool:
        raise refuse(FORM, "Part V Section C", "Say whether a commuting employee is an officer, director or 1% or more owner.",
                     "Pass true or false.")
    for q in C_QUESTIONS:
        if answers[q] not in ("Yes", "No"):
            raise refuse(FORM, f"Part V line {q}", "Section C answers must be Yes or No.", "Enter Yes or No.")
    exceptions = [q for q in C_QUESTIONS if answers[q] == "Yes"]
    officer_block = bool(answers["38"] == "Yes" and officer_or_owner_commuter)
    return {"exceptions": exceptions, "skip_section_b_for_covered_vehicles": bool(exceptions),
            "section_b_required_for_officer_commuter": officer_block,
            "source": f"Instructions for Form 4562 ({tax_year}), Part V Section C lines 37-41"}


def return_wiring(data, *, tax_year=2025) -> dict:
    """Form-level inputs for Form 4562 Part VI and Part V Section C.

    data has either or both keys:
    - ``part_vi``: current_year/prior_year lists for ``part_vi()``.  Line 44 goes on the
      applicable Other Deductions or Other Expenses line of the return (2025 Instructions for
      Form 4562, page 19: line 44).
    - ``section_c``: ``answers`` for lines 37-41 and optional ``officer_or_owner_commuter``
      for ``section_c()``.  Section C changes no money amount; it records whether Section B
      can be skipped for covered employee vehicles.
    """
    if type(data) is not dict or not data or set(data) - {"part_vi", "section_c"}:
        raise refuse(FORM, "Part VI line 42", "Form 4562 wiring needs part_vi and/or section_c.",
                     "Give part_vi, section_c or both.")
    out = {"line44": "0.00", "part_vi": None, "section_c": None}
    if "part_vi" in data:
        given = data["part_vi"]
        if type(given) is not dict or set(given) - {"current_year", "prior_year"}:
            raise refuse(FORM, "Part VI line 42", "part_vi takes current_year and/or prior_year lists.",
                         "Give amortization rows by line 42 or line 43.")
        out["part_vi"] = part_vi(tax_year=tax_year, **given)
        out["line44"] = out["part_vi"]["line44"]
    if "section_c" in data:
        given = data["section_c"]
        if type(given) is not dict or "answers" not in given or set(given) - {"answers", "officer_or_owner_commuter"}:
            raise refuse(FORM, "Part V Section C", "section_c needs answers and may give officer_or_owner_commuter.",
                         "Give answers to lines 37, 38, 39, 40 and 41.")
        out["section_c"] = section_c(given["answers"],
                                      officer_or_owner_commuter=given.get("officer_or_owner_commuter", False),
                                      tax_year=tax_year)
    return out
