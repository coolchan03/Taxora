"""Mississippi 2025 Form 83-150 nonbusiness income schedule, lines 1a-2."""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal("0")
DOLLAR = Decimal("1")
FORM_SHA256 = "36a3c2ff344dc19e2a8c7e2376f5b2f94f2a50c1ad56da6025173af003503657"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"
LINES = tuple(f"1{letter}" for letter in "abcdefghi")


class MississippiNonbusinessError(DiagnosticError):
    default_form = 'Mississippi Form 83-150'
    default_fix = 'Supply the Mississippi Form 83-150 input named in the message, then recalculate.'
    pass


def _amount(value, label, *, nonnegative=False):
    if value is None:
        raise MississippiNonbusinessError(f"Missing Form 83-150 input: {label}.")
    try:
        amount = money(str(value))
    except ValueError as exc:
        raise MississippiNonbusinessError(f"Invalid Form 83-150 {label}: {exc}") from None
    if nonnegative and amount < ZERO:
        raise MississippiNonbusinessError(f"Form 83-150 {label} cannot be negative.")
    return amount.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def compute_83_150(*, rows):
    """Compute line 2 everywhere and Mississippi net nonbusiness income/loss.

    Each printed item must be present once. Income/loss may be signed; the directly
    allocable related-expense columns are nonnegative amounts.
    """
    require_state_package("MS")
    if not isinstance(rows, (list, tuple)) or len(rows) != len(LINES):
        raise MississippiNonbusinessError("Form 83-150 requires one row for each printed line 1a through 1i.")
    result_rows = {}
    for row in rows:
        fields = {"line", "everywhere_income_loss", "mississippi_income_loss",
                  "everywhere_related_expenses", "mississippi_related_expenses"}
        if not isinstance(row, dict) or set(row) != fields:
            raise MississippiNonbusinessError("Form 83-150 rows must provide exactly line, income/loss and related-expense columns A-D.")
        line = row["line"]
        if line not in LINES or line in result_rows:
            raise MississippiNonbusinessError("Form 83-150 line IDs must be unique printed lines 1a through 1i.")
        col_a = _amount(row["everywhere_income_loss"], f"line {line} column A income/loss")
        col_b = _amount(row["mississippi_income_loss"], f"line {line} column B income/loss")
        col_c = _amount(row["everywhere_related_expenses"], f"line {line} column C expense", nonnegative=True)
        col_d = _amount(row["mississippi_related_expenses"], f"line {line} column D expense", nonnegative=True)
        result_rows[line] = {"A": col_a, "B": col_b, "C": col_c, "D": col_d,
                             "E": col_a - col_c, "F": col_b - col_d}
    if set(result_rows) != set(LINES):
        raise MississippiNonbusinessError("Form 83-150 is missing one or more printed lines 1a through 1i.")
    ordered = {line: result_rows[line] for line in LINES}
    totals = {col: sum((row[col] for row in ordered.values()), ZERO) for col in "ABCDEF"}
    return {
        "form": "Mississippi Form 83-150",
        "tax_year": 2025,
        "rows": ordered,
        "line2": {"A": totals["A"], "B": totals["B"], "C": totals["C"],
                  "D": totals["D"], "E": totals["E"], "F": totals["F"]},
        "line17_everywhere_net": totals["E"],
        "line21_mississippi_net": totals["F"],
        "source_hashes": {"form_83_150_2025": FORM_SHA256,
                          "instructions_83_100_2025": INSTRUCTIONS_SHA256},
    }
