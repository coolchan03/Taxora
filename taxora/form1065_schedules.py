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
import re
from dataclasses import dataclass
from decimal import Decimal

from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import make, refuse
from taxora.money import money
from taxora.source_registry import require_verified

SCHEDULE_L = "Schedule L"
SCHEDULE_M1 = "Schedule M-1"
SCHEDULE_M2 = "Schedule M-2"
SCHEDULE_K1 = "Schedule K-1 (Form 1065)"
ZERO = Decimal("0.00")

L_TOTAL_ASSETS_LINE = "14"
L_TOTAL_LIAB_CAPITAL_LINE = "22"
M3_TOTAL_ASSETS_THRESHOLD_2025 = Decimal("10000000")
M3_ADJUSTED_ASSETS_THRESHOLD_2025 = Decimal("10000000")
M3_TOTAL_RECEIPTS_THRESHOLD_2025 = Decimal("35000000")
SMALL_PARTNERSHIP_RECEIPTS_LIMIT_2025 = Decimal("250000")
SMALL_PARTNERSHIP_ASSETS_LIMIT_2025 = Decimal("1000000")
TOTAL_RECEIPT_COMPONENTS_1065 = (
    "1a", "4", "5", "6", "7", "K.3a", "K.5", "K.6a", "K.7", "K.8",
    "K.9a", "K.10", "K.11", "8825.2", "8825.21", "8825.22a",
)
SCHEDULE_L_ASSET_LINES = ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b",
                          "8", "9a", "9b", "10a", "10b", "11", "12a", "12b", "13")
SCHEDULE_L_LIABILITY_LINES = ("15", "16", "17", "18", "19a", "19b", "20", "21")


def _loc(caption):
    """Return (form, line) read from an input caption for a refusal diagnostic."""
    text = str(caption)
    if "Schedule K-1" in text:
        form = SCHEDULE_K1
    elif "Schedule M-1" in text:
        form = SCHEDULE_M1
    elif "Schedule M-2" in text:
        form = SCHEDULE_M2
    elif "Schedule M-3" in text:
        form = "Schedule M-3 (Form 1065)"
    elif "Schedule L" in text:
        form = SCHEDULE_L
    elif "K-1" in text:
        form = SCHEDULE_K1
    elif "Schedule K" in text:
        form = "Schedule K"
    elif "Analysis of Net Income" in text:
        form = "Analysis of Net Income"
    else:
        form = "Form 1065"
    match = re.search(r"\b(?:line|box)\s+([0-9]+[A-Za-z]?(?:/[0-9A-Za-z]+)?)", text)
    if match:
        line = match.group(1)
    elif "item L" in text:
        line = "item L"
    elif "item K" in text:
        line = "item K"
    else:
        line = "n/a"
    return form, line


def _req(form_name, value) -> Decimal:
    if value is None:
        form, line = _loc(form_name)
        raise refuse(form, line, f"Missing {form_name} input.",
                     f"Enter {form_name} on the return; enter 0 if none.")
    return money(value)


def _non_negative(form_name, value) -> Decimal:
    amount = _req(form_name, value)
    if amount < 0:
        form, line = _loc(form_name)
        raise refuse(form, line, f"{form_name} cannot be negative; enter it as a positive amount.",
                     f"Enter {form_name} as zero or a positive amount.")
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


