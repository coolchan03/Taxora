"""Connecticut 2025 Form CT-1040 (full-year resident): lines 1-30 and Schedules 1-5.

Sources (pinned in data/ct-2025-sources-sha256.json): 2025 CT-1040 (Rev. 12/25) and its instructions, including
the Tax Calculation Schedule (Tables A-E, pages 19-23), the Property Tax Credit Table (page 27) and Schedule CT-EITC
line instructions.
  5 = 1 + 2 - 4; 6 = Tax Calculation Schedule: exemption (A), rates (B), 2% phase-out add-back (C), recapture (D),
  personal credit decimal (E); 11 = property tax paid up to $300 and line 10, reduced by the page 27 decimal;
  12, 14, 16 floor at zero; 7, 13, 20a, 27-28 and Schedules 1, 2, 4 and 5: see state_ct_schedules.
The schedule is used for every income; the DRS web tax tables (AGI up to $102,000) are not used and can differ by
a few dollars. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (CT-1040NR/PY), unknown status, negative amounts, CT EITC on MFS
without the joint AGI, a second vehicle unless joint, lines 23-24a above line 22.
Entered, not computed: 1, 9 (CT-6251), 18, 19, 20, 20b-d, 24 (CT-CHET), 29 (CT-2210), the special-accrual income adjustment.
"""
from decimal import Decimal, ROUND_CEILING

from taxora import state_ct_schedules as sch
from taxora._state_lines import ZERO, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Connecticut CT-1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_GROUP = {"single": "s", "mfs": "f", "mfj": "j", "widowed": "j", "hoh": "h"}
_EXEMPT = {"s": (15000, 30000), "j": (24000, 48000), "f": (12000, 24000), "h": (19000, 38000)}
_RATES = {
    "s": ((0, 0, "0.02"), (10000, 200, "0.045"), (50000, 2000, "0.055"), (100000, 4750, "0.06"),
          (200000, 10750, "0.065"), (250000, 14000, "0.069"), (500000, 31250, "0.0699")),
    "j": ((0, 0, "0.02"), (20000, 400, "0.045"), (100000, 4000, "0.055"), (200000, 9500, "0.06"),
          (400000, 21500, "0.065"), (500000, 28000, "0.069"), (1000000, 62500, "0.0699")),
    "h": ((0, 0, "0.02"), (16000, 320, "0.045"), (80000, 3200, "0.055"), (160000, 7600, "0.06"),
          (320000, 17200, "0.065"), (400000, 22400, "0.069"), (800000, 50000, "0.0699"))}
# add-back: (start, step, amount per step, cap)
_ADDBACK = {"s": (56500, 5000, 25, 250), "j": (100500, 5000, 50, 500), "f": (50250, 2500, 25, 250),
            "h": (78500, 4000, 40, 400)}
# recapture: sum of (start, step, amount per step, cap)
_RECAPTURE = {"s": ((105000, 5000, 25, 250), (200000, 5000, 90, 2700), (500000, 5000, 50, 450)),
              "j": ((210000, 10000, 50, 500), (400000, 10000, 180, 5400), (1000000, 10000, 100, 900)),
              "h": ((168000, 8000, 40, 400), (320000, 8000, 140, 4200), (800000, 8000, 80, 720))}
_HUNDREDTHS = (75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0)
_CREDIT_BOUNDS = {
    "s": (15000, 18800, 19300, 19800, 20300, 20800, 21300, 21800, 22300, 25000, 25500, 26000, 26500, 31300, 31800,
          32300, 32800, 33300, 60000, 60500, 61000, 61500, 62000, 62500, 63000, 63500, 64000, 64500),
    "j": (24000, 30000, 30500, 31000, 31500, 32000, 32500, 33000, 33500, 40000, 40500, 41000, 41500, 50000, 50500,
          51000, 51500, 52000, 96000, 96500, 97000, 97500, 98000, 98500, 99000, 99500, 100000, 100500),
    "f": (12000, 15000, 15500, 16000, 16500, 17000, 17500, 18000, 18500, 20000, 20500, 21000, 21500, 25000, 25500,
          26000, 26500, 27000, 48000, 48500, 49000, 49500, 50000, 50500, 51000, 51500, 52000, 52500),
    "h": (19000, 24000, 24500, 25000, 25500, 26000, 26500, 27000, 27500, 34000, 34500, 35000, 35500, 44000, 44500,
          45000, 45500, 46000, 74000, 74500, 75000, 75500, 76000, 76500, 77000, 77500, 78000, 78500)}
# property credit: AGI up to start has no reduction, then 0.15 per $10,000 (MFS $5,000) until 1.00
_PROPERTY = {"s": (49500, 10000), "j": (70500, 10000), "f": (35250, 5000), "h": (54500, 10000)}

