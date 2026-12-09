"""Form 1065 (2025) Schedules L, M-1, M-2 tie-outs and the Schedule K-1 print model.

Line numbers are pinned to the printed 2025 Form 1065 (irs-prior/f1065--2025.pdf, sha256 0f19f556...)
and the printed 2025 Schedule K-1 (irs-prior/f1065sk1--2025.pdf, sha256 66098d4d...).

Schedule L (1065): total assets = line 14; total liabilities and capital = line 22.
Schedule M-1 (1065): line 5 = 1..4; line 8 = 6+7; line 9 = 5-8; line 9 must equal the
  Analysis of Net Income (Loss) per Return, line 1.
Schedule M-2 (1065): line 5 = 1+2a+2b+3+4; line 8 = 6a+6b+7; line 9 = 5-8 (end-of-year capital).
  Line 3 = M-1 line 9 (per 2025 Form 1065 instructions, Schedule M-2 line 3).
  Line 9 = total of partners' ending capital accounts in item L of all Schedules K-1
  (per 2025 Form 1065 instructions, Schedule M-2 line 9).

Schedule M-2 (1065) is a partners' capital analysis. It is NOT the 1120 retained-earnings M-2
in taxora/schedule_m2.py, so the 1120 line layout is not reused here.
Shared primitives reused: money(), diagnostics.make(), balance_check.check_balance_sheet().

Refused, not built here: Schedule M-3 (Form 1065), and Schedule K-1 boxes that need codes,
statements or checkbox logic (boxes 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23).
Missing input is refused; it is never zeroed. Synthetic amounts only in tests.
"""
from dataclasses import dataclass
from decimal import Decimal

from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

SCHEDULE_L = "Schedule L"
SCHEDULE_M1 = "Schedule M-1"
SCHEDULE_M2 = "Schedule M-2"
SCHEDULE_K1 = "Schedule K-1 (Form 1065)"


class Form1065ScheduleError(DiagnosticError, ValueError):
    """Backward-compatible structured refusal for invalid partnership schedules."""


def _refused(line, message, fix):
    raise Form1065ScheduleError(make("blocker", "Form 1065", line, message, fix))

L_TOTAL_ASSETS_LINE = "14"
L_TOTAL_LIAB_CAPITAL_LINE = "22"


def _req(form_name, value) -> Decimal:
    if value is None:
        _refused(form_name, f"Missing {form_name} input.", f"Enter the reviewed amount for {form_name}.")
    return money(value)


def _non_negative(form_name, value) -> Decimal:
    amount = _req(form_name, value)
    if amount < 0:
        _refused(form_name, f"{form_name} cannot be negative; enter it as a positive amount.",
                 f"Enter {form_name} as a nonnegative reviewed amount.")
    return amount


# ---------- Schedule L ----------

def tie_schedule_l_1065(assets: dict, liabilities: dict, capital: dict):
    """Return (balanced, diagnostics). Line 14 total assets must equal line 22."""
    result = check_balance_sheet(assets, liabilities, capital)
    if result.balanced:
        return True, []
    diag = make(
        "blocker", SCHEDULE_L, f"{L_TOTAL_ASSETS_LINE} / {L_TOTAL_LIAB_CAPITAL_LINE}",
        f"Total assets {result.left_total} do not equal total liabilities and capital "
        f"{result.right_total}; difference {result.difference}.",
        "Correct the end-of-year balances in the accounts listed for the side with the difference "
        "so that Schedule L line 14 equals line 22.",
    )
    return False, [diag]


# ---------- Schedule M-1 ----------

def m1_1065(net_income_per_books, income_on_k_not_books, guaranteed_payments,
            expenses_on_books_not_on_k, tax_exempt_interest, deductions_on_k_not_books) -> dict:
    """Lines 1-9 of Schedule M-1 (1065). Line 2 is income on Schedule K not on books;
    line 3 guaranteed payments; line 4 expenses on books not on Schedule K; line 6a tax-exempt
    interest (income on books not on K); line 7a deductions on K not charged to books.
    Every printed input is required; blank is refused, never zeroed."""
    l1 = _req("Schedule M-1 line 1", net_income_per_books)
    l2 = _req("Schedule M-1 line 2", income_on_k_not_books)
    l3 = _req("Schedule M-1 line 3", guaranteed_payments)
    l4 = _req("Schedule M-1 line 4", expenses_on_books_not_on_k)
    l6 = _non_negative("Schedule M-1 line 6", tax_exempt_interest)
    l7 = _non_negative("Schedule M-1 line 7", deductions_on_k_not_books)
    l5 = l1 + l2 + l3 + l4
    l8 = l6 + l7
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5,
            "6": l6, "7": l7, "8": l8, "9": l5 - l8}