def schedule_l_1065(*, assets: dict, liabilities_capital: dict, tax_year: int = 2025) -> dict:
    """Compute printed 2024 or 2025 Schedule L lines 1-22 and return the balance tie.

    The printed Schedule L pages of f1065--2024.pdf and f1065--2025.pdf differ
    only in the tax year.
    """
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(SCHEDULE_L, "Year", "Form 1065 Schedule L supports tax years 2024 and 2025.",
                     "Use tax_year 2024 or 2025.")
    if tax_year == 2025:
        require_verified("f1065", 2025)
    else:
        from taxora.form1120_year_sources import business_source
        business_source("f1065", 2024)
    if type(assets) is not dict or set(assets) != set(SCHEDULE_L_ASSET_LINES):
        raise refuse(SCHEDULE_L, "1-13",
                     "Schedule L assets require every printed input line 1-13, including contra lines.",
                     "Give every printed Schedule L asset line 1-13, including contra lines, as strings.")
    if type(liabilities_capital) is not dict or set(liabilities_capital) != set(SCHEDULE_L_LIABILITY_LINES):
        raise refuse(SCHEDULE_L, "15-21",
                     "Schedule L liabilities and capital require every printed input line 15-21.",
                     "Give every printed Schedule L liability and capital line 15-21 as strings.")
    a = {line: _non_negative(f"Schedule L line {line}", assets[line])
         for line in SCHEDULE_L_ASSET_LINES}
    lc = {line: _non_negative(f"Schedule L line {line}", liabilities_capital[line])
          for line in SCHEDULE_L_LIABILITY_LINES}
    for gross, contra in (("2a", "2b"), ("9a", "9b"), ("10a", "10b"), ("12a", "12b")):
        if a[contra] > a[gross]:
            raise refuse(SCHEDULE_L, contra,
                         f"Schedule L contra-asset line {contra} cannot exceed line {gross}.",
                         f"Reduce line {contra} to line {gross} or less.")
    lines = dict(a)
    lines["2"] = a["2a"] - a["2b"]
    lines["9"] = a["9a"] - a["9b"]
    lines["10"] = a["10a"] - a["10b"]
    lines["12"] = a["12a"] - a["12b"]
    lines["14"] = sum((lines[k] for k in ("1", "2", "3", "4", "5", "6", "7a", "7b", "8", "9", "10", "11", "12", "13")), ZERO)
    lines.update(lc)
    lines["22"] = sum((lc[k] for k in SCHEDULE_L_LIABILITY_LINES), ZERO)
    balanced, diagnostics = tie_schedule_l_1065(
        {"total_assets": str(lines["14"])},
        {"liabilities": str(sum((lc[k] for k in SCHEDULE_L_LIABILITY_LINES[:-1]), ZERO))},
        {"capital": str(lines["21"])},
    )
    return {"lines": lines, "balanced": balanced, "diagnostics": diagnostics}


def total_receipts_1065(components: dict) -> Decimal:
    """Compute Form 1065 Schedule B question 4 total receipts from its 2025 line list."""
    require_verified("f1065", 2025)
    require_verified("i1065", 2025)
    if type(components) is not dict or set(components) != set(TOTAL_RECEIPT_COMPONENTS_1065):
        raise refuse("Form 1065", "total receipts",
                     "Form 1065 total receipts require every listed line component.",
                     "Give every printed total receipts component (question 4 line list).")
    return sum((_req(f"Form 1065 total receipts line {line}", components[line])
                for line in TOTAL_RECEIPT_COMPONENTS_1065), ZERO)


def m3_required_1065(*, schedule_l_end_assets, adjusted_total_assets,
                     total_receipts, reportable_entity_partner_50_percent) -> dict:
    """Apply the four 2025 Schedule M-3 filing tests; adjusted assets are a reviewed workpaper input."""
    require_verified("f1065sm3", 2025)
    require_verified("i1065sm3", 2025)
    assets = _non_negative("Schedule L line 14 ending total assets", str(schedule_l_end_assets))
    adjusted = _non_negative("Schedule M-3 adjusted total assets", str(adjusted_total_assets))
    receipts = _req("Form 1065 total receipts", str(total_receipts))
    if type(reportable_entity_partner_50_percent) is not bool:
        raise refuse("Schedule M-3 (Form 1065)", "Part I",
                     "Reportable-entity-partner 50% test must be explicitly true or false.",
                     "Pass true or false for the reportable entity partner 50% test.")
    tests = {
        "schedule_l_assets": assets >= M3_TOTAL_ASSETS_THRESHOLD_2025,
        "adjusted_total_assets": adjusted >= M3_ADJUSTED_ASSETS_THRESHOLD_2025,
        "total_receipts": receipts >= M3_TOTAL_RECEIPTS_THRESHOLD_2025,
        "reportable_entity_partner_50_percent": reportable_entity_partner_50_percent,
    }
    return {"required": any(tests.values()), "tests": tests,
            "report_year": 2025, "source_form": "Schedule M-3 (Form 1065)"}


