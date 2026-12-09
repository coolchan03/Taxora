"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Captions pinned to the printed 2025 Form 1120-S (references/federal/irs/2025/f1120s--2025.pdf):
- Schedule K line 18 = combine lines 1 through 10, less lines 11 through 12e and 16f.
- Schedule M-1: 4 = lines 1 + 2 + 3; 7 = lines 5 + 6; line 8 = Schedule K line 18;
  result = line 4 - line 7 must equal line 8.
- Schedule M-2: 6 = lines 1 through 5 (line 4 loss is subtracted); 8 = line 6 - line 7.
- Schedule L: total assets line 15 must equal total liabilities and shareholders' equity line 27.

Exact Decimal money. Every printed input is required; a missing amount is refused, never zeroed.
"""
from decimal import Decimal

from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

ZERO = Decimal("0.00")
FORM_K = "Schedule K (Form 1120-S)"
FORM_M1 = "Schedule M-1 (Form 1120-S)"
FORM_M2 = "Schedule M-2 (Form 1120-S)"
FORM_L = "Schedule L (Form 1120-S)"

K_ADD_LINES = ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10")
K_SUBTRACT_LINES = ("11", "12a", "12b", "12c", "12d", "12e", "16f")
K_ALL_LINES = K_ADD_LINES + K_SUBTRACT_LINES


class Form1120SScheduleError(DiagnosticError, ValueError):
    """Backward-compatible structured refusal for invalid S-corporation schedules."""


def _refused(line, message, fix):
    raise Form1120SScheduleError(make("blocker", "Form 1120-S", line, message, fix))


def _req(form, label, value) -> Decimal:
    if value is None:
        _refused(label, f"Missing {form} input: {label}.", f"Enter the reviewed amount for {label}.")
    try:
        return money(value)
    except ValueError as exc:
        _refused(label, f"Invalid amount for {form} {label}: {exc}",
                 f"Enter a valid reviewed dollar amount for {label}.")


def k_line18(items: dict) -> Decimal:
    """Schedule K line 18 from the printed lines. Every printed line must be supplied."""
    unknown = [k for k in items if k not in K_ALL_LINES]
    if unknown:
        _refused(f"Schedule K line {unknown[0]}",
                 f"Schedule K line {unknown[0]!r} is not a printed line; refusing.",
                 "Use only the reviewed printed Schedule K lines.")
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
    l4 = _req(FORM_M2, "line 4 loss", loss)
    l5 = _req(FORM_M2, "line 5 other reductions", other_reductions)
    l7 = _req(FORM_M2, "line 7 distributions", distributions)
    return (l1 + l2 + l3 - l4 - l5) - l7


def m2_roll_forward_columns(columns: dict) -> dict:
    """Compute Schedule M-2 ending line 8 for all four printed columns."""
    expected = {"a", "b", "c", "d"}
    if not isinstance(columns, dict) or set(columns) != expected:
        _refused("Schedule M-2", "Schedule M-2 requires columns a, b, c and d.",
                 "Provide all four printed Schedule M-2 columns: a, b, c, and d.")
    result = {}
    required = {"beginning", "ordinary_income", "other_additions", "loss",
                "other_reductions", "distributions"}
    for column, values in columns.items():
        if not isinstance(values, dict) or set(values) != required:
            _refused(f"Schedule M-2 column {column}", f"Schedule M-2 column {column} is incomplete.",
                     "Provide every required amount in each Schedule M-2 column.")
        result[column] = m2_roll_forward(**values)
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


def _json_lines(values):
    return {key: f"{value:.2f}" for key, value in values.items()}


def review_schedule_record(record: dict) -> dict:
    """Validate and calculate a JSON-safe reviewed Form 1120-S schedule record."""
    if not isinstance(record, dict) or not record:
        _refused("Schedules", "Form 1120-S schedule review must be a non-empty mapping.",
                 "Provide a reviewed Schedule K, L, M-1, or M-2 mapping.")
    output = {}
    if "schedule_k" in record:
        schedule_k = record["schedule_k"]
        output["schedule_k"] = {"18": f"{k_line18(schedule_k):.2f}"}
    if "schedule_l" in record:
        value = record["schedule_l"]
        if not isinstance(value, dict):
            _refused("Schedule L", "Schedule L review must be a mapping.",
                     "Provide assets, liabilities, and equity mappings.")
        balanced, diagnostics = tie_schedule_l_1120s(value.get("assets"),
                                                      value.get("liabilities"),
                                                      value.get("equity"))
        if diagnostics:
            raise DiagnosticError(diagnostics[0])
        output["schedule_l"] = {"balanced": balanced}
    if "schedule_m1" in record:
        value = record["schedule_m1"]
        if not isinstance(value, dict):
            _refused("Schedule M-1", "Schedule M-1 review must be a mapping.",
                     "Provide the five reviewed Schedule M-1 inputs.")
        output["schedule_m1"] = _json_lines(m1_reconcile(**value))
    if "schedule_m2" in record:
        output["schedule_m2"] = {key: f"{value:.2f}"
                                  for key, value in m2_roll_forward_columns(record["schedule_m2"]).items()}
    if "k1" in record:
        value = record["k1"]
        if not isinstance(value, dict):
            _refused("K-1", "Schedule K-1 review must be a mapping.",
                     "Provide shareholder, entity, EIN, and reviewed K-1 lines.")
        from .form1120s_print import render_k1
        output["k1"] = render_k1(
            value.get("lines"), shareholder=value.get("shareholder"), tax_year=2025,
            entity_name=value.get("entity_name"), ein=value.get("ein"),
            captions=value.get("captions"), attachments=value.get("attachments"),
            checkboxes=value.get("checkboxes"))
    return output
