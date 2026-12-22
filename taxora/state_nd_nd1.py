"""North Dakota 2025 Form ND-1 (full-year resident): lines 1-36.

Sources (pinned in data/nd-2025-sources-sha256.json): 28702-form-nd-1-2025.pdf (SFN 28702, 12-2025) and
2025-individual-income-tax-booklet.pdf.
  4a = 2 + 3; 4b = 1b + 4a; 6 = 40% of (smaller of Schedule D lines 15 and 16, less the part already on line 7
  or 16); 12 = College SAVE contributions up to $5,000 ($10,000 joint); 13 = 40% of qualified dividends;
  18 = 4b - (5..16), not below zero; 20 = tax table below $100,000 ($50 rows, rate schedule at the middle of the
  row), rate schedules (page 28: 0%, 1.95%, 2.50%) at $100,000 and over; 22 = marriage penalty worksheet
  (joint, line 18 above $81,036, lower qualified income above $47,550, maximum $312); 25 = 20 - 24, not below
  zero; 29/33 = difference of 28 and 25, zero when less than $5; 36 = 33 + 34 + 35 + 37. Whole dollars.
Refused: unreviewed input, part-year/nonresident (Schedule ND-1NR), unknown filing status, negative amounts other
than line 1b, line 30 plus 31 above line 29, line 37 with an overpayment.
Entered, not computed: lines 2, 3, 5, 7-11, 14-16, 21, 23, 26, 27, 34, 35, 37, each spouse's qualified income for
line 22 (booklet "What's included in qualified income"). Not built: Schedules ND-1SA, ND-1CR, ND-1TC, ND-1FA
(farm averaging), ND-1UT.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "North Dakota Form ND-1"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_BRACKETS = {"single": (48475, 244825), "mfj": (80975, 298075), "mfs": (40475, 149025), "hoh": (64950, 271450)}
_BRACKETS["widowed"] = _BRACKETS["mfj"]
_BASE_TOP = {"single": "3828.83", "mfj": "4233.45", "mfs": "2116.73", "hoh": "4026.75", "widowed": "4233.45"}


def rate_schedule_tax(*, filing_status, taxable_income):
    require_state_package("ND")
    status(_P, filing_status, STATUSES)
    t = Decimal(str(nonneg(_P, "taxable income", taxable_income)))
    low, high = _BRACKETS[filing_status]
    if t <= low:
        return ZERO
    if t <= high:
        return whole((t - low) * Decimal("0.0195"))
    return whole(Decimal(_BASE_TOP[filing_status]) + (t - high) * Decimal("0.025"))


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("ND")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 19", taxable_income)
    if t >= 100000:
        return rate_schedule_tax(filing_status=filing_status, taxable_income=str(t))
    low = _BRACKETS[filing_status][0]
    middle = Decimal(int(t) // 50 * 50 + 25)
    return whole(max(ZERO, middle - low) * Decimal("0.0195"))


def marriage_penalty_credit(*, taxable_income, qualified_income, spouse_qualified_income):
    require_state_package("ND")
    t = nonneg(_P, "line 18", taxable_income)
    lower = min(nonneg(_P, "qualified income", qualified_income),
                nonneg(_P, "spouse qualified income", spouse_qualified_income))
    if t <= 81036 or lower <= 47550:
        return ZERO
    part = max(ZERO, lower - 15750)
    split = rate_schedule_tax(filing_status="single", taxable_income=str(part)) \
        + rate_schedule_tax(filing_status="single", taxable_income=str(max(ZERO, t - part)))
    joint = rate_schedule_tax(filing_status="mfj", taxable_income=str(t))
    return min(Decimal(312), max(ZERO, joint - split))


def compute_nd1(*, filing_status, federal_agi, federal_taxable_income, planned_gift_addition="0",
                other_additions="0", us_interest="0", schedule_d_line15="0", schedule_d_line16="0",
                gain_already_excluded="0", native_american_income="0", railroad_benefits="0",
                peace_officer_benefit="0", military_pay="0", college_save="0", qualified_dividends="0",
                military_retirement="0", social_security="0", other_subtractions="0", other_state_credit="0",
                qualified_income="0", spouse_qualified_income="0", other_credits="0", withholding="0",
                estimated_payments="0", apply_to_estimates="0", refund_contributions="0", penalty_interest="0",
                due_contributions="0", estimate_interest="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("ND")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1a": signed(federal_agi), "1b": signed(federal_taxable_income)}
    l["2"], l["3"] = n("2", planned_gift_addition), n("3", other_additions)
    l["4a"] = l["2"] + l["3"]
    l["4b"] = l["1b"] + l["4a"]
    gain = min(signed(schedule_d_line15), signed(schedule_d_line16))
    l["5"] = n("5", us_interest)
    l["6"] = whole(max(ZERO, gain - n("6", gain_already_excluded)) * Decimal("0.4"))
    for line, value in (("7", native_american_income), ("8", railroad_benefits), ("9", peace_officer_benefit),
                        ("11", military_pay), ("14", military_retirement), ("15", social_security),
                        ("16", other_subtractions)):
        l[line] = n(line, value)
    l["10"] = ZERO
    l["12"] = min(n("12", college_save), Decimal(10000 if filing_status == "mfj" else 5000))
    l["13"] = whole(n("13", qualified_dividends) * Decimal("0.4"))
    l["17"] = sum((l[str(i)] for i in range(5, 17)), ZERO)
    l["18"] = max(ZERO, l["4b"] - l["17"])
    l["19"] = l["18"]
    l["20"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["19"]))
    l["21"] = n("21", other_state_credit)
    l["22"] = ZERO
    if filing_status == "mfj":
        l["22"] = marriage_penalty_credit(taxable_income=str(l["18"]), qualified_income=qualified_income,
                                          spouse_qualified_income=spouse_qualified_income)
    l["23"] = n("23", other_credits)
    l["24"] = l["21"] + l["22"] + l["23"]
    l["25"] = max(ZERO, l["20"] - l["24"])
    l["26"], l["27"] = n("26", withholding), n("27", estimated_payments)
    l["28"] = l["26"] + l["27"]
    over, due = l["28"] - l["25"], l["25"] - l["28"]
    l["29"] = over if over >= 5 else ZERO
    l["30"], l["31"] = n("30", apply_to_estimates), n("31", refund_contributions)
    if l["30"] + l["31"] > l["29"]:
        raise ValueError(f"{_P} lines 30 and 31 cannot exceed the line 29 overpayment.")
    refund = l["29"] - l["30"] - l["31"]
    l["32"] = refund if refund >= 5 else ZERO
    l["33"] = due if due >= 5 else ZERO
    l["34"], l["35"], l["37"] = n("34", penalty_interest), n("35", due_contributions), n("37", estimate_interest)
    extra = l["34"] + l["35"] + l["37"]
    if l["29"] and extra:
        raise ValueError(f"{_P} lines 34, 35 and 37 with an overpayment are not supported.")
    l["36"] = l["33"] + extra
    return l