def adjusted_total_assets_1065(*, schedule_l_end_assets, m2_distributions_cash,
                               m2_distributions_property, m2_net_income_loss,
                               m2_other_decreases, m2_other_increases,
                               total_k1_liabilities) -> dict:
    """Compute the eight-line adjusted-total-assets worksheet in the M-3 instructions."""
    require_verified("f1065sm3", 2025)
    require_verified("i1065sm3", 2025)
    line1 = _non_negative("Schedule L line 14 ending assets", schedule_l_end_assets)
    line2 = (_non_negative("Schedule M-2 line 6a", m2_distributions_cash)
             + _non_negative("Schedule M-2 line 6b", m2_distributions_property))
    net_income = _req("Schedule M-2 line 3", m2_net_income_loss)
    line3 = max(Decimal("0.00"), -net_income)
    line4 = _non_negative("Schedule M-2 line 7 other decreases", m2_other_decreases)
    other_increases = _req("Schedule M-2 line 4 other increases", m2_other_increases)
    line5 = max(Decimal("0.00"), -other_increases)
    line6 = line1 + line2 + line3 + line4 + line5
    line7 = _non_negative("Total liabilities on Schedule K-1 item K", total_k1_liabilities)
    line8 = max(line6, line7)
    return {"1": line1, "2": line2, "3": line3, "4": line4,
            "5": line5, "6": line6, "7": line7, "8": line8}


def small_partnership_exception_1065(*, total_assets_end, total_receipt_components,
                                    schedules_k1_timely, m2_distributions_cash,
                                    m2_distributions_property, m2_net_income_loss,
                                    m2_other_decreases, m2_other_increases,
                                    total_k1_liabilities,
                                    reportable_entity_partner_50_percent) -> dict:
    """Determine Schedule B question 4 eligibility; does not waive timely K-1 filing."""
    if type(schedules_k1_timely) is not bool:
        raise refuse("Form 1065", "Schedule B",
                     "Schedule K-1 timely-filing condition must be explicitly true or false.",
                     "Pass true or false for schedules_k1_timely.")
    assets = _non_negative("Form 1065 total assets", total_assets_end)
    receipts = total_receipts_1065(total_receipt_components)
    adjusted = adjusted_total_assets_1065(
        schedule_l_end_assets=str(assets),
        m2_distributions_cash=m2_distributions_cash,
        m2_distributions_property=m2_distributions_property,
        m2_net_income_loss=m2_net_income_loss,
        m2_other_decreases=m2_other_decreases,
        m2_other_increases=m2_other_increases,
        total_k1_liabilities=total_k1_liabilities,
    )
    m3 = m3_required_1065(
        schedule_l_end_assets=str(assets),
        adjusted_total_assets=str(adjusted["8"]),
        total_receipts=str(receipts),
        reportable_entity_partner_50_percent=reportable_entity_partner_50_percent,
    )
    tests = {
        "total_receipts_below_250000": receipts < SMALL_PARTNERSHIP_RECEIPTS_LIMIT_2025,
        "total_assets_below_1000000": assets < SMALL_PARTNERSHIP_ASSETS_LIMIT_2025,
        "schedules_k1_timely": schedules_k1_timely,
        "schedule_m3_not_required": not m3["required"],
    }
    return {"schedule_b_question4_yes": all(tests.values()), "tests": tests,
            "total_receipts": receipts, "schedule_m3_requirement": m3}


# ---------- Schedule M-1 ----------