def tie_m1_to_analysis(line9: Decimal, analysis_line1) -> list:
    """Schedule M-1 line 9 must equal Analysis of Net Income (Loss) per Return, line 1."""
    analysis = _req("Analysis of Net Income line 1", analysis_line1)
    if line9 == analysis:
        return []
    return [make(
        "blocker", SCHEDULE_M1, "9 / Analysis line 1",
        f"Schedule M-1 line 9 {line9} does not equal Analysis of Net Income (Loss) per Return "
        f"line 1 {analysis}.",
        "Correct the M-1 reconciling items or the Schedule K amounts so both match.",
    )]


# ---------- Schedule M-2 ----------

def m2_1065(beginning, contrib_cash, contrib_property, net_income, other_increases,
            distributions_cash, distributions_property, other_decreases) -> dict:
    """Lines 1-9 of Schedule M-2 (1065), partners' capital analysis."""
    l1 = _req("Schedule M-2 line 1", beginning)
    l2a = _non_negative("Schedule M-2 line 2a", contrib_cash)
    l2b = _non_negative("Schedule M-2 line 2b", contrib_property)
    l3 = _req("Schedule M-2 line 3", net_income)
    l4 = _non_negative("Schedule M-2 line 4", other_increases)
    l6a = _non_negative("Schedule M-2 line 6a", distributions_cash)
    l6b = _non_negative("Schedule M-2 line 6b", distributions_property)
    l7 = _non_negative("Schedule M-2 line 7", other_decreases)
    l5 = l1 + l2a + l2b + l3 + l4
    l8 = l6a + l6b + l7
    return {"1": l1, "2a": l2a, "2b": l2b, "3": l3, "4": l4, "5": l5,
            "6a": l6a, "6b": l6b, "7": l7, "8": l8, "9": l5 - l8}


def tie_m2_line3_to_m1(line3: Decimal, m1_line9) -> list:
    """Schedule M-2 line 3 must equal Schedule M-1 line 9."""
    m1 = _req("Schedule M-1 line 9", m1_line9)
    if line3 == m1:
        return []
    return [make(
        "blocker", SCHEDULE_M2, "3 / M-1 line 9",
        f"Schedule M-2 line 3 {line3} does not equal Schedule M-1 line 9 {m1}.",
        "Correct the net income on Schedule M-2 line 3 or Schedule M-1 so both match.",
    )]


def tie_k1_capital_to_m2(line9: Decimal, total_k1_ending_capital) -> list:
    """Schedule M-2 line 9 must equal the sum of partners' ending capital in K-1 item L."""
    total = _req("sum of K-1 item L ending capital", total_k1_ending_capital)
    if line9 == total:
        return []
    return [make(
        "blocker", SCHEDULE_M2, "9 / K-1 item L",
        f"Schedule M-2 line 9 {line9} does not equal the total of partners' ending capital "
        f"accounts on Schedules K-1 {total}.",
        "Correct the partners' capital accounts on the K-1s or the M-2 roll-forward so both match.",
    )]


# ---------- Schedule K-1 print model ----------