ENTRY_TABLES = {
    **sch.TABLES[0], "social_security": sch.SOCIAL_SECURITY, "pensions": sch.PENSIONS, "other_jurisdictions": sch.JURISDICTIONS,
    "other_credits": sch.IT_CREDITS, "use_tax": sch.USE_TAX, "charity": sch.CHARITY,
}
ENTRY_CAPTIONS = {
    "additions": "Schedule 1 lines 31-37: additions", "subtractions": "Schedule 1 lines 39-49: subtractions",
    "social_security": "Line 41: Social Security worksheet", "pensions": "Line 48b: pension and annuity worksheet",
    "other_jurisdictions": "Schedule 2: tax paid elsewhere", "modified_agi": "Line 51, if not line 5", "amt": "Line 9: CT-6251",
    "other_jurisdiction_credit": "Line 7, if Schedule 2 is not used", "residence_property_tax": "Line 60: tax on primary residence",
    "vehicle_tax": "Line 61: auto 1", "second_vehicle_tax": "Line 62: auto 2 (joint)", "other_credits": "Schedule CT-IT Credit: amounts applied",
    "use_tax": "Line 69: use tax by rate", "joint_federal_agi": "CT-EITC line 13: joint AGI, if separate here only",
    "claim_of_right_credit": "Line 20b: CT-1040 CRC", "pass_through_credit": "Line 20c: Schedule CT-PE",
    "historic_home_credit": "Line 20d: historic home credit", "charity": "Schedule 5: contributions", "chet": "Line 24: CHET contribution",
    "months_late": "Lines 27-28: months late, or 0", "underpayment_interest": "Line 29: CT-2210 interest",
}


def _steps(agi, start, step):
    return max(ZERO, ((agi - start) / step).to_integral_value(ROUND_CEILING))


def tax_calculation(*, filing_status, ct_agi):
    """Tax Calculation Schedule lines 2-10 (line 10 is CT-1040 line 6)."""
    require_state_package("CT")
    status(_P, filing_status, STATUSES)
    agi = signed(ct_agi)
    group = _GROUP[filing_status]
    rates = _RATES["s" if group == "f" else group]
    maximum, start = _EXEMPT[group]
    s = {"2": max(ZERO, maximum - 1000 * _steps(agi, start, 1000))}
    s["3"] = max(ZERO, agi - s["2"])
    over, base, rate = [band for band in rates if s["3"] > band[0]][-1] if s["3"] > 0 else rates[0]
    s["4"] = whole(base + (s["3"] - over) * Decimal(rate))
    begin, step, each, cap = _ADDBACK[group]
    s["5"] = min(Decimal(cap), each * _steps(agi, begin, step))
    s["6"] = sum((min(Decimal(c), a * _steps(agi, b, d))
                  for b, d, a, c in _RECAPTURE["s" if group == "f" else group]), ZERO)
    s["7"] = s["4"] + s["5"] + s["6"]
    passed = sum(1 for bound in _CREDIT_BOUNDS[group] if agi > bound)
    s["8"] = Decimal(_HUNDREDTHS[passed - 1]) / 100 if passed else ZERO
    s["9"] = whole(s["7"] * s["8"])
    s["10"] = s["7"] - s["9"]
    return s


def property_tax_credit(*, filing_status, ct_agi, property_tax_paid, tax_before_credit):
    require_state_package("CT")
    status(_P, filing_status, STATUSES)
    agi = signed(ct_agi)
    paid, tax = nonneg(_P, "line 63", property_tax_paid), nonneg(_P, "line 10", tax_before_credit)
    line65 = min(paid, Decimal(300))
    start, step = _PROPERTY[_GROUP[filing_status]]
    reduction = min(Decimal("1.00"), Decimal("0.15") * _steps(agi, start, step))
    return min(line65 - whole(line65 * reduction), tax)