def m1_1065(net_income_per_books, income_on_k_not_books, guaranteed_payments,
            expenses_on_books_not_on_k=None, tax_exempt_interest=None,
            deductions_on_k_not_books=None, *, depreciation_book_not_k=None,
            travel_entertainment_book_not_k=None,
            depreciation_k_not_book=None) -> dict:
    """Lines 1-9 of Schedule M-1 (1065). Line 2 is income on Schedule K not on books;
    line 3 guaranteed payments; line 4 expenses on books not on Schedule K; line 6a tax-exempt
    interest (income on books not on K); line 7a deductions on K not charged to books.
    Every printed input is required; blank is refused, never zeroed."""
    l1 = _req("Schedule M-1 line 1", net_income_per_books)
    l2 = _req("Schedule M-1 line 2", income_on_k_not_books)
    l3 = _req("Schedule M-1 line 3", guaranteed_payments)
    if expenses_on_books_not_on_k is not None:
        if depreciation_book_not_k is not None or travel_entertainment_book_not_k is not None:
            raise refuse(SCHEDULE_M1, "4",
                         "Provide Schedule M-1 line 4 as either the aggregate or printed detail, not both.",
                         "Give either expenses_on_books_not_on_k or the line 4a/4b detail.")
        l4a = _req("Schedule M-1 line 4a", expenses_on_books_not_on_k)
        l4b = ZERO
    else:
        if depreciation_book_not_k is None or travel_entertainment_book_not_k is None:
            raise refuse(SCHEDULE_M1, "4a/4b",
                         "Schedule M-1 lines 4a and 4b are both required when using printed detail.",
                         "Give both depreciation_book_not_k (4a) and travel_entertainment_book_not_k (4b).")
        l4a = _req("Schedule M-1 line 4a depreciation", depreciation_book_not_k)
        l4b = _req("Schedule M-1 line 4b travel and entertainment", travel_entertainment_book_not_k)
    l4 = l4a + l4b
    l6 = _non_negative("Schedule M-1 line 6a", tax_exempt_interest)
    if deductions_on_k_not_books is not None:
        if depreciation_k_not_book is not None:
            raise refuse(SCHEDULE_M1, "7",
                         "Provide Schedule M-1 line 7 as either the aggregate or printed detail, not both.",
                         "Give either deductions_on_k_not_books or depreciation_k_not_book.")
        l7a = _non_negative("Schedule M-1 line 7a", deductions_on_k_not_books)
    else:
        if depreciation_k_not_book is None:
            raise refuse(SCHEDULE_M1, "7a",
                         "Schedule M-1 line 7a depreciation is required when using printed detail.",
                         "Give depreciation_k_not_book for line 7a.")
        l7a = _non_negative("Schedule M-1 line 7a depreciation", depreciation_k_not_book)
    l7 = l7a
    l5 = l1 + l2 + l3 + l4
    l8 = l6 + l7
    return {"1": l1, "2": l2, "3": l3, "4a": l4a, "4b": l4b, "4": l4, "5": l5,
            "6a": l6, "6": l6, "7a": l7a, "7": l7, "8": l8, "9": l5 - l8}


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
    l4 = _req("Schedule M-2 line 4", other_increases)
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


# ---------- Schedule K-1 to page 1 ties ----------

def k1_total_guaranteed_payments(box_4a, box_4b) -> Decimal:
    """Schedule K-1 box 4c = box 4a + box 4b (printed caption: Total guaranteed payments)."""
    return _non_negative("Schedule K-1 box 4a", box_4a) + _non_negative("Schedule K-1 box 4b", box_4b)


def tie_k1_guaranteed_to_schedule_k(total_k1_4a, total_k1_4b,
                                    schedule_k_4a, schedule_k_4b) -> list:
    """Tie partner K-1 boxes 4a/4b to Schedule K 4a/4b, not page 1 line 10."""
    k1_4a = _non_negative("sum of Schedule K-1 box 4a", total_k1_4a)
    k1_4b = _non_negative("sum of Schedule K-1 box 4b", total_k1_4b)
    k_4a = _non_negative("Schedule K line 4a", schedule_k_4a)
    k_4b = _non_negative("Schedule K line 4b", schedule_k_4b)
    if k1_4a == k_4a and k1_4b == k_4b:
        return []
    return [make(
        "blocker", "Schedule K", "4a/4b / K-1 boxes 4a/4b",
        f"Schedule K guaranteed payment totals 4a/4b ({k_4a}/{k_4b}) do not equal partner K-1 "
        f"totals 4a/4b ({k1_4a}/{k1_4b}).",
        "Correct the Schedule K totals or the partner K-1 amounts so the two totals match by payment type.",
    )]


