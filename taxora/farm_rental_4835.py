"""Form 4835 (Farm Rental Income and Expenses), 2025, net farm rental income to Schedule E line 40.

Lines from the printed 2025 Form 4835 (https://www.irs.gov/pub/irs-prior/f4835--2025.pdf,
sha256 8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c). Income lines 1 to 6,
line 7 total; expense lines 8 to 30g, line 31 total; line 32 net. Line 24 (seeds and plants) is
admitted. Income line 2a (1099-PATR gross) is refused: its taxable column is 2b. Review-only.

tax_year=2026: f4835--2026.pdf (sha256 56941be657db...): the same totals. Line 19b is vehicle loan interest and 19c other interest.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora.money import money

# Right-column income amounts for lines 1 through 6 (printed line 7 instruction).
INCOME_LINES = ("1", "2b", "3b", "4a", "4c", "5b", "5d", "6")
EXPENSE_LINES = ("8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19a", "19b", "20", "21",
                 "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b", "30c", "30d", "30e", "30f", "30g")


def expense_lines(year):
    """The expense lines printed for the year."""
    return tuple(part for line in EXPENSE_LINES for part in (("19b", "19c") if line == "19b" and year == 2026 else (line,)))


class FarmRentalError(DiagnosticError):
    default_form = 'Form 4835'
    default_fix = 'Correct the Form 4835 input named in the message, then recalculate.'
    pass


def _amt(v, label):
    try:
        x = money(v)
    except ValueError as exc:
        raise FarmRentalError(f"{label}: {exc}") from None
    if x < 0:
        raise FarmRentalError(f"{label} cannot be negative.")
    return x


def farm_rental_4835(*, income, expenses, tax_year=2025) -> dict:
    if type(tax_year) is not int or tax_year not in (2025, 2026):
        raise FarmRentalError("Form 4835 is built for 2025 and 2026.")
    for k in income:
        if k not in INCOME_LINES:
            raise FarmRentalError(f"Form 4835 income line {k!r} is not built.")
    for k in expenses:
        if k not in expense_lines(tax_year):
            raise FarmRentalError(f"Form 4835 expense line {k!r} is not built.")
    line7 = sum((_amt(v, f"line {k}") for k, v in income.items()), Decimal("0"))
    line31 = sum((_amt(v, f"line {k}") for k, v in expenses.items()), Decimal("0"))
    line32 = line7 - line31
    f = lambda d: f"{d:.2f}"
    return {"tax_year": tax_year, "line7": f(line7), "line31": f(line31), "line32": f(line32)}
