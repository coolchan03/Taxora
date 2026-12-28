"""New York 2025 Form IT-196 (itemized deductions) for Forms IT-201 (line 34) and IT-203 (line 33).

Sources (pinned in data/ny-2025-sources-sha256.json): IT-196 and IT-196-I (2025). Whole dollars, 50 cents up.
  4 = medical over 10% of federal AGI; 28 = job expenses over 2%; 40 = the pre-2018 federal limit (smaller of 80% of the
  limited deductions and 3% of AGI over $340,700 single, $408,850 joint, $374,800 HOH, $204,400 MFS); 41 = State and
  local income (or sales) tax and other subtractions, reduced by the same limit (Worksheets 1 and 2); 46 = New York AGI
  adjustment of 25% to 50% (Worksheets 3 and 4); 47 = over $1,000,000 of New York AGI, 50% of line 19 (25% over
  $10,000,000). College tuition: line 43 for IT-203 filers, line 48 for IT-201 filers.
Refused: unreviewed input, unknown status, negative amounts, a subtraction above the deductions it comes from.
Entered, not computed: casualty worksheet results (20, 30, 37), unreimbursed expense worksheet (21), addition
adjustments (44), tuition deduction (IT-272 or IT-203-B Schedule C).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import form_lines, ZERO, detail, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES
from .diagnostics import refuse

_P = "New York IT-196"
_LIMIT = {"single": 340700, "mfj": 408850, "widowed": 408850, "mfs": 204400, "hoh": 374800}
_START = {"single": 100000, "mfs": 100000, "hoh": 150000, "mfj": 200000, "widowed": 200000}


def _four(value):
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
ENTRY_TABLES = {
    "other_taxes_paid": form_lines(
        "6 Real estate taxes; 7 Personal property taxes; 8 Other taxes"),
    "interest": form_lines(
        "10 Mortgage interest on Form 1098; 11 Mortgage interest not on Form 1098; 12 Points not on "
        "Form 1098; 14 Investment interest"),
    "gifts": form_lines(
        "16 Cash or check; 17 Other than cash; 18 Carryover from the prior year"),
    "job_expenses": form_lines(
        "21 Unreimbursed employee expenses; 22 Job-related education; 23 Tax preparation fees; 24 "
        "Investment, safe deposit and other"),
    "other_deductions": form_lines(
        "29 Gambling losses; 30 Income-producing property casualty; 31 Federal estate tax on income "
        "in respect of a decedent; 32 Bond premium; 33 Contingent payment debt loss; 34 Repayment "
        "under a claim of right; 35 Unrecovered pension investment; 36 Impairment-related work "
        "expenses; 37 Qualified disaster loss; 38 Partnership itemized deductions"),
}
ENTRY_CAPTIONS = {
    "other_taxes_paid": "Lines 6-8: other taxes paid",
    "interest": "Lines 10-14: interest",
    "gifts": "Lines 16-18: gifts to charity",
    "job_expenses": "Lines 21-24: job expenses",
    "other_deductions": "Lines 29-38: other deductions",
}


def compute_it196(*, filing_status, federal_agi, ny_agi, medical="0", income_or_sales_tax="0", other_taxes_paid="0",
                  interest="0", gifts="0", qualified_gifts="0", casualty="0", job_expenses="0", other_deductions="0",
                  foreign_income_tax="0", subtractions_b_c_e="0", subtractions_d_e="0", long_term_care="0",
                  additions="0", tuition_deduction="0", nonresident_form=False, reviewed=False):
    require_state_package("NY")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {}
    d = lambda label, v, allowed: detail(_P, label, v, allowed.split(), l)
    agi, state_agi = signed(federal_agi), signed(ny_agi)
    l["1"], l["2"] = n("1", medical), agi
    l["3"] = whole(max(ZERO, agi) * Decimal("0.10"))
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["5"] = n("5", income_or_sales_tax)
    l["9"] = l["5"] + d("6-8", other_taxes_paid, "6 7 8")
    l["15"] = d("10-14", interest, "10 11 12 14")
    l["19"] = d("16-18", gifts, "16 17 18")
    l["16a"] = n("16a", qualified_gifts)
    if l["16a"] > l["19"]:
        raise refuse('State NY It196', '16a', f"{_P} line 16a cannot exceed the gifts to charity.", f"{_P} line 16a cannot exceed the gifts to charity.")
    l["20"] = n("20", casualty)
    l["25"] = d("21-24", job_expenses, "21 22 23 24")
    l["26"], l["27"] = agi, whole(max(ZERO, agi) * Decimal("0.02"))
    l["28"] = max(ZERO, l["25"] - l["27"])
    l["39"] = d("29-38", other_deductions, "29 30 31 32 33 34 35 36 37 38")
    total = sum((l[k] for k in ("4", "9", "15", "19", "20", "28", "39")), ZERO)
    protected = l["4"] + l.get("14", ZERO) + l["16a"] + l["20"] + sum((l.get(k, ZERO) for k in ("29", "30", "37")), ZERO)
    exposed = max(ZERO, total - protected)
    over = agi - _LIMIT[filing_status]
    cut = min(whole(exposed * Decimal("0.80")), whole(over * Decimal("0.03"))) if exposed and over > 0 else ZERO
    l["40"] = total - cut
    foreign = n("41 foreign income tax", foreign_income_tax)
    if foreign > l["9"] - l["5"]:
        raise refuse('State NY It196', '8', f"{_P} foreign income tax must be included in line 8.", f"{_P} foreign income tax must be included in line 8.")
    limited = l["5"] + foreign + n("41 items B, C, E", subtractions_b_c_e)
    if over > 0 and exposed:
        limited -= whole(limited * _four(cut / exposed))
    premiums = n("41 item F premiums", long_term_care)
    if premiums > l["1"]:
        raise refuse('State NY It196', '1', f"{_P} long-term care premiums must be included in line 1.", f"{_P} long-term care premiums must be included in line 1.")
    care = whole(l["4"] * _four(premiums / l["1"])) if premiums else ZERO
    l["41"] = limited + n("41 items D, E", subtractions_d_e) + care
    if l["41"] > l["40"]:
        raise refuse('State NY It196', '41', f"{_P} line 41 cannot exceed line 40.", f"{_P} line 41 cannot exceed line 40.")
    l["42"] = l["40"] - l["41"]
    tuition = n("tuition", tuition_deduction)
    l["43"], l["44"] = tuition if nonresident_form else ZERO, n("44", additions)
    l["45"] = l["42"] + l["43"] + l["44"]
    quarter = whole(l["45"] * Decimal("0.25"))
    l["46"] = ZERO
    if 100000 < state_agi <= 475000:
        part = min(max(ZERO, state_agi - _START[filing_status]), Decimal(50000))
        l["46"] = whole(quarter * _four(part / 50000))
    elif 475000 < state_agi <= 525000:
        l["46"] = quarter + whole(quarter * _four((state_agi - 475000) / 50000))
    elif 525000 < state_agi <= 1000000:
        l["46"] = whole(l["45"] * Decimal("0.50"))
    l["47"] = l["45"] - l["46"]
    if state_agi > 1000000:
        l["47"] = whole(l["19"] * Decimal("0.25" if state_agi > 10000000 else "0.50"))
    l["48"] = ZERO if nonresident_form else tuition
    l["49"] = l["47"] + l["48"]
    return l
