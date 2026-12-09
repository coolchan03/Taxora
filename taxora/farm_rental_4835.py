"""Form 4835 (Farm Rental Income and Expenses), 2025, net farm rental income to Schedule E line 40.

Lines from the printed 2025 Form 4835 (https://www.irs.gov/pub/irs-prior/f4835--2025.pdf,
sha256 8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c). Income lines 1 to 6,
line 7 total; expense lines 8 to 30g, line 31 total; line 32 net. Line 24 (seeds and plants) is
admitted. Income line 2a (1099-PATR gross) is refused: its taxable column is 2b. Review-only.
"""
from decimal import Decimal
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

# Right-column income amounts for lines 1 through 6 (printed line 7 instruction).
INCOME_LINES = ("1", "2b", "3b", "4c", "5b", "5d", "6")
EXPENSE_LINES = ("8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19a", "19b", "20", "21",
                 "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b", "30c", "30d", "30e", "30f", "30g")


class FarmRentalError(DiagnosticError):
    """Backward-compatible structured refusal for invalid Form 4835 inputs."""


def _refused(line, message, fix):
    raise FarmRentalError(make("blocker", "Form 4835", line, message, fix))


def _amt(v, label):
    try:
        x = money(v)
    except ValueError as exc:
        _refused(label, f"{label}: {exc}", "Enter a valid nonnegative dollar amount for this Form 4835 line.")
    if x < 0:
        _refused(label, f"{label} cannot be negative.", "Enter a nonnegative reviewed amount.")
    return x


def farm_rental_4835(*, income, expenses) -> dict:
    for k in income:
        if k not in INCOME_LINES:
            _refused(k, f"Form 4835 income line {k!r} is not built.",
                     "Use a reviewed supported Form 4835 income line.")
    for k in expenses:
        if k not in EXPENSE_LINES:
            _refused(k, f"Form 4835 expense line {k!r} is not built.",
                     "Use a reviewed supported Form 4835 expense line.")
    line7 = sum((_amt(v, f"line {k}") for k, v in income.items()), Decimal("0"))
    line31 = sum((_amt(v, f"line {k}") for k, v in expenses.items()), Decimal("0"))
    line32 = line7 - line31
    f = lambda d: f"{d:.2f}"
    return {"line7": f(line7), "line31": f(line31), "line32": f(line32)}

def review_record(record):
    """Validate and calculate a reviewed Form 4835 record."""
    if not isinstance(record, dict) or set(record) != {"income", "expenses"}:
        _refused("review record", "Form 4835 review requires income and expenses fields.",
                 "Provide exactly the reviewed Form 4835 income and expense lines.")
    if not isinstance(record["income"], dict) or not isinstance(record["expenses"], dict):
        _refused("review record", "Form 4835 review fields must be objects.",
                 "Provide reviewed income and expense line mappings.")
    return farm_rental_4835(income=record["income"], expenses=record["expenses"])