def schedule_k_1065(*, line23, box1_total, line10, not_line10_guaranteed_payments,
                    guaranteed_services, guaranteed_capital,
                    partner_k1_guaranteed_payments, supported_items):
    """Build the supported 2025 Schedule K total-amount workpaper and enforce page 1 ties.

    This deliberately accepts only the simple amount lines that map to supported K-1
    boxes; coded/statement lines remain refused and are not interpreted here. Guaranteed
    payments on Schedule K/K-1 may exceed Form 1065 line 10 when amounts are capitalized
    or reported elsewhere; the reviewed non-line-10 total reconciles that difference.
    """
    line23_amount = _req("Form 1065 page 1 line 23", line23)
    box1 = _req("Schedule K line 1 total", box1_total)
    if box1 != line23_amount:
        raise refuse("Schedule K", "1",
                     f"Schedule K line 1 {box1} does not match Form 1065 line 23 {line23_amount}.",
                     "Make Schedule K line 1 equal Form 1065 line 23 ordinary business income.")
    line10_amount = _non_negative("Form 1065 page 1 line 10", line10)
    not_line10 = _non_negative("guaranteed payments reported outside Form 1065 page 1 line 10",
                               not_line10_guaranteed_payments)
    services = _non_negative("Schedule K line 4a", guaranteed_services)
    capital = _non_negative("Schedule K line 4b", guaranteed_capital)
    total_gp = services + capital
    if total_gp != line10_amount + not_line10:
        raise refuse("Schedule K", "4c",
                     "Schedule K line 4c does not match Form 1065 line 10 plus guaranteed payments reported elsewhere.",
                     "Make Schedule K lines 4a plus 4b equal Form 1065 line 10 plus the other guaranteed payments.")
    if type(partner_k1_guaranteed_payments) is not list:
        raise refuse("Schedule K", "4a/4b",
                     "Schedule K guaranteed payments require a list of partner K-1 boxes 4a and 4b.",
                     "Give partner_k1_guaranteed_payments as a list of partner_id, box4a and box4b rows.")
    partner_ids = set()
    k1_4a_total = ZERO
    k1_4b_total = ZERO
    for index, partner in enumerate(partner_k1_guaranteed_payments):
        if type(partner) is not dict or set(partner) != {"partner_id", "box4a", "box4b"}:
            raise refuse(SCHEDULE_K1, "4a/4b",
                         f"Partner K-1 guaranteed payment row {index + 1} requires partner_id, box4a and box4b.",
                         "Give each row exactly partner_id, box4a and box4b.")
        partner_id = partner["partner_id"]
        if type(partner_id) is not str or not partner_id.strip() or partner_id in partner_ids:
            raise refuse(SCHEDULE_K1, "4a/4b",
                         "Partner K-1 guaranteed payment IDs must be nonblank and unique.",
                         "Give each partner a unique nonblank partner_id.")
        partner_ids.add(partner_id)
        k1_4a_total += _non_negative(f"Partner {partner_id} Schedule K-1 box 4a", partner["box4a"])
        k1_4b_total += _non_negative(f"Partner {partner_id} Schedule K-1 box 4b", partner["box4b"])
    if tie_k1_guaranteed_to_schedule_k(str(k1_4a_total), str(k1_4b_total), str(services), str(capital)):
        raise refuse("Schedule K", "4a/4b",
                     "Schedule K line 4a/4b totals do not tie to partner Schedule K-1 boxes 4a/4b.",
                     "Make Schedule K lines 4a and 4b equal the partner K-1 box 4a/4b totals.")
    if type(supported_items) is not dict:
        raise refuse("Schedule K", "n/a",
                     "Schedule K supported items must be an object keyed by printed line.",
                     "Pass supported_items as an object keyed by printed Schedule K line.")
    allowed = {"2", "3c", "5", "6a", "6b", "6c", "7", "8", "9a", "9b", "9c", "10", "12"}
    unknown = set(supported_items) - allowed
    if unknown:
        bad = str(sorted(unknown)[0]).strip() or "n/a"
        raise refuse("Schedule K", bad,
                     f"Schedule K line {sorted(unknown)[0]} is not supported by the plain-amount workpaper.",
                     "Enter the amount on a supported plain-amount Schedule K line, or leave coded lines to the coded workpaper.")
    result = {"1": line23_amount, "4a": services, "4b": capital, "4c": total_gp,
              "line10_guaranteed_payments": line10_amount,
              "not_line10_guaranteed_payments": not_line10}
    for line, raw in supported_items.items():
        result[line] = _req(f"Schedule K line {line}", raw)
    return result