# Printed 2025 Schedule K-1 (Form 1065), Part III captions, in form order.
K1_BOX_CAPTIONS = {
    "1": "Ordinary business income (loss)",
    "2": "Net rental real estate income (loss)",
    "3": "Other net rental income (loss)",
    "4a": "Guaranteed payments for services",
    "4b": "Guaranteed payments for capital",
    "4c": "Total guaranteed payments",
    "5": "Interest income",
    "6a": "Ordinary dividends",
    "6b": "Qualified dividends",
    "6c": "Dividend equivalents",
    "7": "Royalties",
    "8": "Net short-term capital gain (loss)",
    "9a": "Net long-term capital gain (loss)",
    "9b": "Collectibles (28%) gain (loss)",
    "9c": "Unrecaptured section 1250 gain",
    "10": "Net section 1231 gain (loss)",
    "11": "Other income (loss)",
    "12": "Section 179 deduction",
    "13": "Other deductions",
    "14": "Self-employment earnings (loss)",
    "15": "Credits",
    "16": "Schedule K-3 is attached if checked",
    "17": "Alternative minimum tax (AMT) items",
    "18": "Tax-exempt income and nondeductible expenses",
    "19": "Distributions",
    "20": "Other information",
    "21": "Foreign taxes paid or accrued",
    "22": "More than one activity for at-risk purposes*",
    "23": "More than one activity for passive activity purposes*",
}

# Boxes built as plain amounts. All others are refused below.
K1_BUILT_BOXES = ("1", "2", "3", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8",
                  "9a", "9b", "9c", "10", "12")

_ORDER = list(K1_BOX_CAPTIONS)


@dataclass(frozen=True)
class K1Row:
    box: str
    caption: str
    amount: Decimal


@dataclass(frozen=True)
class K1Print:
    rows: list


def build_k1_print(amounts: dict) -> K1Print:
    """Build printable Part III rows. Refuses unknown boxes, boxes not built, and blanks."""
    if not isinstance(amounts, dict):
        _refused("K-1", "Schedule K-1 amounts must be a mapping.",
                 "Provide the reviewed K-1 amount mapping before printing.")
    for box in amounts:
        if box not in K1_BOX_CAPTIONS:
            _refused(f"K-1 box {box}", f"Schedule K-1 box {box} is not on the printed 2025 form.",
                     "Select a box present on the printed 2025 Schedule K-1.")
        if box not in K1_BUILT_BOXES:
            _refused(f"K-1 box {box}", f"Schedule K-1 box {box} is not built; refuse rather than print it.",
                     "Complete the coded or statement-dependent K-1 workpaper before printing this box.")
    normalized = dict(amounts)
    if "4a" in normalized or "4b" in normalized:
        services = _req("Schedule K-1 box 4a", normalized.get("4a", "0.00"))
        capital = _req("Schedule K-1 box 4b", normalized.get("4b", "0.00"))
        total = services + capital
        if "4c" in normalized and _req("Schedule K-1 box 4c", normalized["4c"]) != total:
            _refused("K-1 box 4c", "Schedule K-1 box 4c must equal boxes 4a and 4b.",
                     "Reconcile guaranteed payments for services and capital to box 4c.")
        normalized["4c"] = format(total, ".2f")
    rows = []
    for box in _ORDER:
        if box in normalized:
            amt = _req(f"Schedule K-1 box {box}", normalized[box])
            rows.append(K1Row(box, K1_BOX_CAPTIONS[box], amt))
    return K1Print(rows)


def aggregate_k1_amounts(partners: list[dict]) -> dict[str, Decimal]:
    """Aggregate supported plain-amount K-1 boxes for the partnership return.

    Coded, checkbox and statement-dependent boxes continue to be rejected by
    the same allow-list used by :func:`build_k1_print`.
    """
    if not isinstance(partners, list) or not partners:
        _refused("Schedule K-1", "At least one Schedule K-1 amount mapping is required.",
                 "Provide at least one partner's reviewed K-1 amount mapping.")
    totals: dict[str, Decimal] = {}
    for index, amounts in enumerate(partners, start=1):
        if not isinstance(amounts, dict):
            _refused(f"K-1 partner {index}", f"Schedule K-1 partner {index} must be a mapping.",
                     "Provide each partner's K-1 amounts as a field mapping.")
        normalized = dict(amounts)
        if "4a" in normalized or "4b" in normalized:
            services = _req(f"Schedule K-1 partner {index} box 4a", normalized.get("4a", "0.00"))
            capital = _req(f"Schedule K-1 partner {index} box 4b", normalized.get("4b", "0.00"))
            total = services + capital
            if "4c" in normalized and _req(f"Schedule K-1 partner {index} box 4c", normalized["4c"]) != total:
                _refused(f"K-1 partner {index} box 4c", "Schedule K-1 box 4c must equal boxes 4a and 4b.",
                         "Reconcile guaranteed payments for services and capital to box 4c.")
            normalized["4c"] = format(total, ".2f")
        for box in normalized:
            if box not in K1_BOX_CAPTIONS:
                _refused(f"K-1 box {box}", f"Schedule K-1 box {box} is not on the printed 2025 form.",
                         "Select a box present on the printed 2025 Schedule K-1.")
            if box not in K1_BUILT_BOXES:
                _refused(f"K-1 box {box}", f"Schedule K-1 box {box} is not built; refuse rather than aggregate it.",
                         "Complete the coded or statement-dependent K-1 workpaper before aggregating this box.")
            totals[box] = totals.get(box, Decimal("0.00")) + _req(
                f"Schedule K-1 partner {index} box {box}", normalized[box])
    return totals