def compute_ct1040(*, filing_status, federal_agi, additions="0", subtractions="0", social_security=None, pensions=None,
                   other_jurisdictions=(), modified_agi=None, other_jurisdiction_credit="0",
                   amt="0", residence_property_tax="0", vehicle_tax="0", second_vehicle_tax="0", other_credits="0",
                   use_tax="0", withholding="0", estimated_payments="0", extension_payment="0", federal_eic="0",
                   eitc_qualifying_child=False, joint_federal_agi=None, claim_of_right_credit="0", pass_through_credit="0",
                   historic_home_credit="0", apply_to_estimates="0", chet="0", charity="0", months_late=0,
                   underpayment_interest="0", part_year_or_nonresident=False, amt_schedule=None, ct2210=None, reviewed=False):
    require_state_package("CT")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1": signed(federal_agi)}
    l["2"], l["4"] = sch.modifications(_P, 0, l, filing_status, l["1"], additions, subtractions, social_security, pensions)
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"] = tax_calculation(filing_status=filing_status, ct_agi=str(l["5"]))["10"]
    second = n("62", second_vehicle_tax)
    if second and filing_status not in ("mfj", "widowed"):
        raise ValueError(f"{_P} a second vehicle is only for a joint or surviving spouse return.")
    l["60"], l["61"], l["62"] = n("60", residence_property_tax), n("61", vehicle_tax), second
    l["63"] = l["60"] + l["61"] + second
    credit = lambda tax: property_tax_credit(filing_status=filing_status, ct_agi=str(l["5"]), property_tax_paid=str(l["63"]),
                                             tax_before_credit=str(tax))
    l["7"], l["9"] = n("7", other_jurisdiction_credit), n("9", amt)
    if amt_schedule is not None:
        from taxora.state_ct_6251 import compute_ct6251
        if l["9"]:
            raise ValueError(f"{_P} line 9 is computed from Form CT-6251; clear the typed amount.")
        given = {**amt_schedule}
        if "20" in dict(given.get("lines") or {}) or {"filing_status", "residency", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Form CT-6251 takes line 20 and the filing status from Form CT-1040.")
        given["lines"] = dict(given.get("lines") or {}, **{"20": str(l["6"])})
        l["ct_6251"] = compute_ct6251(filing_status=filing_status, reviewed=True, **given)
        l["9"] = l["ct_6251"]["23"]
    if other_jurisdictions:
        if l["7"]:
            raise ValueError(f"{_P} line 7: enter the jurisdictions (Schedule 2) or the amount, not both.")
        base = l["5"] if modified_agi is None else n("51", modified_agi)
        # line 55 is line 6 less line 11, and line 11 is limited by line 10; the full property credit is used here
        l["7"] = sch.jurisdiction_credit(_P, 0, other_jurisdictions, base, l["6"] - credit(l["6"]), l)
    l["8"] = max(ZERO, l["6"] - l["7"])
    l["10"] = l["8"] + l["9"]
    l["11"] = credit(l["10"])
    if l["63"]:
        l["65"], l["68"] = min(l["63"], Decimal(300)), l["11"]
        start, step = _PROPERTY[_GROUP[filing_status]]
        l["66"] = min(Decimal("1.00"), Decimal("0.15") * _steps(l["5"], start, step))
        l["67"] = whole(l["65"] * l["66"])
    l["12"] = max(ZERO, l["10"] - l["11"])
    it = sch.income_tax_credits(_P, other_credits, l["12"])
    l["13"] = it["10"]
    l["14"] = max(ZERO, l["12"] - l["13"])
    l["15"] = l["69"] = sch.use_tax(_P, use_tax, 69, l)
    l["16"] = l["17"] = l["14"] + l["15"]
    l["18"], l["19"], l["20"] = n("18", withholding), n("19", estimated_payments), n("20", extension_payment)
    eic = sch.earned_income_credit(_P, federal_eic, eitc_qualifying_child, str(l["1"]), joint_federal_agi)
    if eic and filing_status == "mfs" and joint_federal_agi is None:
        raise ValueError(f"{_P} the earned income credit on a separate return needs the joint federal adjusted gross income.")
    if eic and filing_status != "mfs" and joint_federal_agi is not None:
        raise ValueError(f"{_P} Schedule CT-EITC lines 12-15 are only for a married separate return.")
    l["20a"] = eic.get("16", ZERO)
    l["20b"], l["20c"], l["20d"] = n("20b", claim_of_right_credit), n("20c", pass_through_credit), n("20d", historic_home_credit)
    l["21"] = sum((l[k] for k in ("18", "19", "20", "20a", "20b", "20c", "20d")), ZERO)
    gifts = l["70"] = sch.charities(_P, charity, 70, l)
    if ct2210 is not None:
        from taxora.state_ct_2210 import compute_ct2210
        given = dict(ct2210)
        if n("underpayment interest", underpayment_interest) or {"line1", "withholding", "pe_credit"} & set(given):
            raise ValueError(f"{_P}: Form CT-2210 takes lines 1, 3 and 3a from this return and fills the interest line.")
        l["ct_2210"] = compute_ct2210(line1=str(l["14"]), withholding=str(l["18"]), pe_credit=str(l["20c"]), **given)
        underpayment_interest = str(l["ct_2210"]["17"])
    sch.finish(_P, l, 0, apply_to_estimates=apply_to_estimates, chet=chet, charity=gifts, months_late=months_late,
               underpayment_interest=underpayment_interest)
    if eic:
        l["schedule_eitc"] = eic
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
