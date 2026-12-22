"""New York 2025 Form IT-203 (nonresident and part-year resident): lines 19-70.

Sources (pinned in data/ny-2025-sources-sha256.json): 2025 IT-203 (fill-in) and instructions IT-203-I.
  Federal column: 31 = 19 + additions (20-22) - subtractions (24-29); 32 = that amount; 33 = larger of itemized and
  standard; 36 = 34 less $1,000 per dependent; 38 = New York State tax on line 36 as if a full-year resident (same
  table, rate schedule and computation worksheets as IT-201, using line 32); 39 = household credit; 44 = base tax after
  lines 41 and 43; 45 = New York amount of line 31 / federal amount of line 31, four places (may exceed 1.0000);
  46 = 44 x 45. When either line 31 amount is zero or less, lines 32-44 are skipped and line 45 is 0. Whole dollars.
Refused: unreviewed input, unknown status, negative amounts, a claimed filer on a joint return, line 69 above line 67.
Entered, not computed: line 19 and the New York State amount column total (line 31), 41, 43 (see
state_ny_credits.it215_state), 47, 49, New York City, Yonkers and MCTMT lines 51-54, 56, 57, 60-65, 71, 72.
Not built: the column-by-column income allocation, IT-203-B, IT-360.1, IT-203-ATT, IT-196, IT-216.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES, _STANDARD, household_credit, state_tax

_P = "New York IT-203"


def compute_it203(*, filing_status, federal_agi, ny_source_amount, additions="0", subtractions="0", itemized="0",
                  claimed_dependent=False, dependents=0, care_credit="0", eitc="0", nonrefundable_credits="0",
                  other_taxes="0", nyc_resident_tax="0", nyc_care_credit="0", mctmt="0",
                  yonkers_nonresident_tax="0", yonkers_surcharge="0", use_tax="0", contributions="0",
                  payments_and_refundable_credits="0", apply_to_estimates="0", penalties="0", reviewed=False):
    require_state_package("NY")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    if claimed_dependent and filing_status in ("mfj", "widowed"):
        raise ValueError(f"{_P} a claimed filer on a joint return is not supported.")
    n = lambda label, v: nonneg(_P, "line " + label, v)
    deps = count(_P, "dependents", dependents)
    l = {"19": signed(federal_agi), "20-22": n("20-22", additions), "24-29": n("24-29", subtractions)}
    l["31"] = l["19"] + l["20-22"] - l["24-29"]
    l["31-NY"] = signed(ny_source_amount)
    l["41"], l["43"] = n("41", care_credit), n("43", eitc)
    for k in ("32", "33", "34", "35", "36", "38", "39", "40", "42", "44", "45", "46"):
        l[k] = ZERO
    if l["31"] > 0 and l["31-NY"] > 0:
        l["32"] = l["31"]
        standard = Decimal(3100 if claimed_dependent else _STANDARD[filing_status])
        l["33"] = max(n("33 itemized", itemized), standard)
        l["34"] = max(ZERO, l["32"] - l["33"])
        l["35"] = Decimal(1000 * deps)
        l["36"] = max(ZERO, l["34"] - l["35"])
        l["38"] = state_tax(filing_status=filing_status, ny_agi=str(l["32"]), taxable_income=str(l["36"]))
        if not claimed_dependent:
            l["39"] = household_credit(filing_status=filing_status, federal_agi=str(l["19"]), dependents=deps)
        l["40"] = max(ZERO, l["38"] - l["39"])
        l["42"] = max(ZERO, l["40"] - l["41"])
        l["44"] = max(ZERO, l["42"] - l["43"])
        l["45"] = (l["31-NY"] / l["31"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        l["46"] = whole(l["44"] * l["45"])
    l["47"] = n("47", nonrefundable_credits)
    l["48"] = max(ZERO, l["46"] - l["47"])
    l["49"] = n("49", other_taxes)
    l["50"] = l["48"] + l["49"]
    l["51"], l["52"] = n("51", nyc_resident_tax), n("52", nyc_care_credit)
    l["52a"] = max(ZERO, l["51"] - l["52"])
    l["52f"], l["53"], l["54"] = n("52f", mctmt), n("53", yonkers_nonresident_tax), n("54", yonkers_surcharge)
    l["55"] = l["52a"] + l["52f"] + l["53"] + l["54"]
    l["56"], l["57"] = n("56", use_tax), n("57", contributions)
    l["58"] = l["50"] + l["55"] + l["56"] + l["57"]
    l["59"] = l["58"]
    l["66"] = n("66", payments_and_refundable_credits)
    l["71-72"] = n("71-72", penalties)
    net = l["66"] - l["59"] - l["71-72"]
    l["67"], l["70"] = max(ZERO, net), max(ZERO, -net)
    l["69"] = n("69", apply_to_estimates)
    if l["69"] > l["67"]:
        raise ValueError(f"{_P} line 69 cannot exceed the line 67 overpayment.")
    l["68"] = l["67"] - l["69"]
    return l
