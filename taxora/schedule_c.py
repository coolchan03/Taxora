"""Schedule C (Form 1040), 2024 to 2026: profit or loss from business, Parts I, II, III (COGS total), V.

Line numbers are from the printed 2025 Schedule C
(https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf, sha256 ddf401dbe060467d39f90ad2abf645df1de31512821a150dc68a3882bbf19716).
Cost of goods sold (line 4) is an input equal to Part III line 42. Part IV vehicle and Form 8829
home-office are required inputs; their detail is not computed here.
Form 4562 Part VI amortization and Part V Section C (`form4562_amortization`, wired through
`taxora/form4562_amortization.return_wiring`): Part VI line 44 goes on Schedule C Part V
"Other expenses" (2025 Instructions for Form 4562, page 19: line 44, "Other Deductions or
Other Expenses"; 2025 Instructions for Schedule C, page 16, Part V line 48: "Amortization.
Include amortization in this part. For amortization that begins in 2025, complete and attach
Form 4562."). The printed form (page 2) has 9 Part V rows and line 48 "Total other expenses.
Enter here and on line 27b". The entered `other_expenses` rows are the Part V base without
that amortization; the function adds one row "Amortization from Form 4562, line 44" for a
nonzero line 44, so the amount is never entered twice. Section C records whether Section B
can be skipped for covered employee vehicles and changes no amount. Both inputs pin 2025
sources, so tax year 2024 refuses them.

2024 (``tax_year=2024``): printed 2024 Schedule C (f1040sc--2024.pdf, sha256
f56bfd48f3604fc015b7ea22a70c6c36535a723ba84a2b9a961bc9838d070ce6). Lines 27a and 27b are the
other way round from 2025: 2024 line 27a is "Other expenses (from line 48)", figured here from
`other_expenses`, and line 27b is the entered Form 7205 energy efficient commercial buildings
deduction (`line27b`). In 2025 the entered Form 7205 amount is `line27a` and line 27b is figured.
Passing the other year's keyword is refused. A 2024 result carries ``tax_year``.

2026 (``tax_year=2026``): f1040sc--2026.pdf (sha256 cc44e7d1150e...), i1040sc--2026.pdf (sha256 e466cc94c38b...).
Line 16b is now vehicle loan interest and 16c other interest; line 27a (Form 7205) and 27b (other expenses) are as in 2025.
Review-only.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora import form4562_amortization as form4562_amortization_rules
from taxora.money import money

EXPENSE_LINES = ("8","9","10","11","12","13","14","15","16a","16b","17","18","19","20a","20b",
                 "21","22","23","24a","24b","25","26")
PRINTED_OTHER_EXPENSE_ROWS = 9  # Schedule C (2025) page 2, Part V items 1-9
AMORTIZATION_DESCRIPTION = "Amortization from Form 4562, line 44"


EXPENSE_LINES_BY_YEAR = {2024: EXPENSE_LINES, 2025: EXPENSE_LINES,
                         2026: EXPENSE_LINES[:10] + ("16c",) + EXPENSE_LINES[10:]}  # 2026 adds line 16c


class ScheduleCError(DiagnosticError):
    default_form = 'Schedule C (Form 1040)'
    default_fix = 'Correct the Schedule C amount or line named in the message, then recalculate.'
    pass


def _amt(v, label, signed=False):
    try:
        x = money(v)
    except ValueError as exc:
        raise ScheduleCError(f"{label}: {exc}") from None
    if not signed and x < 0:
        raise ScheduleCError(f"{label} cannot be negative.")
    return x


def _cogs_part3(p):
    """Part III lines 35 to 42: line 40 is 35 through 39, line 42 is 40 less 41."""
    keys = ("line35", "line36", "line37", "line38", "line39")
    total = sum((_amt(p.get(k, "0"), f"Part III {k}") for k in keys), Decimal("0"))
    ending = _amt(p.get("line41", "0"), "Part III line 41")
    return total - ending


def schedule_c(*, gross_receipts, returns, other_income, cogs, expenses,
               line27a=None, other_expenses, home_office, vehicle=None, form8829=False, part3=None,
               form4562_amortization=None, tax_year=2025, line27b=None, simplified_method=False) -> dict:
    if type(tax_year) is not int or tax_year not in EXPENSE_LINES_BY_YEAR:
        raise ScheduleCError(f"Schedule C is not built for tax year {tax_year!r}; use 2024, 2025 or 2026.")
    if form4562_amortization is not None and tax_year != 2025:
        raise ScheduleCError(
            f"Form 4562 Part VI/Section C amortization is not verified for tax year {tax_year!r}. "
            "Use the 2025 pinned Schedule C inputs.")
    # The entered Form 7205 line is 27a on the 2025 form and 27b on the 2024 form.
    energy_line, wrong_line = ("27a", "27b") if tax_year >= 2025 else ("27b", "27a")
    energy, wrong = (line27a, line27b) if tax_year >= 2025 else (line27b, line27a)
    if wrong is not None:
        raise ScheduleCError(f"Line {wrong_line} is figured from other_expenses on the {tax_year} Schedule C; "
                             f"the Form 7205 deduction is line {energy_line}.")
    if energy is None:
        raise ScheduleCError(f"Line {energy_line} (Form 7205 deduction, or 0) is required for {tax_year}.")
    extras = None
    if form4562_amortization is not None:
        try:
            extras = form4562_amortization_rules.return_wiring(form4562_amortization, tax_year=tax_year)
        except ValueError as exc:
            raise ScheduleCError(f"Form 4562 amortization: {exc}") from None
        if _amt(extras["line44"], "Form 4562 line 44") != 0:
            rows = list(other_expenses)
            if any(isinstance(row, (tuple, list)) and len(row) == 2 and "4562" in str(row[0]).lower()
                   for row in rows):
                raise ScheduleCError(
                    "other_expenses already lists a Form 4562 amortization row; give either that row "
                    "or form4562_amortization, not both.")
            if len(rows) >= PRINTED_OTHER_EXPENSE_ROWS:
                raise ScheduleCError(
                    f"Schedule C Part V has {PRINTED_OTHER_EXPENSE_ROWS} printed other-expense rows; no "
                    "statement page is built, so the Form 4562 line 44 amortization row does not fit.")
            rows.append((AMORTIZATION_DESCRIPTION, extras["line44"]))
            other_expenses = rows
    line1 = _amt(gross_receipts, "line 1")
    line2 = _amt(returns, "line 2")
    if line2 > line1:
        raise ScheduleCError("Line 2 returns cannot exceed line 1 gross receipts.")
    line3 = line1 - line2
    if part3 is not None:
        if cogs is not None:
            raise ScheduleCError("Enter cost of goods sold either as line 4 or as Part III, not both.")
        cogs_v = _cogs_part3(part3)
    else:
        cogs_v = _amt(cogs, "line 4 cost of goods sold")
    line4 = cogs_v
    line5 = line3 - line4
    line6 = _amt(other_income, "line 6 other income")
    line7 = line5 + line6
    expense_lines = EXPENSE_LINES_BY_YEAR[tax_year]
    for k in expenses:
        if k not in expense_lines:
            raise ScheduleCError(f"Unknown Schedule C expense line {k!r}.")
    exp_total = sum((_amt(expenses.get(k, "0"), f"line {k}") for k in expense_lines), Decimal("0"))
    energy_v = _amt(energy, f"line {energy_line}")
    other_v = sum((_amt(v, f"Part V {name}") for name, v in other_expenses), Decimal("0"))
    line28 = exp_total + energy_v + other_v
    line29 = line7 - line28
    line30 = _amt(home_office, "line 30 home office")
    if _amt(expenses.get("9", "0"), "line 9") > 0 and not vehicle:
        raise ScheduleCError("Line 9 car and truck expenses require Part IV vehicle information.")
    if vehicle is not None:
        for key in ("line43", "miles_business", "miles_total", "evidence", "other_vehicle", "available_off_duty"):
            if key not in vehicle:
                raise ScheduleCError(f"Part IV {key} is required.")
    if line30 > 0 and not (form8829 or simplified_method):
        raise ScheduleCError("Line 30 home office expenses require Form 8829 attached, or the simplified method.")
    line31 = line29 - line30
    f = lambda d: f"{d:.2f}"
    out = {"line3": f(line3), "line4": f(line4), "line5": f(line5), "line7": f(line7), f"line{wrong_line}": f(other_v),
           "line28": f(line28), "line29": f(line29), "line31": f(line31)}
    if tax_year != 2025:
        out["tax_year"] = tax_year
        out[f"line{energy_line}"] = f(energy_v)
    if extras is not None:
        out["form4562_amortization"] = extras
    return out
