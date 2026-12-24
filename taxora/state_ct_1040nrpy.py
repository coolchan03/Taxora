"""Connecticut 2025 Form CT-1040NR/PY with Schedules 1-4, CT-SI and CT-1040AW.

Sources (pinned in data/ct-2025-sources-sha256.json): CT-1040NR/PY (Rev. 12/25), its instructions, Schedules CT-SI and CT-1040AW.
  5 = 1 + 2 - 4; 6 = CT-SI line 30; 7 = the larger of 5 and 6; 8 = Tax Calculation Schedule on 7 (zero when 7 is zero or less);
  9 = 6 / 5 to four places, 0 to 1.0000, and 1.0000 when 6 is at least 5; 10 = 9 x 8; 12 = 10 - 11; 14 = 12 + 13; 16 = 14 - 15.
  Part-year: CT-SI = CT-1040AW columns B (resident period) + D (Connecticut sources in the nonresident period); column A line 30 must
  equal line 5. Schedule 2 line 57 = column B line 30 / line 6 (at most 1.0000) x line 10.
Refused: unreviewed input, Schedule 2 for a nonresident, CT-1040AW for a nonresident, column A not equal to line 5, a column B plus C
that does not add to column A.
Entered, not computed: CT-6251, CT-CHET, CT-PE, CT-2210 and claim of right amounts; the special accrual and spouse special rules.
There is no earned income or property tax credit on this form.
"""
from decimal import Decimal

from taxora import state_ct_schedules as sch
from taxora._state_lines import ZERO, form_lines, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ct_1040 import STATUSES, tax_calculation

_P = "Connecticut CT-1040NR/PY"
RESIDENCY = ("nonresident", "part-year")
_LINES = ("1 Wages; 2 Taxable interest; 3 Ordinary dividends; 4 Alimony received; 5 Business income (loss); 6 Capital gain (loss); "
          "7 Other gains (losses); 8 IRA distributions; 9 Pensions and annuities; 10 Rents, partnerships, S corporations, trusts; "
          "11 Farm income (loss); 12 Unemployment; 13 Social security; 14 Other income; 16 Educator expenses; "
          "17 Reservists, artists, officials; 18 Health savings account; 19 Armed forces moving; 20 Half of self-employment tax; "
          "21 Self-employed plans; 22 Self-employed health insurance; 23 Early withdrawal penalty; 24 Alimony paid; 25 IRA deduction; "
          "26 Student loan interest; 27 Archer MSA; 28 Other adjustments")
_ALLOWED = tuple(str(i) for i in range(1, 29) if i != 15)
_LOSS = ("5", "6", "7", "10", "11", "14")
ENTRY_CHOICES = {"residency": RESIDENCY}
ENTRY_TABLES = {
    **sch.TABLES[2], "social_security": sch.SOCIAL_SECURITY, "pensions": sch.PENSIONS, "connecticut_income": form_lines(_LINES),
    "modified_income": form_lines(_LINES), "resident_period": form_lines(_LINES), "nonresident_connecticut": form_lines(_LINES),
    "other_jurisdictions": sch.JURISDICTIONS, "other_credits": sch.IT_CREDITS, "use_tax": sch.USE_TAX, "charity": sch.CHARITY,
}
ENTRY_CAPTIONS = {
    "additions": "Schedule 1 lines 33-39: additions", "subtractions": "Schedule 1 lines 41-51: subtractions",
    "social_security": "Line 43: Social Security worksheet", "pensions": "Line 50b: pension and annuity worksheet",
    "connecticut_income": "Schedule CT-SI: Connecticut amounts (nonresident)", "modified_income": "CT-1040AW column A: federal, as modified",
    "resident_period": "CT-1040AW column B: resident period", "nonresident_connecticut": "CT-1040AW column D: Connecticut, nonresident period",
    "other_jurisdictions": "Schedule 2: tax paid elsewhere while a resident", "modified_agi": "Line 53, if not CT-1040AW column B line 30",
    "amt": "Line 13: CT-6251", "other_credits": "Schedule CT-IT Credit: amounts applied", "use_tax": "Line 62: use tax by rate",
    "claim_of_right_credit": "Line 22a: CT-1040 CRC", "pass_through_credit": "Line 22b: Schedule CT-PE",
    "historic_home_credit": "Line 22c: historic home credit", "charity": "Schedule 4: contributions", "chet": "Line 26: CHET contribution",
    "months_late": "Lines 29-30: months late, or 0", "underpayment_interest": "Line 31: CT-2210 interest",
}


