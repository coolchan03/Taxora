"""Montana 2025 Form 2 (full-year resident): lines 1-26 and the page 2 tax worksheet.

Sources (pinned in data/mt-2025-sources-sha256.json): 2025 Form 2 (2025v3, 12/2025) and the 2025 Form 2 instructions.
  2 = Form 1040 lines 12e + 13b; 3 = 1 - 2, not below zero; 6 = $5,660 per taxpayer 65 or older; 7 = 3 + 4 - 5 - 6,
  not below zero. Worksheet: 5 = $21,100 (single, MFS), $42,200 (joint, surviving spouse), $31,700 (HOH); net
  long-term gain up to 5 less ordinary income taxed 3%, the rest 4.1%; ordinary income at 4.7% up to the same
  amount, above it 5.9% less $253 / $506 / $380 (instructions page 12). 10 = 8 - 9, not below zero; 15 = 10% of
  federal EIC; 21 = 11 through 18, less 19 and 20; 22/23 = difference; 26 = 23 - 24 - 25.
  Rounding: the form prints whole dollars only and the instructions state no rule; 50 cents and over rounds up.
Refused: unreviewed input, part-year, mixed residency, nonresident and reciprocity returns (Schedule II), unknown
filing status, negative amounts, lines 24 plus 25 above line 23.
Entered, not computed: lines 4 and 5 (Schedule I, including the state income tax addback), 9, the net long-term
gain, 11a-14, 16-20. Not built: Schedules I-IV and 2EC.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Montana Form 2"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_TABLE = {"single": (21100, 253), "mfs": (21100, 253), "mfj": (42200, 506), "widowed": (42200, 506),
          "hoh": (31700, 380)}


def ordinary_tax(*, filing_status, ordinary_income):
    require_state_package("MT")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "ordinary income", ordinary_income)
    limit, less = _TABLE[filing_status]
    if t < limit:
        return whole(t * Decimal("0.047"))
    return whole(t * Decimal("0.059") - less)


def tax_worksheet(*, filing_status, taxable_income, net_long_term_gain="0"):
    require_state_package("MT")
    status(_P, filing_status, STATUSES)
    w = {"1": nonneg(_P, "line 7", taxable_income), "2": nonneg(_P, "net long-term gain", net_long_term_gain)}
    w["3"] = min(w["1"], w["2"])
    w["4"] = w["1"] - w["3"]
    w["5"] = Decimal(_TABLE[filing_status][0])
    w["6"] = max(ZERO, w["5"] - w["4"])
    w["7"] = min(w["3"], w["6"])
    w["8"] = whole(w["7"] * Decimal("0.03"))
    w["9"] = max(ZERO, w["3"] - w["6"])
    w["10"] = whole(w["9"] * Decimal("0.041"))
    w["11"] = w["8"] + w["10"]
    w["12"] = ordinary_tax(filing_status=filing_status, ordinary_income=str(w["4"]))
    w["13"] = w["11"] + w["12"]
    return w


def compute_mt2(*, filing_status, federal_agi, deductions_12e_13b, additions="0", subtractions="0",
                age_65_count=0, net_long_term_gain="0", nonrefundable_credits="0", w2_withholding="0",
                f1099_withholding="0", pte_credit="0", k1_withholding="0", loanout_withholding="0",
                estimated_payments="0", prior_overpayment="0", extension_payment="0", federal_eic="0",
                elderly_credit="0", refundable_credits="0", amended_paid="0", other_taxes="0",
                amended_refunded="0", apply_to_estimates="0", deposit_529="0", part_year_or_nonresident=False,
                reviewed=False):
    require_state_package("MT")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1": signed(federal_agi), "2": n("2", deductions_12e_13b)}
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["4"], l["5"] = n("4", additions), n("5", subtractions)
    l["6"] = Decimal(5660 * count(_P, "taxpayers 65 or older", age_65_count, 2 if filing_status == "mfj" else 1))
    l["7"] = max(ZERO, l["3"] + l["4"] - l["5"] - l["6"])
    l["8"] = tax_worksheet(filing_status=filing_status, taxable_income=str(l["7"]),
                           net_long_term_gain=net_long_term_gain)["13"]
    l["9"] = n("9", nonrefundable_credits)
    l["10"] = max(ZERO, l["8"] - l["9"])
    for line, value in (("11a", w2_withholding), ("11b", f1099_withholding), ("11c", pte_credit),
                        ("11d", k1_withholding), ("11e", loanout_withholding), ("12", estimated_payments),
                        ("13", prior_overpayment), ("14", extension_payment), ("16", elderly_credit),
                        ("17", refundable_credits), ("18", amended_paid), ("19", other_taxes),
                        ("20", amended_refunded)):
        l[line] = n(line, value)
    l["11"] = l["11a"] + l["11b"] + l["11c"] + l["11d"] + l["11e"]
    l["15"] = whole(n("15 federal EIC", federal_eic) * Decimal("0.10"))
    l["21"] = sum((l[str(i)] for i in range(11, 19)), ZERO) - l["19"] - l["20"]
    l["22"], l["23"] = max(ZERO, l["10"] - l["21"]), max(ZERO, l["21"] - l["10"])
    l["24"], l["25"] = n("24", apply_to_estimates), n("25", deposit_529)
    if l["24"] + l["25"] > l["23"]:
        raise ValueError(f"{_P} lines 24 and 25 cannot exceed the line 23 overpayment.")
    l["26"] = l["23"] - l["24"] - l["25"]
    return l
