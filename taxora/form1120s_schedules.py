"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Captions pinned to the printed 2025 Form 1120-S (references/federal/irs/2025/f1120s--2025.pdf):
- Schedule K line 18 = lines 1-10, less lines 11-12e and 16f. Credits,
  tax-exempt income, and nondeductible expenses are separately reported and
  are not included in this reconciliation line.
- Schedule M-1: 4 = lines 1 + 2 + 3; 7 = lines 5 + 6; line 8 = Schedule K line 18;
  result = line 4 - line 7 must equal line 8.
- Schedule M-2: 6 = lines 1 through 5 (line 4 loss is subtracted); 8 = line 6 - line 7.
- Schedule L: total assets line 15 must equal total liabilities and shareholders' equity line 27.

Exact Decimal money. Every printed input is required; a missing amount is refused, never zeroed.
Source pins: Form 1120-S SHA-256 c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d;
Instructions SHA-256 eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2.
M-2 account allocations remain reviewed inputs; the helper does not infer distribution elections
or shareholder-specific tax effects.
"""
from decimal import Decimal

from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import make
from taxora.money import money
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
FORM_K = "Schedule K (Form 1120-S)"
FORM_M1 = "Schedule M-1 (Form 1120-S)"
FORM_M2 = "Schedule M-2 (Form 1120-S)"
FORM_L = "Schedule L (Form 1120-S)"

# The complete printed line 18 formula. Other Schedule K entries such as
# credits, tax-exempt income, and nondeductible expenses are not part of it.
K_ADD_LINES = ("1", "2", "3a", "3b", "3c", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10")
K_SUBTRACT_LINES = ("11", "12a", "12b", "12c", "12d", "12e", "16f")
K_ALL_LINES = ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
               "11", "12a", "12b", "12c", "12d", "12e", "16f")

L_ASSET_LINES = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9", "10a", "10b",
                 "11a", "11b", "12", "13a", "13b", "14")
L_LIABILITY_EQUITY_LINES = ("16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")
L_CONTRA_LINES = {"2b", "10b", "11b", "13b", "26"}


def _req(form, label, value) -> Decimal:
    if value is None:
        raise refuse("Form 1120-S", "Form 1120-S", f"Missing {form} input: {label}.", "Correct the entry named in the message, then try again.")
    try:
        return money(value)
    except ValueError as exc:
        raise refuse("Form 1120-S", "Form 1120-S", f"Invalid amount for {form} {label}: {exc}", "Correct the entry named in the message, then try again.") from None
def schedule_k_1120s(items: dict) -> dict:
    """Compute Schedule K lines 3c and 18; all printed component lines are required."""
    unknown = [k for k in items if k not in K_ALL_LINES]
    if unknown:
        raise refuse("Form 1120-S", "Schedule K", f"Schedule K line {unknown[0]!r} is not a printed line; refusing.", "Correct the Schedule K line entries named in the message, then try again.")
    total = ZERO
    for key in ("1", "2", "4", "5a", "6", "7", "8a", "9", "10"):
        total += _req(FORM_K, f"line {key}", items.get(key))
    line3a = _req(FORM_K, "line 3a other gross rental income (loss)", items.get("3a"))
    line3b = _req(FORM_K, "line 3b expenses from other rental activities", items.get("3b"))
    line3c = line3a - line3b
    total += line3c
    for key in K_SUBTRACT_LINES:
        total -= _req(FORM_K, f"line {key}", items.get(key))
    return {"3c": line3c, "18": total}


def k_line18(items: dict) -> Decimal:
    """Compatibility wrapper returning Schedule K line 18 only."""
    return schedule_k_1120s(items)["18"]


def k_income_loss_reconciliation(items: dict) -> Decimal:
    """Compute Schedule K line 18: lines 1-10 less 11-12e and 16f."""
    return schedule_k_1120s(items)["18"]


# Backward-compatible name retained for existing callers.
k_income_deduction_subtotal = k_income_loss_reconciliation


def m1_reconcile(*, net_income_per_books, income_k_not_books, expenses_books_not_k=None,
                 income_books_not_k, deductions_k_not_books, depreciation_books_not_k=None,
                 travel_entertainment_books_not_k=None) -> dict:
    """Schedule M-1 lines 1 through 8 and the result (line 4 less line 7)."""
    l1 = _req(FORM_M1, "line 1 net income per books", net_income_per_books)
    l2 = _req(FORM_M1, "line 2 income on Schedule K not on books", income_k_not_books)
    if depreciation_books_not_k is not None or travel_entertainment_books_not_k is not None:
        if depreciation_books_not_k is None or travel_entertainment_books_not_k is None or expenses_books_not_k is not None:
            raise refuse("Form 1120-S", "Schedule M-1", "Provide M-1 line 3 as either the aggregate or both printed detail rows.", "Correct the Schedule M-1 line 3 entries, then try again.")
        l3a = _req(FORM_M1, "line 3a depreciation", depreciation_books_not_k)
        l3b = _req(FORM_M1, "line 3b travel and entertainment", travel_entertainment_books_not_k)
        l3 = l3a + l3b
    else:
        l3 = _req(FORM_M1, "line 3 expenses on books not on Schedule K", expenses_books_not_k)
        l3a, l3b = l3, ZERO
    l5 = _req(FORM_M1, "line 5 income on books not on Schedule K", income_books_not_k)
    l6 = _req(FORM_M1, "line 6 deductions on Schedule K not on books", deductions_k_not_books)
    l4 = l1 + l2 + l3
    l7 = l5 + l6
    return {"1": l1, "2": l2, "3a": l3a, "3b": l3b, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7,
            "result": l4 - l7}


def m1_tie_to_k18(result: Decimal, k18) -> list:
    """Schedule M-1 result must equal Schedule K line 18. Returns [] or one blocker."""
    target = k18 if isinstance(k18, Decimal) else money(k18)
    if result == target:
        return []
    return [make(
        "blocker", FORM_M1, "line 4 less line 7 / Schedule K line 18",
        f"Schedule M-1 result {result} does not equal Schedule K line 18 {target}.",
        "Correct the M-1 reconciling items so line 4 less line 7 equals Schedule K line 18.",
    )]


def m2_roll_forward(*, beginning, ordinary_income, other_additions, loss,
                    other_reductions, distributions, account="aaa",
                    net_negative_adjustment="0.00", pre_distribution_aaa=None) -> Decimal:
    """Compute one 2025 Schedule M-2 column, line 8.

    The schedule has four columns; call once per account (`aaa`, `pttep`, `ae_and_p`,
    or `oaa`). Entries for lines 2-7 are the reviewed amounts applicable to that
    account after the instructions' allocation and ordering rules. AAA's optional
    `pre_distribution_aaa` mode applies distributions before the net negative
    adjustment, with distributions limited to the positive pre-distribution balance.
    """
    if account not in {"aaa", "pttep", "ae_and_p", "oaa"}:
        raise refuse("Form 1120-S", "Schedule M-2", "Schedule M-2 account must be aaa, pttep, ae_and_p, or oaa.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
    l1 = _req(FORM_M2, f"{account} line 1 balance at beginning of year", beginning)
    l2 = _req(FORM_M2, f"{account} line 2 ordinary income", ordinary_income)
    l3 = _req(FORM_M2, f"{account} line 3 other additions", other_additions)
    l4 = _req(FORM_M2, f"{account} line 4 loss", loss)
    l5 = _req(FORM_M2, f"{account} line 5 other reductions", other_reductions)
    l7 = _req(FORM_M2, f"{account} line 7 distributions", distributions)
    if any(value < ZERO for value in (l2, l3, l4, l5, l7)):
        raise refuse("Form 1120-S", "Schedule M-2", f"Schedule M-2 {account} lines 2-7 are entered as nonnegative amounts.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
    line6_before_distribution = l1 + l2 + l3 - l4 - l5
    if account == "aaa" and pre_distribution_aaa is not None:
        pre_distribution = _req(FORM_M2, "AAA before distributions and net negative adjustment", pre_distribution_aaa)
        if pre_distribution < ZERO:
            raise refuse("Form 1120-S", "Schedule M-2", "AAA before distributions cannot be negative.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        net_negative = _req(FORM_M2, "AAA net negative adjustment", net_negative_adjustment)
        if net_negative < ZERO:
            raise refuse("Form 1120-S", "Schedule M-2", "AAA net negative adjustment must be entered as a positive amount.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        applied_distribution = min(l7, pre_distribution)
        return pre_distribution - applied_distribution - net_negative
    if pre_distribution_aaa is not None or money(net_negative_adjustment) != ZERO:
        raise refuse("Form 1120-S", "Schedule M-2", "AAA distribution-order inputs are valid only for the AAA account with pre_distribution_aaa.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
    return line6_before_distribution - l7


def m2_four_columns(*, aaa, pttep, accumulated_earnings_profits, oaa,
                    aaa_net_negative_adjustment="0.00", aaa_pre_distribution_balance=None) -> dict:
    """Return line totals 1-8 for all four printed Schedule M-2 accounts.

    Each column object contains reviewed printed line amounts under keys `1` through
    `7`; no allocation is inferred across the accounts. Each column's line 8 is
    computed as line 6 less line 7. For AAA, callers may supply the amount at the
    close of year before the net negative adjustment and that adjustment separately;
    this computes distribution reduction (limited to that pre-distribution balance)
    before applying the net negative adjustment, as instructed.
    """
    accounts = {
        "a": ("aaa", aaa),
        "b": ("pttep", pttep),
        "c": ("ae_and_p", accumulated_earnings_profits),
        "d": ("oaa", oaa),
    }
    output = {}
    for column, (account, values) in accounts.items():
        if type(values) is not dict:
            raise refuse("Form 1120-S", "Schedule M-2", f"Schedule M-2 column ({column}) {account} inputs must be an object.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        expected = {"1", "2", "3", "4", "5", "7"}
        if set(values) != expected:
            raise refuse("Form 1120-S", "Schedule M-2", f"Schedule M-2 column ({column}) requires exactly printed lines 1-5 and 7.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        l1, l2, l3, l4, l5, l7 = (
            _req(FORM_M2, f"column ({column}) line {line}", values[line])
            for line in ("1", "2", "3", "4", "5", "7")
        )
        l6 = l1 + l2 + l3 - l4 - l5
        if any(value < ZERO for value in (l2, l3, l4, l5, l7)):
            raise refuse("Form 1120-S", "Schedule M-2", f"Schedule M-2 column ({column}) lines 2-5 and 7 are positive amounts.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        if account == "aaa" and aaa_pre_distribution_balance is not None:
            pre_distribution = _req(FORM_M2, "AAA before distributions and net negative adjustment",
                                    aaa_pre_distribution_balance)
            negative_adjustment = _req(FORM_M2, "AAA net negative adjustment", aaa_net_negative_adjustment)
            if pre_distribution < ZERO or negative_adjustment < ZERO:
                raise refuse("Form 1120-S", "Schedule M-2", "AAA pre-distribution balance and net negative adjustment must be nonnegative.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
            l8 = pre_distribution - min(l7, pre_distribution) - negative_adjustment
        elif account == "aaa" and money(aaa_net_negative_adjustment) != ZERO:
            raise refuse("Form 1120-S", "Schedule M-2", "AAA net negative adjustment requires a pre-distribution AAA balance.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
        else:
            l8 = l6 - l7
        output[column] = {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5,
                          "6": l6, "7": l7, "8": l8}
    return output


def _nonnegative_amount(form, label, value) -> Decimal:
    amount = _req(form, label, value)
    if amount < ZERO:
        raise refuse("Form 1120-S", "Form 1120-S", f"{form} {label} must be entered as a nonnegative amount.", "Correct the entry named in the message, then try again.")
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
        raise refuse("Form 1120-S", "Schedule M-2", "Schedule M-2 requires exactly columns a, b, c, and d.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
    result = {}
    for column in M2_COLUMNS:
        values = columns[column]
        if type(values) is not dict or set(values) != set(M2_INPUT_LINES):
            raise refuse("Form 1120-S", "Schedule M-2", f"Schedule M-2 column ({column}) requires lines 1, 2, 3, 4, 5, and 7.", "Correct the Schedule M-2 entries for the account named in the message, then try again.")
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


def schedule_l_1120s(beginning: dict, ending: dict) -> dict:
    """Compute printed Schedule L lines 15 and 27 for both book balance columns.

    Each period object must contain all printed asset lines and liability/equity
    lines except computed totals 15 and 27. Contra lines are entered as negative
    amounts so the totals can be summed exactly as displayed.
    """
    output = {}
    for period_name, data in (("beginning", beginning), ("ending", ending)):
        if type(data) is not dict:
            raise refuse("Form 1120-S", "Schedule L", f"Schedule L {period_name} balances must be an object.", "Correct the Schedule L balance entries (all printed rows, nonnegative unless a contra account), then try again.")
        expected = set(L_ASSET_LINES) | set(L_LIABILITY_EQUITY_LINES)
        if set(data) != expected:
            missing = sorted(expected - set(data))
            extra = sorted(set(data) - expected)
            detail = f"missing line {missing[0]}" if missing else f"unknown line {extra[0]}"
            raise refuse("Form 1120-S", "Schedule L", f"Schedule L {period_name} balances require all printed rows; {detail}.", "Correct the Schedule L balance entries (all printed rows, nonnegative unless a contra account), then try again.")
        values = {line: _req(FORM_L, f"{period_name} line {line}", data[line]) for line in expected}
        for line in L_CONTRA_LINES:
            if values[line] > ZERO:
                raise refuse("Form 1120-S", "Schedule L", f"Schedule L line {line} contra account must be entered as a negative amount.", "Correct the Schedule L balance entries (all printed rows, nonnegative unless a contra account), then try again.")
        for line, amount in values.items():
            if line not in L_CONTRA_LINES and amount < ZERO:
                raise refuse("Form 1120-S", "Schedule L", f"Schedule L line {line} cannot be negative in this input model.", "Correct the Schedule L balance entries (all printed rows, nonnegative unless a contra account), then try again.")
        line15 = sum((values[line] for line in L_ASSET_LINES), ZERO)
        line27 = sum((values[line] for line in L_LIABILITY_EQUITY_LINES), ZERO)
        output[period_name] = {**values, "15": line15, "27": line27,
                               "balanced": line15 == line27,
                               "difference": line15 - line27}
    return output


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


def reconcile_s_corp_income(*, schedule_k_items, m1_inputs, page1_line22, shareholder_k1_box1):
    """Review the 2025 Schedule K/M-1/page-1/K-1 ordinary-income reconciliation as one gate."""
    schedule_k = schedule_k_1120s(schedule_k_items)
    m1 = m1_reconcile(**m1_inputs)
    diagnostics = []
    diagnostics.extend(m1_tie_to_k18(m1["result"], schedule_k["18"]))
    diagnostics.extend(tie_k1_ordinary_to_line22(shareholder_k1_box1, page1_line22))
    return {"schedule_k": schedule_k, "schedule_m1": m1, "diagnostics": diagnostics,
            "balanced": not diagnostics}