def tie_k1_ordinary_to_line23(total_k1_box1, line23) -> list:
    """Sum of partners' K-1 box 1 ordinary business income must equal Form 1065 line 23."""
    total = _req("sum of Schedule K-1 box 1", total_k1_box1)
    line = _req("Form 1065 line 23", line23)
    if total == line:
        return []
    return [make(
        "blocker", "Form 1065", "23 / K-1 box 1",
        f"Form 1065 line 23 ordinary business income {line} does not equal the total of partners' "
        f"K-1 box 1 amounts {total}.",
        "Correct the box 1 allocations on the K-1s or the page 1 computation so both match.",
    )]


def k1_item_l_capital(*, beginning, contributions, current_year_income_loss,
                      other_increase_decrease, withdrawals_distributions,
                      ending=None) -> dict:
    """Compute the 2025 Schedule K-1 Item L capital account analysis.

    Increases and decreases are entered as positive amounts in the printed aggregate
    boxes; the other-increase/decrease line is signed because the form prints it in
    parentheses. Withdrawals and distributions are a positive deduction from capital.
    """
    start = _req("Schedule K-1 item L beginning capital", beginning)
    contributions_amount = _non_negative("Schedule K-1 item L contributions", contributions)
    income = _req("Schedule K-1 item L current year net income (loss)", current_year_income_loss)
    other = _req("Schedule K-1 item L other increase (decrease)", other_increase_decrease)
    distributions = _non_negative("Schedule K-1 item L withdrawals and distributions", withdrawals_distributions)
    calculated = start + contributions_amount + income + other - distributions
    result = {
        "beginning": start,
        "contributions": contributions_amount,
        "current_year_income_loss": income,
        "other_increase_decrease": other,
        "withdrawals_distributions": distributions,
        "ending": calculated,
    }
    if ending is not None:
        reported = _req("Schedule K-1 item L ending capital", ending)
        result["reported_ending"] = reported
        result["ending_difference"] = reported - calculated
        if reported != calculated:
            result["balanced"] = False
            return result
    result["balanced"] = True
    return result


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

K1_ITEM_L_CAPTIONS = {
    "beginning": "Beginning capital account",
    "contributions": "Capital contributed during the year",
    "current_year_income_loss": "Current year net income (loss)",
    "other_increase_decrease": "Other increase (decrease) (attach explanation)",
    "withdrawals_distributions": "Withdrawals and distributions",
    "ending": "Ending capital account",
}

# Boxes built as plain amounts. All others are refused below.
K1_BUILT_BOXES = ("1", "2", "3", "4a", "4b", "4c", "5", "6a", "6b", "6c", "7", "8",
                  "9a", "9b", "9c", "10", "12", "21")

_ORDER = list(K1_BOX_CAPTIONS)


@dataclass(frozen=True)
class K1Row:
    box: str
    caption: str
    amount: Decimal


@dataclass(frozen=True)
class K1Print:
    rows: list