def _column(value, label, s, c=""):
    """CT-SI or CT-1040AW lines into `s`; returns line 30."""
    if not isinstance(value, dict):
        s["30" + c] = signed(value)
        return s["30" + c]
    for line, v in value.items():
        line = str(line).lower().removeprefix("line").strip(" _")
        if line not in _ALLOWED:
            raise ValueError(f"{_P} {label} has no line {line}.")
        s[line + c] = signed(v) if line in _LOSS else nonneg(_P, f"{label} line {line}", v)
    _totals(s, c)
    return s["30" + c]


def _totals(s, c=""):
    s["15" + c] = sum((s.get(f"{i}{c}", ZERO) for i in range(1, 15)), ZERO)
    s["29" + c] = sum((s.get(f"{i}{c}", ZERO) for i in range(16, 29)), ZERO)
    s["30" + c] = s["15" + c] - s["29" + c]


def compute_ct1040nrpy(*, filing_status, residency, federal_agi, additions="0", subtractions="0", social_security=None, pensions=None,
                       connecticut_income=None, modified_income=None, resident_period=None, nonresident_connecticut=None,
                       other_jurisdictions=(), modified_agi=None, amt="0", other_credits="0", use_tax="0", withholding="0",
                       estimated_payments="0", extension_payment="0", claim_of_right_credit="0", pass_through_credit="0",
                       historic_home_credit="0", apply_to_estimates="0", chet="0", charity="0", months_late=0,
                       underpayment_interest="0", amt_schedule=None, ct2210=None, reviewed=False):
    require_state_package("CT")
    if not reviewed:
        raise ValueError(f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l, si, aw = {"1": signed(federal_agi)}, {}, {}
    l["2"], l["4"] = sch.modifications(_P, 2, l, filing_status, l["1"], additions, subtractions, social_security, pensions)
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    if residency == "nonresident":
        if modified_income or resident_period or nonresident_connecticut or other_jurisdictions:
            raise ValueError(f"{_P}: Schedule CT-1040AW and Schedule 2 are only for part-year residents.")
        l["6"] = _column(connecticut_income or "0", "Schedule CT-SI", si)
    else:
        if connecticut_income:
            raise ValueError(f"{_P}: a part-year resident enters Schedule CT-1040AW, not Schedule CT-SI.")
        for value, c in ((modified_income, "a"), (resident_period, "b"), (nonresident_connecticut, "d")):
            _column(value or {}, "Schedule CT-1040AW column " + c.upper(), aw, c)
        if aw["30a"] != l["5"]:
            raise ValueError(f"{_P}: Schedule CT-1040AW column A line 30 ({aw['30a']}) must equal line 5 ({l['5']}).")
        for line in _ALLOWED:
            rest = aw.get(line + "a", ZERO) - aw.get(line + "b", ZERO)
            if rest:
                aw[line + "c"] = rest
            both = aw.get(line + "b", ZERO) + aw.get(line + "d", ZERO)
            if both:
                si[line] = both
        _totals(aw, "c")
        _totals(si)
        l["6"] = si["30"]
    l["7"] = max(l["5"], l["6"])
    l["8"] = tax_calculation(filing_status=filing_status, ct_agi=str(l["7"]))["10"] if l["7"] > 0 else ZERO
    l["9"] = sch.ONE if l["6"] >= l["5"] else (max(ZERO, l["6"]) / l["5"]).quantize(sch.ONE)
    l["10"] = whole(l["9"] * l["8"])
    l["11"] = ZERO
    if other_jurisdictions:
        base = aw["30b"] if modified_agi is None else n("53", modified_agi)
        share = min(sch.ONE, max(ZERO, aw["30b"]) / l["6"]).quantize(sch.ONE) if l["6"] > 0 else ZERO
        l["11"] = sch.jurisdiction_credit(_P, 2, other_jurisdictions, base, whole(share * l["10"]), l)
    l["12"] = max(ZERO, l["10"] - l["11"])
    l["13"] = n("13", amt)
    if amt_schedule is not None:
        from taxora.state_ct_6251 import compute_ct6251
        if l["13"]:
            raise ValueError(f"{_P} line 13 is computed from Form CT-6251; clear the typed amount.")
        given = {**amt_schedule}
        if "20" in dict(given.get("lines") or {}) or {"filing_status", "residency", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Form CT-6251 takes line 20, the status and the residency from Form CT-1040NR/PY.")
        given["lines"] = dict(given.get("lines") or {}, **{"20": str(l["10"])})
        l["ct_6251"] = compute_ct6251(filing_status=filing_status, reviewed=True,
                                      residency="part_year" if residency in ("part_year", "part-year") else "nonresident",
                                      **given)
        l["13"] = l["ct_6251"]["23"]
    l["14"] = l["12"] + l["13"]
    it = sch.income_tax_credits(_P, other_credits, l["14"])
    l["15"] = it["10"]
    l["16"] = l["14"] - l["15"]
    l["17"] = l["62"] = sch.use_tax(_P, use_tax, 62, l)
    l["18"] = l["19"] = l["16"] + l["17"]
    l["20"], l["21"], l["22"] = n("20", withholding), n("21", estimated_payments), n("22", extension_payment)
    l["22a"], l["22b"], l["22c"] = n("22a", claim_of_right_credit), n("22b", pass_through_credit), n("22c", historic_home_credit)
    l["23"] = sum((l[k] for k in ("20", "21", "22", "22a", "22b", "22c")), ZERO)
    gifts = l["63"] = sch.charities(_P, charity, 63, l)
    if ct2210 is not None:
        from taxora.state_ct_2210 import compute_ct2210
        given = dict(ct2210)
        if n("underpayment interest", underpayment_interest) or {"line1", "withholding", "pe_credit"} & set(given):
            raise ValueError(f"{_P}: Form CT-2210 takes lines 1, 3 and 3a from this return and fills the interest line.")
        l["ct_2210"] = compute_ct2210(line1=str(l["16"]), withholding=str(l["20"]), pe_credit=str(l["22b"]), **given)
        underpayment_interest = str(l["ct_2210"]["17"])
    sch.finish(_P, l, 2, apply_to_estimates=apply_to_estimates, chet=chet, charity=gifts, months_late=months_late,
               underpayment_interest=underpayment_interest)
    l["schedule_si"] = si
    if aw:
        l["schedule_aw"] = aw
    if isinstance(other_credits, dict):
        l["schedule_it"] = it
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "amt_schedule": _record(
    ("lines", "CT-6251 lines", _record(("1", "Line 1: federal AMTI"), ("2", "Line 2: additions"), ("4", "Line 4: subtractions"),
                                      ("13", "Line 13: credit for AMT paid to another jurisdiction"))),
    ("federal_line7", "Federal Form 6251 line 7"),
    ("federal_part3", "Federal Form 6251 Part III", _record(*((k, f"Line {k}") for k in ("13", "14", "15", "20", "27")))),
    ("ct_source_amount", "Connecticut-source part of line 5"),
    ("schedule_a", "Schedule A", _record(("53", "Line 53"), ("columns", "Lines 55 and 59", _tuples(("c55", "Line 55"), ("c59", "Line 59"))))),
    ("under_24", "Under 24 with the federal exemption limit", "bool"), ("form_2555", "Federal Form 2555 filed", "bool")),
                "ct2210": _record(
    ("prior_year_tax", "CT-2210 line 5: 2024 tax (blank when not used)"), ("farmer", "Farmer or fisherman", "bool"),
    ("annualized_line10", "Line 10 from Schedule A (annualized)", _COLS4),
    ("actual_withholding", "Line 11b: cumulative withholding actually withheld (Box C)", _COLS4),
    ("timely_payments", "Line 15: timely payments, cumulative", _COLS4),
    ("late_payments", "Schedule B: late payments in each month", _record(
        ("A", "Worksheet A", _record(("1", "4/16-5/15"), ("2", "5/16-6/15"))),
        ("B", "Worksheet B", _record(("1", "6/16-7/15"), ("2", "7/16-8/15"), ("3", "8/16-9/15"))),
        ("C", "Worksheet C", _record(("1", "9/16-10/15"), ("2", "10/16-11/15"), ("3", "11/16-12/15"), ("4", "12/16-1/15"))),
        ("D", "Worksheet D", _record(("1", "1/16-2/15"), ("2", "2/16-3/15"), ("3", "3/16-4/15"))))),
    ("paid_by_january_31", "Return filed and paid in full by January 31, 2026", "bool"),
    ("no_2024_liability", "Box F or G: no 2024 liability", "bool"))}
