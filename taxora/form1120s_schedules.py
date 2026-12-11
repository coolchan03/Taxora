"""Form 1120-S (2025) Schedule K subtotal, Schedule M-1, M-2 and Schedule L tie-outs.

Captions pinned to the printed 2025 Form 1120-S (references/federal/irs/2025/f1120s--2025.pdf):
- Schedule K income/deduction subtotal = lines 1-10, less lines 11-12e and 16f;
  this is not line 18, which also requires credit and other Schedule K lines.
- Schedule M-1: 4 = lines 1 + 2 + 3; 7 = lines 5 + 6; line 8 = Schedule K line 18;
  result = line 4 - line 7 must equal line 8.
- Schedule M-2: 6 = lines 1 through 5 (line 4 loss is subtracted); 8 = line 6 - line 7.
- Schedule L: total assets line 15 must equal total liabilities and shareholders' equity line 27.

Exact Decimal money. Every printed input is required; a missing amount is refused, never zeroed.
"""
from decimal import Decimal

from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import make
from taxora.money import money

ZERO = Decimal("0.00")
FORM_K = "Schedule K (Form 1120-S)"
FORM_M1 = "Schedule M-1 (Form 1120-S)"
FORM_M2 = "Schedule M-2 (Form 1120-S)"
FORM_L = "Schedule L (Form 1120-S)"

# This is only the income-and-deduction subtotal. The printed line 18 also
# includes credit lines 13a-13g and 13z, tax-exempt income line 16a, and
# nondeductible expenses line 16c. Their classifications and Schedule K
# adjustments are not implemented here, so do not expose this as line 18.
K_ADD_LINES = ("1", "2", "3a", "3b", "3c", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10")
K_SUBTRACT_LINES = ("11", "12a", "12b", "12c", "12d", "12e", "16f")
K_ALL_LINES = K_ADD_LINES + K_SUBTRACT_LINES


def _req(form, label, value) -> Decimal:
    if value is None:
        raise ValueError(f"Missing {form} input: {label}.")
    try:
        return money(value)
    except ValueError as exc:
        raise ValueError(f"Invalid amount for {form} {label}: {exc}") from None


def k_income_deduction_subtotal(items: dict) -> Decimal:
    """Return only the line 1-12e/16f subtotal; this is not Schedule K line 18."""
    unknown = [k for k in items if k not in K_ALL_LINES]
    if unknown:
        raise ValueError(f"Schedule K line {unknown[0]!r} is not a printed line; refusing.")
    total = ZERO
    for key in K_ADD_LINES:
        total += _req(FORM_K, f"line {key}", items.get(key))
    for key in K_SUBTRACT_LINES:
        total -= _req(FORM_K, f"line {key}", items.get(key))
    return total


def m1_reconcile(*, net_income_per_books, income_k_not_books, expenses_books_not_k,
                 income_books_not_k, deductions_k_not_books) -> dict:
    """Schedule M-1 lines 1 through 8 and the result (line 4 less line 7)."""
    l1 = _req(FORM_M1, "line 1 net income per books", net_income_per_books)
    l2 = _req(FORM_M1, "line 2 income on Schedule K not on books", income_k_not_books)
    l3 = _req(FORM_M1, "line 3 expenses on books not on Schedule K", expenses_books_not_k)
    l5 = _req(FORM_M1, "line 5 income on books not on Schedule K", income_books_not_k)
    l6 = _req(FORM_M1, "line 6 deductions on Schedule K not on books", deductions_k_not_books)
    l4 = l1 + l2 + l3
    l7 = l5 + l6
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7,
            "result": l4 - l7}


def m1_tie_to_k18(result: Decimal, k18) -> list:
    """Schedule M-1 result must equal Schedule K line 18. Returns [] or one blocker."""
    target = money(k18)
    if result == target:
        return []
    return [make(
        "blocker", FORM_M1, "line 4 less line 7 / Schedule K line 18",
        f"Schedule M-1 result {result} does not equal Schedule K line 18 {target}.",
        "Correct the M-1 reconciling items so line 4 less line 7 equals Schedule K line 18.",
    )]


