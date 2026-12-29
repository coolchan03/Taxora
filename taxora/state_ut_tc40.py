"""Utah 2025 Form TC-40 (full-year, part-year and nonresident): lines 4-43, bounded.

Official pinned sources (references/state-local/US-UT/2025/, SHA-256 in data/ut-2025-sources-sha256.json;
files.tax.utah.gov): tc-40.pdf, tc-40inst.pdf (2025 TC-40 instructions), tc-40a.pdf, tc-40b.pdf, tc-40s.pdf,
tc-40w.pdf and their instructions.

Rules read: 9 = 4 + 5 - 7 - 8; 10 = 4.5% of 9; 11 = $2,111 x line 2d dependents; 15 = 11 + 12 - 14; 16 = 6% of 15;
17 = $18,213 single/MFS, $27,320 HOH, $36,426 MFJ/qualifying surviving spouse; 19 = 1.3% of (9 - 17);
20 = 16 - 19; 22 = 10 - 20, or zero for a qualified exempt taxpayer (federal AGI not above the federal standard
deduction of $15,750 / $23,625 / $31,500, plus the Schedule 1-A line 37 senior deduction). Lines do not go below zero.
Whole dollars, 50 cents and over rounds up.
Nonresident and part-year: 25 = TC-40B line 41; line 37 = its credits x TC-40B line 39. TC-40A, TC-40B, TC-40S: state_ut_schedules.py.
Withholding: TC-40W Part 1 (W-2 and 1099 rows) computes line 33 when tc40w_rows is given; state_ut_tc40w.py.
Refused: unreviewed input, missing use tax, line 14 above line 13, a total typed together with its TC-40A codes.
Entered, not computed: lines 7, 12, 14, 28-31, 33-35, 40, 43, and lines 5, 8, 24, 26, 36, 37 when TC-40A is not used.
Not built: TC-40W Parts 2 and 3, TC-40 page 3 Part 5 withholding, and TC-40A row printing (its part totals print on TC-40).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora import state_ut_schedules as _s
from taxora import state_ut_tc40w as _tc40w
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
# status: (line 17 base phase-out amount, federal standard deduction used by the line 21 worksheet)
STATUSES = {"single": (18213, 15750), "mfj": (36426, 31500), "mfs": (18213, 15750), "hoh": (27320, 23625),
            "qw": (36426, 31500)}
VERIFICATION = ("Official pinned 2025 Utah TC-40, TC-40A, TC-40B, TC-40S, TC-40W and TC-40 instructions "
               "(files.tax.utah.gov).")
SOURCES = ("https://files.tax.utah.gov/tax/forms/current/tc-40.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40inst.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40a.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40b.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40s.pdf",
           "https://files.tax.utah.gov/tax/forms/current/tc-40w.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State UT Tc40', 'n/a', f"Utah TC-40 {label} cannot be negative.", f"Utah TC-40 {label} cannot be negative.")
    return m


RESIDENCY = ("full_year", "part_year", "nonresident")
ENTRY_TABLES, ENTRY_CHOICES = _s.ENTRY_TABLES, {"filing_status": tuple(STATUSES), "residency": RESIDENCY}
ENTRY_CAPTIONS = {**_s.ENTRY_CAPTIONS, "additions": "Line 5: additions (when TC-40A is not used)", "subtractions": "Line 8: subtractions (when TC-40A is not used)",
                  "federal_deduction": "Line 12: federal standard or itemized deduction", "state_income_tax_deducted": "Line 14: state income tax on federal Schedule A",
                  "state_refund": "Line 7: state tax refund in federal income", "dependents": "Line 2d: dependents", "previous_refund": "Line 29: previous refund (amended)",
                  "previous_payment": "Line 35: previous payment (amended)", "use_tax": "Line 31: use tax"}


def compute_tc40(*, filing_status, federal_agi, federal_deduction, dependents=0, additions="0", state_refund="0",
                 subtractions="0", state_income_tax_deducted="0", senior_deduction="0",
                 allowed_standard_deduction=None, apportionable_credits="0", nonapportionable_credits="0",
                 contributions="0", recapture="0", use_tax=None, withholding="0", tc40w_rows=None, prepayments="0",
                 nonapportionable_refundable="0", apportionable_refundable="0", penalty_and_interest="0",
                 refund_subtractions="0", residency="full_year", income_changes=None, credit_amounts=None, credit_facts=None, other_states=None,
                 tc40b=None, previous_refund="0", previous_payment="0", reviewed=False):
    require_state_package("UT")
    if not reviewed:
        raise refuse('State UT Tc40', 'n/a', "Utah TC-40 input must be reviewed.", "Utah TC-40 input must be reviewed.")
    if residency not in RESIDENCY:
        raise refuse('State UT Tc40', 'n/a', "Utah TC-40 residency must be one of " + ", ".join(RESIDENCY) + ".", "Utah TC-40 residency must be one of " + ", ".join(RESIDENCY) + ".")
    if (residency != "full_year") != bool(tc40b):
        raise refuse('State UT Tc40', 'n/a', "Utah TC-40B is for, and needed by, nonresidents and part-year residents.", "Utah TC-40B is for, and needed by, nonresidents and part-year residents.")
    if other_states and residency != "full_year":
        raise refuse('State UT Tc40', 'n/a', "Utah TC-40S here is for full-year residents; a part-year resident enters code 17.", "Utah TC-40S here is for full-year residents; a part-year resident enters code 17.")
    if filing_status not in STATUSES:
        raise refuse('State UT Tc40', 'n/a', "Utah TC-40 filing status must be one of " + ", ".join(STATUSES) + ".", "Utah TC-40 filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None:
        raise refuse('State UT Tc40', '31', "Utah TC-40 line 31 use tax must be entered (enter 0 when none is owed).", "Utah TC-40 line 31 use tax must be entered (enter 0 when none is owed).")
    if type(dependents) is not int or dependents < 0:
        raise refuse('State UT Tc40', '2d', "Utah TC-40 line 2d dependents must be a whole number, zero or more.", "Utah TC-40 line 2d dependents must be a whole number, zero or more.")
    sheet = _tc40w.compute_tc40w(rows=tc40w_rows, reviewed=reviewed) if tc40w_rows is not None else None
    if sheet is not None and _a("line 33", withholding):
        raise refuse('State UT Tc40', '33', "Utah TC-40 line 33: enter the TC-40W rows or the withholding total, not both.",
                     "Keep the TC-40W rows and clear the typed line 33 amount.")
    base, standard = STATUSES[filing_status]
    if allowed_standard_deduction is not None:
        standard = _a("allowed standard deduction", allowed_standard_deduction)
    a_part, changes = {}, _s.picked(income_changes, {**_s.ADDITIONS, **_s.SUBTRACTIONS}, "TC-40A")

    def total(label, typed, codes, prefix):
        """A TC-40 line from its TC-40A codes, or as typed."""
        typed = _a(label, typed)
        if codes and typed:
            raise refuse('State UT Tc40', 'n/a', f"Utah TC-40 {label}: enter the TC-40A codes or the total, not both.", f"Utah TC-40 {label}: enter the TC-40A codes or the total, not both.")
        a_part.update({prefix + k: v for k, v in codes.items()})
        return sum(codes.values(), ZERO) or typed

    l = {"4": _w(money(federal_agi)), "5": total("line 5", additions, {k: v for k, v in changes.items() if k in _s.ADDITIONS}, "p1_")}
    l["6"] = l["4"] + l["5"]
    l["7"], l["8"] = _a("line 7", state_refund), total("line 8", subtractions, {k: v for k, v in changes.items() if k in _s.SUBTRACTIONS}, "p2_")
    l["9"] = l["6"] - l["7"] - l["8"]
    l["10"] = max(ZERO, _w(l["9"] * Decimal("0.045")))
    l["11"] = Decimal(2111 * dependents)
    l["12"] = _a("line 12", federal_deduction)
    l["13"] = l["11"] + l["12"]
    l["14"] = _a("line 14", state_income_tax_deducted)
    if l["14"] > l["13"]:
        raise refuse('State UT Tc40', '14', "Utah TC-40 line 14 cannot exceed line 13.", "Utah TC-40 line 14 cannot exceed line 13.")
    l["15"] = l["13"] - l["14"]
    l["16"] = _w(l["15"] * Decimal("0.06"))
    l["17"] = Decimal(base)
    l["18"] = max(ZERO, l["9"] - l["17"])
    l["19"] = _w(l["18"] * Decimal("0.013"))
    l["20"] = max(ZERO, l["16"] - l["19"])
    l["21"] = l["4"] <= standard + _a("senior deduction", senior_deduction)
    l["22"] = ZERO if l["21"] else max(ZERO, l["10"] - l["20"])
    l["23"] = l["22"]
    amounts = _s.picked(credit_amounts, {**_s.APPORTIONABLE, **_s.OTHER_CREDITS, **_s.REFUNDABLE}, "TC-40A")
    part3, part4, part5 = _s.figured_credits(credit_facts, filing_status=filing_status, federal_agi=l["4"], total_income=l["6"], utah_income=l["9"], municipal=changes.get("57", ZERO),
                                             dependents=dependents)
    part3.update({k: v for k, v in amounts.items() if k in _s.APPORTIONABLE})
    part4.update({k: v for k, v in amounts.items() if k in _s.OTHER_CREDITS})
    part5.update({k: v for k, v in amounts.items() if k in _s.REFUNDABLE and k != "ME"})
    out = {}
    if other_states:
        if "17" in part4:
            raise refuse('State UT Tc40', 'n/a', "Utah code 17: enter the TC-40S states or the amount, not both.", "Utah code 17: enter the TC-40S states or the amount, not both.")
        out["tc40s"], part4["17"] = _s.tc40s(other_states, federal_agi=l["4"], tax=l["22"])
    l["24"] = total("line 24", apportionable_credits, part3, "p3_")
    l["25"], share = max(ZERO, l["23"] - l["24"]), Decimal(1)
    if tc40b:
        out["tc40b"] = _s.tc40b(tc40b, utah_income=l["9"], tax_after_credits=l["25"])
        l["25"], share = out["tc40b"]["41"], out["tc40b"]["39"]
    l["26"] = total("line 26", nonapportionable_credits, part4, "p4_")
    l["27"] = max(ZERO, l["25"] - l["26"])
    l["28"], l["29"], l["30"] = _a("line 28", contributions), _a("line 29", previous_refund), _a("line 30", recapture)
    l["31"] = _a("line 31", use_tax)
    l["32"] = l["27"] + l["28"] + l["29"] + l["30"] + l["31"]
    l["33"], l["34"] = _a("line 33", withholding), _a("line 34", prepayments)
    if sheet is not None:
        l["33"] = sheet["total"]
    l["35"] = _a("line 35", previous_payment)
    l["36"] = total("line 36", nonapportionable_refundable, part5, "p5_")
    l["37"] = _w(total("line 37", apportionable_refundable, {k: v for k, v in amounts.items() if k == "ME"}, "p6_") * share)
    l["38"] = l["33"] + l["34"] + l["35"] + l["36"] + l["37"]
    l["39"] = max(ZERO, l["32"] - l["38"])
    l["40"] = _a("line 40", penalty_and_interest)
    l["41"] = l["39"] + l["40"]
    l["42"] = max(ZERO, l["38"] - l["32"])
    if l["40"] and l["42"]:
        raise refuse('State UT Tc40', '40', "Utah TC-40 line 40 with a refund is not supported.", "Utah TC-40 line 40 with a refund is not supported.")
    l["43"] = _a("line 43", refund_subtractions)
    if l["43"] > l["42"]:
        raise refuse('State UT Tc40', '43', "Utah TC-40 line 43 cannot exceed the line 42 refund.", "Utah TC-40 line 43 cannot exceed the line 42 refund.")
    if a_part:
        out["tc40a"] = a_part
    l.update(out)
    l["verification"], l["sources"] = VERIFICATION, SOURCES
    return l
