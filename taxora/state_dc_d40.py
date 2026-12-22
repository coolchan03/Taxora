"""District of Columbia 2025 Form D-40 (full-year resident).

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf, forms revised
11/2025). Whole dollars ("Round cents to the nearest dollar").
  7 = 4 + 5 + 6; 16 = 7 - 15; 19 = 16 - 18 (may be a loss).
  18 standard $15,000 (single, separate, dependent), $22,500 head of household, $30,000 joint or widow(er), plus $2,000
  (single, head of household, dependent) or $1,600 (others) per 65-or-older or blind box (Calculation G-1); itemized
  amounts are entered instead (state and local taxes excluded and the DC limitation applied by the preparer).
  20: under $100,000 the tax table ($50 rows at the midpoint; row 0-49 is zero), from $100,000 the rate schedule
  4/6/6.5/8.5/9.25/9.75/10.75%. The printed table rows above $60,000 equal $3,499 (not the schedule's $3,500) plus 8.5%
  of the midpoint excess; the table is followed (all 1,999 matched rows, checked 2026-12-22).
  21 = 32% of the federal child and dependent care credit; 23 = 21 + 22; 24 = 20 - 23 (not below zero);
  26 = 24 + 25; 27d earned income credit with a qualifying child = 100% of the federal credit; 30 = 27 + 28 + 29;
  36 = 30 + 31 + 32 + 33; 37 = 26 - 36; 38 = 36 - 26.
Refused: part-year and nonresident, filing separately on the same return (Calculation J), unreviewed input, unknown
status, box counts above the people entered.
Entered, not computed: DC Schedule I additions and subtractions, itemized deductions, Schedule U credits, HSR payment,
EITC without a qualifying child, property tax credit, interest and contributions.
Not built: Schedules S, I, U, H, HSR; amended-return lines 34-35.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("single", "mfj", "mfs", "widowed", "hoh", "dependent")
# (over, tax at the floor in the schedule, rate)
SCHEDULE = ((1000000, 91525, "0.1075"), (500000, 42775, "0.0975"), (250000, 19650, "0.0925"), (60000, 3500, "0.085"),
            (40000, 2200, "0.065"), (10000, 400, "0.06"), (0, 0, "0.04"))


def tax(taxable_income):
    """Line 20."""
    require_state_package("DC")
    t = max(ZERO, signed(taxable_income))
    table = t < 100000
    if table:
        if t < 50:
            return ZERO
        t = t // 50 * 50 + 25
    for over, base, rate in SCHEDULE:
        if t > over:
            if table and over == 60000:
                base = 3499
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


def compute_d40(*, filing_status, federal_agi, additions="0", subtractions="0", itemized_deductions=None,
                age_or_blind_boxes=0, federal_child_care_credit="0", other_nonrefundable="0", health_payment="0",
                federal_eic_with_child="0", eic_without_child="0", property_tax_credit="0", other_refundable="0",
                withholding="0", estimated_payments="0", extension_payment="0", part_year_or_nonresident=False,
                reviewed=False):
    require_state_package("DC")
    check_common("DC D-40", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    boxes = count("DC D-40", "65 or older or blind boxes", age_or_blind_boxes, 4 if filing_status == "mfj" else 2)
    a = lambda label, v: amount("DC D-40", label, v)
    l = {"4": signed(federal_agi), "6": a("lines 5-6", additions)}
    l["7"] = l["4"] + l["6"]
    l["15"] = a("line 15", subtractions)
    l["16"] = l["7"] - l["15"]
    if itemized_deductions is None:
        base = 30000 if filing_status in ("mfj", "widowed") else 22500 if filing_status == "hoh" else 15000
        step = 2000 if filing_status in ("single", "hoh", "dependent") else 1600
        l["18"] = Decimal(base + step * boxes)
    else:
        l["18"] = a("line 18", itemized_deductions)
    l["19"] = l["16"] - l["18"]
    l["20"] = tax(str(l["19"]))
    l["21"] = whole(a("federal child care credit", federal_child_care_credit) * Decimal("0.32"))
    l["22"] = a("line 22", other_nonrefundable)
    l["23"] = l["21"] + l["22"]
    l["24"] = max(ZERO, l["20"] - l["23"])
    l["25"] = a("line 25", health_payment)
    l["26"] = l["24"] + l["25"]
    l["27d"] = a("line 27d", federal_eic_with_child)
    l["27e"] = a("line 27e", eic_without_child)
    if l["27d"] and l["27e"]:
        raise ValueError("DC D-40 enter line 27d or line 27e, not both.")
    l["30"] = l["27d"] + l["27e"] + a("line 28", property_tax_credit) + a("line 29", other_refundable)
    l["31"], l["32"] = a("line 31", withholding), a("line 32", estimated_payments)
    l["33"] = a("line 33", extension_payment)
    l["36"] = l["30"] + l["31"] + l["32"] + l["33"]
    l["37"] = max(ZERO, l["26"] - l["36"])
    l["38"] = max(ZERO, l["36"] - l["26"])
    return l
