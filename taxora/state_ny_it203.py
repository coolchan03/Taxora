"""New York 2025 Form IT-203 (nonresident and part-year resident): lines 19-70.

Sources (pinned in data/ny-2025-sources-sha256.json): 2025 IT-203 (fill-in) and instructions IT-203-I.
  Federal column: 31 = 19 + additions (20-22) - subtractions (24-29); 32 = that amount; 33 = larger of itemized and
  standard; 36 = 34 less $1,000 per dependent; 38 = New York State tax on line 36 as if a full-year resident (same
  table, rate schedule and computation worksheets as IT-201, using line 32); 39 = household credit; 44 = base tax after
  lines 41 and 43; 45 = New York amount of line 31 / federal amount of line 31, four places (may exceed 1.0000);
  46 = 44 x 45. When either line 31 amount is zero or less, lines 32-44 are skipped and line 45 is 0. Whole dollars.
Refused: unreviewed input, unknown status, negative amounts, a claimed filer on a joint return, line 69 above line 67.
  Columns: federal and new_york take {line: amount} for lines 1-11, 13-16, 18, 20-22 and 24-29; line 24 repeats line 4
  and line 26 repeats line 15. New York column results carry "-ny". Without them the two line 31 totals are typed.
  allocate_wages is IT-203-B Schedule A. compute_it203_att is IT-203-ATT (totals of the coded lines are typed; line 1 from Form IT-112-R when given
  as it112r, state_ny_it112r).
Entered, not computed: 33 itemized (state_ny_it196), 41 (state_ny_it216), 43 (state_ny_credits), 51-54
(state_ny_city_taxes), 56, 57, 60-65, 71, 72. Which income is New York source is the preparer's entry.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import form_lines, ZERO, count, detail, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_city_taxes import work_days
from taxora.state_ny_it201 import STATUSES, _STANDARD, household_credit, state_tax

_P = "New York IT-203"


_INCOME = [str(i) for i in range(1, 17) if i != 12]
_LINES = _INCOME + ["12", "18", "20", "21", "22"] + [str(i) for i in range(24, 30)]
NY_LINES = form_lines(
    "1 Wages; 2 Taxable interest; 3 Dividends; 4 State refunds; 5 Alimony received; 6 Business "
    "income (loss); 7 Capital gain (loss); 8 Other gains (losses); 9 Taxable IRA distributions; 10 "
    "Taxable pensions and annuities; 11 Rents, royalties, partnerships, S corporations; 12 Rental "
    "real estate included in line 11; 13 Farm income (loss); 14 Unemployment compensation; 15 "
    "Taxable social security; 16 Other income; 18 Federal adjustments; 20 Interest on other states' "
    "bonds; 21 Public employee 414(h) contributions; 22 Other additions (IT-225); 24 State refunds, "
    "if not line 4; 25 Government pensions; 26 Social security, if not line 15; 27 U.S. government "
    "bond interest; 28 Pension and annuity exclusion; 29 Other subtractions (IT-225)")
from taxora.state_ny_it112r import ENTRY_TABLE as _IT112R  # noqa: E402

ENTRY_TABLES = {
    "it112r": _IT112R,
    "federal": NY_LINES,
    "new_york": NY_LINES,
    "mctmt": form_lines(
        "52d Zone 1 tax; 52e Zone 2 tax"),
    "carryover_credits": form_lines(
        "4 Long-term care insurance credit; 5 Investment credit; 6 Solar energy equipment credit; 7 "
        "Other carryover credits"),
    "refundable": form_lines(
        "9 State child and dependent care credit; 9a City child and dependent care credit; 10 State "
        "earned income credit; 11 City earned income credit; 12 Other refundable credits"),
    "claim_of_right": form_lines(
        "14 State; 15 New York City; 16 Yonkers; 16a MCTMT"),
    "payments_and_refundable_credits": form_lines(
        "60 City school tax credit (fixed amount); 60a City school tax credit (rate reduction); 60b "
        "City income tax elimination credit; 61 Other refundable credits (IT-203-ATT); 62 State tax "
        "withheld; 63 City tax withheld; 64 Yonkers tax withheld; 65 Estimated payments and extension"),
    "penalties": form_lines(
        "71 Estimated tax penalty; 72 Other penalties and interest"),
}
ENTRY_CAPTIONS = {
    "federal": "Federal amount column, lines 1-29",
    "new_york": "New York State amount column, lines 1-29",
}


def _column(l, title, amounts, s):
    detail(_P, title, amounts, _LINES, l, s, negative=_INCOME + ["12"])
    g = lambda k: l.get(k + s, ZERO)
    for line, source in (("24", "4"), ("26", "15")):
        if line + s in l and l[line + s] != g(source):
            raise ValueError(f"{_P} {title}: line {line} must equal line {source}.")
        l[line + s] = g(source)
    l["17" + s] = sum((g(k) for k in _INCOME), ZERO)
    l["19" + s] = l["17" + s] - g("18")
    l["23" + s] = l["19" + s] + g("20") + g("21") + g("22")
    l["30" + s] = sum((g(str(k)) for k in range(24, 30)), ZERO)
    l["31" + s] = l["23" + s] - l["30" + s]


def allocate_wages(*, total_days, nonworking_days="0", days_worked_outside="0", days_at_home="0", wages):
    """IT-203-B Schedule A for one job; line p goes to IT-203 line 1, New York column."""
    require_state_package("NY")
    d = work_days("New York IT-203-B Schedule A", total_days=total_days, nonworking_days=nonworking_days,
                  days_worked_outside=days_worked_outside, days_at_home=days_at_home, wages=wages)
    return {"1a": Decimal(total_days), "1g": Decimal(nonworking_days), "1h": d["worked"],
            "1i": Decimal(days_worked_outside), "1j": Decimal(days_at_home), "1k": d["outside"], "1l": d["inside"],
            "1m": d["worked"], "1n": d["share"], "1o": d["wages"], "1p": d["allocated"]}


def compute_it203_att(*, it203_line_46, resident_credit="0", accumulation_credit="0", other_noncarryover="0",
                      carryover_credits="0", refundable="0", claim_of_right="0", capital_gain_lump_sum_tax="0",
                      other_taxes="0", lump_sum_tax="0", lump_sum_resident_credit="0", excess_care_credit="0",
                      excess_eitc="0", it203_line_40=None, it112r=None, reviewed=False):
    require_state_package("NY")
    p = "New York IT-203-ATT"
    gate_inputs(p, reviewed, False)
    l = {}
    n = lambda label, v: nonneg(p, "line " + label, v)
    l["1"], l["2"], l["3"] = n("1", resident_credit), n("2", accumulation_credit), n("3", other_noncarryover)
    if it112r is not None:
        # IT-112-R-I (2025): line 25 = IT-203 line 40 plus the IT-230 Worksheet C line 5 amount (it230_tax on
        # each form); line 31 = IT-203 line 46 plus IT-203-ATT line 20; line 34 goes to IT-203-ATT line 1. The
        # line 28 floor (tax with the other authority's income left out) is entered as tax_if_excluded.
        from taxora.state_ny_it112r import compute_forms
        if l["1"]:
            raise ValueError(f"{p} line 1 comes from Form IT-112-R; don't enter resident_credit too.")
        if it203_line_40 is None:
            raise ValueError(f"{p} Form IT-112-R needs IT-203 line 40 (it203_line_40) for its line 25.")
        line20 = n("18", capital_gain_lump_sum_tax) + n("19", other_taxes)
        l["it112r"] = compute_forms(it112r, line25=n("IT-203 line 40", it203_line_40),
                                    line31=n("22", it203_line_46) + line20, line32=ZERO, label=p)
        l["1"] = l["it112r"][0]["34"]
    carry = detail(p, "4-7", carryover_credits, ("4", "5", "6", "7"), l)
    l["8"] = l["1"] + l["2"] + l["3"] + carry
    l["13"] = detail(p, "9-12", refundable, ("9", "9a", "10", "11", "12"), l)
    l["17"] = l["13"] + detail(p, "14-16a", claim_of_right, ("14", "15", "16", "16a"), l)
    l["18"], l["19"] = n("18", capital_gain_lump_sum_tax), n("19", other_taxes)
    l["20"] = l["18"] + l["19"]
    l["21"], l["22"] = l["8"], n("22", it203_line_46)
    l["23"] = max(ZERO, l["21"] - l["22"])
    l["24"] = max(ZERO, l["20"] - l["23"])
    l["25"], l["26"] = n("25", lump_sum_tax), n("26", lump_sum_resident_credit)
    if l["26"] > l["25"]:
        raise ValueError(f"{p} line 26 cannot exceed line 25.")
    l["27"] = l["25"] - l["26"]
    l["29"] = l["24"] + l["27"]
    l["30"] = n("30", excess_care_credit)
    l["31"] = max(ZERO, l["29"] - l["30"])
    l["32"] = n("32", excess_eitc)
    l["33"] = max(ZERO, l["31"] - l["32"])
    return l


def compute_it203(*, filing_status, federal_agi=None, ny_source_amount=None, federal=None,
                  new_york=None, additions="0", subtractions="0", itemized="0",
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
    l = {}
    if federal is not None or new_york is not None:
        if federal is None or new_york is None or any(v is not None for v in (federal_agi, ny_source_amount)) or (
                signed(additions) or signed(subtractions)):
            raise ValueError(f"{_P} enter both income columns, or the typed totals, not a mix.")
        _column(l, "federal column", federal, "")
        _column(l, "New York column", new_york, "-ny")
    else:
        if federal_agi is None or ny_source_amount is None:
            raise ValueError(f"{_P} needs federal AGI and the New York State amount, or both income columns.")
        l.update({"19": signed(federal_agi), "20-22": n("20-22", additions), "24-29": n("24-29", subtractions)})
        l["23"], l["30"] = l["19"] + l["20-22"], l["24-29"]
        l["31"], l["31-ny"] = l["23"] - l["30"], signed(ny_source_amount)
    l["41"], l["43"] = n("41", care_credit), n("43", eitc)
    for k in ("32", "33", "34", "35", "36", "37", "38", "39", "40", "42", "44", "45", "46"):
        l[k] = ZERO
    if l["31"] > 0 and l["31-ny"] > 0:
        l["32"] = l["31"]
        standard = Decimal(3100 if claimed_dependent else _STANDARD[filing_status])
        l["33"] = max(n("33 itemized", itemized), standard)
        l["34"] = max(ZERO, l["32"] - l["33"])
        l["35"] = Decimal(1000 * deps)
        l["36"] = l["37"] = max(ZERO, l["34"] - l["35"])
        l["38"] = state_tax(filing_status=filing_status, ny_agi=str(l["32"]), taxable_income=str(l["36"]))
        if not claimed_dependent:
            l["39"] = household_credit(filing_status=filing_status, federal_agi=str(l["19"]), dependents=deps)
        l["40"] = max(ZERO, l["38"] - l["39"])
        l["42"] = max(ZERO, l["40"] - l["41"])
        l["44"] = max(ZERO, l["42"] - l["43"])
        l["45"] = (l["31-ny"] / l["31"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        l["46"] = whole(l["44"] * l["45"])
    l["47"] = n("47", nonrefundable_credits)
    l["48"] = max(ZERO, l["46"] - l["47"])
    l["49"] = n("49", other_taxes)
    l["50"] = l["48"] + l["49"]
    l["51"], l["52"] = n("51", nyc_resident_tax), n("52", nyc_care_credit)
    l["52a"] = max(ZERO, l["51"] - l["52"])
    l["52f"] = detail(_P, "52f", mctmt, ("52d", "52e"), l)
    l["53"], l["54"] = n("53", yonkers_nonresident_tax), n("54", yonkers_surcharge)
    l["55"] = l["52a"] + l["52f"] + l["53"] + l["54"]
    l["56"], l["57"] = n("56", use_tax), n("57", contributions)
    l["58"] = l["50"] + l["55"] + l["56"] + l["57"]
    l["59"] = l["58"]
    l["66"] = detail(_P, "60-65", payments_and_refundable_credits,
                     ("60", "60a", "60b", "61", "62", "63", "64", "65"), l)
    l["71-72"] = detail(_P, "71-72", penalties, ("71", "72"), l)
    net = l["66"] - l["59"] - l["71-72"]
    l["67"], l["70"] = max(ZERO, net), max(ZERO, -net)
    l["69"] = n("69", apply_to_estimates)
    if l["69"] > l["67"]:
        raise ValueError(f"{_P} line 69 cannot exceed the line 67 overpayment.")
    l["68"] = l["67"] - l["69"]
    return l