K1_TO_SCHEDULE_K = {
    "1": "1", "2": "2", "3": "3c", "4a": "4a", "4b": "4b", "4c": "4c",
    "5": "5", "6a": "6a", "6b": "6b", "6c": "6c", "7": "7", "8": "8",
    "9a": "9a", "9b": "9b", "9c": "9c", "10": "10", "12": "12",
}


def schedule_k_from_k1(partners: list[dict]) -> dict[str, Decimal]:
    """Map the supported plain-amount K-1 aggregate to Schedule K lines."""
    totals = aggregate_k1_amounts(partners)
    return {K1_TO_SCHEDULE_K[box]: amount for box, amount in totals.items()
            if box in K1_TO_SCHEDULE_K}


def _json_lines(values):
    return {key: f"{value:.2f}" for key, value in values.items()}


def review_schedule_record(record: dict) -> dict:
    """Validate and calculate a JSON-safe reviewed Form 1065 schedule record.

    Each schedule is optional so a preparer can review them incrementally, but
    an empty record is refused. Existing schedule validators remain the source
    of truth for required fields, signs, and K-1 box support.
    """
    if not isinstance(record, dict) or not record:
        _refused("Schedules", "Form 1065 schedule review must be a non-empty mapping.",
                 "Provide at least one reviewed Schedule L, M-1, M-2, or K-1 section.")
    result = {}
    if "schedule_l" in record:
        value = record["schedule_l"]
        if not isinstance(value, dict):
            _refused("Schedule L", "Schedule L review must be a mapping.",
                     "Provide assets, liabilities, and capital mappings for Schedule L.")
        assets = value.get("assets")
        liabilities = value.get("liabilities")
        capital = value.get("capital")
        balanced, diagnostics = tie_schedule_l_1065(assets, liabilities, capital)
        if diagnostics:
            raise DiagnosticError(diagnostics[0])
        result["schedule_l"] = {"balanced": balanced}
    if "m1" in record:
        value = record["m1"]
        if not isinstance(value, dict):
            _refused("Schedule M-1", "Schedule M-1 review must be a mapping.",
                     "Provide the six reviewed Schedule M-1 inputs.")
        result["m1"] = _json_lines(m1_1065(
            value.get("net_income_per_books"), value.get("income_on_k_not_books"),
            value.get("guaranteed_payments"), value.get("expenses_on_books_not_on_k"),
            value.get("tax_exempt_interest"), value.get("deductions_on_k_not_books")))
    if "m2" in record:
        value = record["m2"]
        if not isinstance(value, dict):
            _refused("Schedule M-2", "Schedule M-2 review must be a mapping.",
                     "Provide the eight reviewed Schedule M-2 inputs.")
        result["m2"] = _json_lines(m2_1065(
            value.get("beginning"), value.get("contrib_cash"), value.get("contrib_property"),
            value.get("net_income"), value.get("other_increases"),
            value.get("distributions_cash"), value.get("distributions_property"),
            value.get("other_decreases")))
    if "k1_partners" in record:
        totals = aggregate_k1_amounts(record["k1_partners"])
        result["k1_totals"] = _json_lines(totals)
        result["schedule_k"] = _json_lines(schedule_k_from_k1(record["k1_partners"]))
    return result