def m2_roll_forward(*, beginning, ordinary_income, other_additions, loss,
                    other_reductions, distributions) -> Decimal:
    """Schedule M-2 one column: line 8 = (lines 1 + 2 + 3 - 4 - 5) - 7.

    Printed line 4 (loss) and line 5 (other reductions) are entered as positive amounts and subtracted.
    """
    l1 = _req(FORM_M2, "line 1 balance at beginning of year", beginning)
    l2 = _req(FORM_M2, "line 2 ordinary income", ordinary_income)
    l3 = _req(FORM_M2, "line 3 other additions", other_additions)
    l4 = _nonnegative_amount(FORM_M2, "line 4 loss", loss)
    l5 = _nonnegative_amount(FORM_M2, "line 5 other reductions", other_reductions)
    l7 = _nonnegative_amount(FORM_M2, "line 7 distributions", distributions)
    return (l1 + l2 + l3 - l4 - l5) - l7


def _nonnegative_amount(form, label, value) -> Decimal:
    amount = _req(form, label, value)
    if amount < ZERO:
        raise ValueError(f"{form} {label} must be entered as a nonnegative amount.")
    return amount


M2_COLUMNS = ("a", "b", "c", "d")
M2_INPUT_LINES = ("1", "2", "3", "4", "5", "7")


def m2_roll_forward_all_columns(columns: dict) -> dict:
    """Compute Schedule M-2 lines 6 and 8 for all four printed 1120-S columns.

    Lines 1, 2, and 3 are signed amounts. Losses (line 4), other reductions
    (line 5), and distributions (line 7) are nonnegative magnitudes and are
    subtracted. The caller supplies reviewed source workpapers for each column;
    this function performs only the printed arithmetic.
    """
    if type(columns) is not dict or set(columns) != set(M2_COLUMNS):
        raise ValueError("Schedule M-2 requires exactly columns a, b, c, and d.")
    result = {}
    for column in M2_COLUMNS:
        values = columns[column]
        if type(values) is not dict or set(values) != set(M2_INPUT_LINES):
            raise ValueError(f"Schedule M-2 column ({column}) requires lines 1, 2, 3, 4, 5, and 7.")
        line = {key: _req(FORM_M2, f"column ({column}) line {key}", values[key])
                for key in ("1", "2", "3")}
        for key in ("4", "5", "7"):
            line[key] = _nonnegative_amount(FORM_M2, f"column ({column}) line {key}", values[key])
        line["6"] = line["1"] + line["2"] + line["3"] - line["4"] - line["5"]
        line["8"] = line["6"] - line["7"]
        result[column] = line
    return result


def tie_schedule_l_1120s(assets: dict, liabilities: dict, equity: dict):
    """Schedule L line 15 (total assets) must equal line 27 (liabilities plus equity)."""
    result = check_balance_sheet(assets, liabilities, equity)
    if result.balanced:
        return True, []
    diag = make(
        "blocker", FORM_L, "15 / 27",
        f"Total assets {result.left_total} do not equal total liabilities and shareholders' equity "
        f"{result.right_total}; difference {result.difference}.",
        "Correct the end-of-year balances so Schedule L line 15 equals line 27.",
    )
    return False, [diag]


def tie_k1_ordinary_to_line22(total_k1_box1, line22) -> list:
    """Sum of shareholders' K-1 box 1 ordinary business income must equal page 1 line 22
    (ordinary business income (loss), as laid out in taxora/form1120s_chain.py)."""
    total = _req("Form 1120-S", "sum of Schedule K-1 box 1", total_k1_box1)
    line = _req("Form 1120-S", "page 1 line 22", line22)
    if total == line:
        return []
    return [make(
        "blocker", "Form 1120-S", "22 / K-1 box 1",
        f"Form 1120-S page 1 line 22 ordinary business income {line} does not equal the total of "
        f"shareholders' K-1 box 1 amounts {total}.",
        "Correct the box 1 allocations on the K-1s or the page 1 computation so both match.",
    )]