def build_k1_print(amounts: dict, *, item_l=None) -> K1Print:
    """Build printable Part III rows and optional fully reviewed Item L capital analysis.

    Refuses unknown/unbuilt boxes, blanks, and an Item L amount whose reported ending
    balance does not reconcile to the supplied capital activity.
    """
    if type(amounts) is not dict:
        raise refuse(SCHEDULE_K1, "Part III", "Schedule K-1 amounts must be an object.",
                     "Pass amounts as an object keyed by box.")
    from taxora import form1065_k1_codes as codes
    coded = {}
    for box in amounts:
        if codes.is_coded(box):
            codes.split_key(box)
            amt = _req(f"Schedule K-1 {codes.caption(box)}", amounts[box])
            if amt < 0 and codes.must_be_nonnegative(box):
                raise refuse(SCHEDULE_K1, str(box),
                             f"Schedule K-1 {codes.caption(box)} cannot be negative.",
                             "Enter zero or a positive amount for this coded box.")
            coded[box] = amt
            continue
        if box in ("11", "13", "14", "15", "17", "18", "19", "20"):
            raise refuse(SCHEDULE_K1, str(box),
                         f"Schedule K-1 box {box} is reported by code; enter it as, for example, '{box}A'.",
                         f"Enter box {box} with its code letter, for example '{box}A'.")
        coded_other = re.match(r"^(\d+)([A-Z]{1,2})$", box) if type(box) is str else None
        if coded_other and coded_other.group(1) in K1_BOX_CAPTIONS:
            raise refuse(SCHEDULE_K1, str(box),
                         f"Schedule K-1 box {coded_other.group(1)} code {coded_other.group(2)} is not built; refuse rather than print it.",
                         "Remove this coded box or leave it to its own workpaper.")
        if box not in K1_BOX_CAPTIONS:
            raise refuse(SCHEDULE_K1, str(box).strip() or "n/a",
                         f"Schedule K-1 box {box} is not on the printed 2025 form.",
                         "Use a box printed on the 2025 Schedule K-1.")
        if box not in K1_BUILT_BOXES:
            raise refuse(SCHEDULE_K1, str(box),
                         f"Schedule K-1 box {box} is not built; refuse rather than print it.",
                         "Enter this amount on the K-1 screen or leave it out; the box workpaper is not built.")
    supplied = {k: v for k, v in amounts.items() if k not in coded}
    if "4c" in supplied and ("4a" not in supplied or "4b" not in supplied):
        raise refuse(SCHEDULE_K1, "4c",
                     "Schedule K-1 box 4c requires boxes 4a and 4b to verify its total.",
                     "Give boxes 4a and 4b as well, or leave 4c out.")
    if "4a" in supplied and "4b" in supplied:
        derived = k1_total_guaranteed_payments(supplied["4a"], supplied["4b"])
        if "4c" in supplied and _req("Schedule K-1 box 4c", supplied["4c"]) != derived:
            raise refuse(SCHEDULE_K1, "4c", "Schedule K-1 box 4c must equal boxes 4a plus 4b.",
                         "Set box 4c to box 4a plus box 4b or remove it.")
        supplied["4c"] = str(derived)
    rows = []
    for box in _ORDER:
        if box in supplied:
            amt = _req(f"Schedule K-1 box {box}", supplied[box])
            rows.append(K1Row(box, K1_BOX_CAPTIONS[box], amt))
        for key in sorted((k for k in coded if codes.split_key(k)[0] == box), key=codes.order_key):
            rows.append(K1Row(key, codes.caption(key), coded[key]))
    if item_l is not None:
        if type(item_l) is not dict:
            raise refuse(SCHEDULE_K1, "item L", "Schedule K-1 Item L must be an object.",
                         "Pass item_l as an object of the six Item L amounts.")
        expected = {"beginning", "contributions", "current_year_income_loss",
                    "other_increase_decrease", "withdrawals_distributions", "ending"}
        if set(item_l) != expected:
            raise refuse(SCHEDULE_K1, "item L",
                         "Schedule K-1 Item L requires exactly the six printed capital analysis amounts.",
                         "Give beginning, contributions, current_year_income_loss, other_increase_decrease, "
                         "withdrawals_distributions and ending.")
        reported_ending = _req("Schedule K-1 item L ending capital", item_l["ending"])
        calculation = k1_item_l_capital(
            **{key: item_l[key] for key in expected if key != "ending"}
        )
        if reported_ending != calculation["ending"]:
            raise refuse(SCHEDULE_K1, "item L",
                         f"Schedule K-1 Item L reported ending capital {reported_ending} does not match "
                         f"the calculated amount {calculation['ending']}.",
                         "Correct the ending capital or the Item L activity so both match.")
        for key in ("beginning", "contributions", "current_year_income_loss",
                    "other_increase_decrease", "withdrawals_distributions"):
            rows.append(K1Row(f"L.{key}", K1_ITEM_L_CAPTIONS[key], calculation[key]))
        rows.append(K1Row("L.ending", K1_ITEM_L_CAPTIONS["ending"], calculation["ending"]))
    return K1Print(rows)
