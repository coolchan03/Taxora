"""Georgia 2025 Form 500 as one entry point: the return, Schedule 1 page 1 and Schedule 3 with printed line names, and Form IND-CR.

Sources (pinned in data/ga-2025-sources-sha256.json): the 2025 Form 500 print file (Form 500, Schedules 1-3, IND-CR 201-214
and Summary Worksheet) and the IT-511 booklet. All rules of Form 500 are in state_ga_form500, state_ga_schedule1 and
state_ga_schedule3; this module only names their lines ("8", "s1-14", "s3-5c") so the screen and the printed form agree.
  IND-CR: 201 = home features, at most $500; 202 = 50% of the federal child care credit; 203 = qualified life insurance
  premiums; 204 = 10% of caregiving costs, at most $150; 206 = disaster assistance, at most $500; 208 = $2,000 a child
  (adopted before 2021); 212 = preceptor rotations; 213 = $6,000 a child (adopted from 2021); 214 = $3,000.
  Credits without a carryover (202, 204, 212, 213) are used first; the total cannot exceed the tax left.
Refused: unreviewed input, negative or unknown lines, features over $500, more than 3 or 7 rotations, a full-year return
with Schedule 3 columns, IND-CR 205 (reserved), 207 and 209 (rural physician, 2009 residence: enter by hand on line 20).
Entered, not computed: who qualifies for each credit; Schedule 2 and 2B credits; line 42 (unless Form 500 UET is given as form500uet).
"""
from decimal import Decimal

from taxora._state_lines import form_lines, ZERO, count, detail, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ga_form500 import form500
from taxora.state_ga_schedule1 import compute_schedule1

STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
_P = "Georgia Form 500"
_ADD = ("1", "2", "3", "4", "5")
_SUBTRACT = ("7a", "7b", "7c", "7d", "7e", "7f", "8", "9", "10", "11", "12")
_S3 = ("1", "2", "3", "4", "6", "7")
_GIFTS = tuple(str(i) for i in range(32, 42))
ENTRY_TABLES = {
    "schedule_1_additions": form_lines(
        "1 Interest on other states' bonds; 2 Lump sum distributions; 3 Depreciation; 4 Net operating "
        "loss on the federal return; 5 Other"),
    "schedule_1_subtractions": form_lines(
        "7a Your retirement exclusion; 7b Your military retirement exclusion; 7c Your disability exclusion; "
        "7d Spouse retirement exclusion; 7e Spouse military retirement exclusion; 7f Spouse disability exclusion; 8 "
        "Taxable social security; 9 Path2College 529 plan; 10 U.S. obligation interest; 11 "
        "Depreciation; 12 Other"),
    "gifts": form_lines(
        "32 Wildlife Conservation; 33 Children and Elderly; 34 Cancer Research; 35 Land Conservation; "
        "36 National Guard Foundation; 37 Dog and Cat Sterilization; 38 Saving the Cure; 39 REACH; 40 "
        "Public Safety Memorial; 41 Disabled Veterans' Scholarship"),
    "schedule_3_total": form_lines(
        "1 Wages; 2 Interest and dividends; 3 Business income (loss); 4 Other income (loss); 6 Form "
        "1040 adjustments; 7 Form 500 Schedule 1 adjustments"),
    "schedule_3_georgia": form_lines(
        "1 Wages; 2 Interest and dividends; 3 Business income (loss); 4 Other income (loss); 6 Form "
        "1040 adjustments; 7 Form 500 Schedule 1 adjustments"),
}
from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "April 15"), ("b", "June 16"), ("c", "September 15"), ("d", "January 15"))
_COLS3 = _record(("a", "Through March 31"), ("b", "Through May 31"), ("c", "Through August 31"))
ENTRY_TABLES["form500uet"] = _record(
    ("prior_year_tax", "500 UET line 4: 2024 tax (blank with no 12-month 2024 return)"),
    ("installments", "Installments required (1-4)", "count"),
    ("estimated_payments", "Line 9: estimated tax paid for each period", _COLS4),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("balance_paid_by_january_31", "Return filed and balance paid by January 31, 2026", "bool"),
    ("farmer", "Farmer or fisherman (two-thirds of gross income)", "bool"),
    ("farmer_paid_by_march_1", "Farmer or fisherman who filed and paid by March 1, 2026", "bool"),
    ("estate_exception", "Exception 4: estate of a decedent or testamentary trust", "bool"),
    ("exception1_tax", "Exception 1: tax on 2024 income at 2025 rates"),
    ("exception2_tax", "Exception 2: tax on annualized income", _COLS3),
    ("exception3_tax", "Exception 3: tax on actual income for each period", _COLS3))
ENTRY_CAPTIONS = {
    "schedule_1_additions": "Schedule 1 additions",
    "schedule_1_subtractions": "Schedule 1 subtractions",
    "gifts": "Lines 32-41: gifts",
    "schedule_3_total": "Schedule 3 column A: federal",
    "schedule_3_georgia": "Schedule 3 column C: Georgia",
}


def compute_ga500(*, filing_status, federal_agi, qualified_dependents="0", unborn_dependents="0", schedule_1_additions=None,
                  schedule_1_subtractions=None, itemized_deductions=None, itemized_adjustment="0", spouse_itemizes=False,
                  nol_before_2018="0", nol_2018_and_later="0", low_income_exemptions=None, people_65_or_older="0",
                  claimed_as_dependent=False, inmate=False, other_state_credit="0", eligible_itemizer_credit="0",
                  ind_cr_credits="0", schedule_2_credits="0", withholding="0", other_withholding="0",
                  estimated_payments="0", refundable_credits="0", credited_to_next_year="0", gifts=None,
                  estimated_tax_penalty="0", late_penalty="0", interest="0", part_year_or_nonresident=False,
                  schedule_3_total=None, schedule_3_georgia=None, georgia_resident_at_year_end=False,
                  georgia_resident_183_days_or_last_day=False, form500uet=None, reviewed=False):
    require_state_package("GA")
    n = lambda label, v: count(_P, label, v)
    subset = lambda label, given, allowed: detail(_P, label, given, allowed, {}, negative=allowed)
    w = lambda v: str(signed(v))                             # the form preprints .00: every entry is in whole dollars
    dollars = lambda table: {k: w(v) for k, v in (table or {}).items()}
    schedule_1_additions, schedule_1_subtractions, gifts, schedule_3_total, schedule_3_georgia = map(
        dollars, (schedule_1_additions, schedule_1_subtractions, gifts, schedule_3_total, schedule_3_georgia))
    federal_agi, itemized_adjustment = w(federal_agi), w(itemized_adjustment)
    itemized_deductions = None if itemized_deductions is None else w(itemized_deductions)
    kwargs = {}
    s1 = None
    if part_year_or_nonresident:
        if schedule_1_additions or schedule_1_subtractions:
            raise ValueError(f"{_P} part-year residents and nonresidents enter Schedule 1 results in Schedule 3 line 7.")
        subset("Schedule 3 column A", schedule_3_total, _S3)
        subset("Schedule 3 column C", schedule_3_georgia, _S3)
        lines = {k: {"a": schedule_3_total.get(k, "0"), "c": schedule_3_georgia.get(k, "0")}
                 for k in _S3}
        s3 = {"lines": lines, "itemizing": itemized_deductions is not None}
        if itemized_deductions is not None:
            s3.update(itemized_deductions=itemized_deductions, itemized_reduction=itemized_adjustment)
        kwargs = dict(schedule3_inputs=s3, resident_at_year_end=bool(georgia_resident_at_year_end),
                      georgia_resident_183_days_or_last_day=bool(georgia_resident_183_days_or_last_day))
    else:
        if schedule_3_total or schedule_3_georgia:
            raise ValueError(f"{_P} Schedule 3 is only for part-year residents and nonresidents.")
        kwargs = {"itemized_deductions_12a": itemized_deductions, "itemized_adjustment_12b": itemized_adjustment,
                  "spouse_itemizes": spouse_itemizes}
        if schedule_1_additions or schedule_1_subtractions:
            adds, less = schedule_1_additions, schedule_1_subtractions
            s1 = {}
            detail(_P, "Schedule 1 additions", adds, _ADD, s1)
            detail(_P, "Schedule 1 subtractions", less, _SUBTRACT, s1)
            g = lambda k: str(s1.get(k, "0"))
            total = compute_schedule1(
                additions=tuple(g(k) for k in _ADD), retirement_taxpayer=g("7a"), military_taxpayer=g("7b"),
                retirement_disability_taxpayer=g("7c"), retirement_spouse=g("7d"), military_spouse=g("7e"),
                retirement_disability_spouse=g("7f"), social_security=g("8"), path2college=g("9"),
                us_obligations=g("10"), depreciation_subtraction=g("11"), other_adjustments=g("12"), reviewed=reviewed)
            s1.update({k.removeprefix("line"): v for k, v in total.items()})
            kwargs["schedule1_net_adjustment"] = str(total["line14"])
    detail(_P, "gifts", gifts, _GIFTS, {})
    result = form500(
        status=filing_status, federal_agi=federal_agi, qualified_dependents=n("line 7a", qualified_dependents),
        unborn_dependents=n("line 7b", unborn_dependents), nol_before_2018=w(nol_before_2018),
        nol_2018_and_later=w(nol_2018_and_later),
        low_income_exemptions=None if low_income_exemptions is None else n("line 17a", low_income_exemptions),
        age_65_count=n("people 65 or older", people_65_or_older), claimed_as_dependent=claimed_as_dependent,
        inmate=inmate, other_state_credit=w(other_state_credit), eligible_itemizer_credit=w(eligible_itemizer_credit),
        ind_cr_credits=w(ind_cr_credits), schedule2_credits=w(schedule_2_credits), withholding_w2_1099=w(withholding),
        withholding_g2=w(other_withholding), estimated_payments=w(estimated_payments), refundable_credits=w(refundable_credits),
        credited_to_next_year=w(credited_to_next_year), donations=tuple(gifts.get(k, "0") for k in _GIFTS),
        estimated_tax_penalty=w(estimated_tax_penalty), late_penalty=w(late_penalty), interest=w(interest),
        part_year_or_nonresident=bool(part_year_or_nonresident), form500uet=form500uet, reviewed=reviewed, **kwargs)
    s3 = result.pop("schedule3", None)
    out = {"8": signed(federal_agi)}
    out.update({k.removeprefix("line"): v for k, v in result.items()})
    if s1:
        out["9"] = s1["14"]
        out.update({"s1-" + k: v for k, v in s1.items()})
    out["24"], out["25"] = nonneg(_P, "line 24", withholding), nonneg(_P, "line 25", other_withholding)
    out["26"], out["27"] = nonneg(_P, "line 26", estimated_payments), nonneg(_P, "line 27", refundable_credits)
    for name, value in (s3 or {}).items():
        line = "s3-" + name.removeprefix("line")
        if isinstance(value, dict):
            out.update({line + column: amount for column, amount in value.items()})
        elif isinstance(value, Decimal):
            out[line] = value
    if s3:
        out["s3-9-digits"] = s3["line9"] * 100               # the form has five digit boxes with the point preprinted
    return out


def compute_ind_cr(*, tax_after_other_credits, home_features="0", home_carryover="0", federal_child_care_credit="0",
                   guard_insurance_premiums="0", guard_carryover="0", caregiving_expenses="0", disaster_assistance="0",
                   disaster_carryover="0", foster_children_before_2021="0", foster_carryover="0",
                   physician_rotations="0", nurse_or_pa_rotations="0", foster_children_first_five_years="0",
                   teacher_credit=False, teacher_carryover="0", reviewed=False):
    """Form IND-CR schedules and the Summary Worksheet (line 13 goes to Form 500 line 20)."""
    require_state_package("GA")
    p = "Georgia IND-CR"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    n = lambda label, v: nonneg(p, label, v)
    k = lambda label, v, top=20: count(p, label, v, top)
    l = {}
    left = n("tax after other credits", tax_after_other_credits)

    def use(available):
        nonlocal left
        used = min(left, available)
        left -= used
        return used
    l["202-1"] = n("202 line 1", federal_child_care_credit)
    l["202-3"] = whole(l["202-1"] * Decimal("0.50"))
    l["204-1"] = n("204 line 1", caregiving_expenses)
    l["204-3"] = whole(l["204-1"] * Decimal("0.10"))
    l["204-5"] = min(l["204-3"], Decimal(150))
    for name, first, later, who in (("a", 500, 1000, physician_rotations), ("b", 375, 750, nurse_or_pa_rotations)):
        turns = k("212 rotations", who, 10)
        l["212-" + name + "1"], l["212-" + name + "2"] = Decimal(min(turns, 3) * first), Decimal(max(0, turns - 3) * later)
        l["212-" + name + "3"] = l["212-" + name + "1"] + l["212-" + name + "2"]
    if physician_rotations not in ("0", 0) and nurse_or_pa_rotations not in ("0", 0) and \
            k("rotations", physician_rotations) + k("rotations", nurse_or_pa_rotations) > 10:
        raise ValueError(f"{p} 212 allows at most ten rotations in a year.")
    l["213-1"] = Decimal(6000 * k("213 line 1", foster_children_first_five_years))
    l["213-3"] = l["213-1"]                                  # line 2 (after five years) cannot apply before 2026
    l["202-4"], l["204-6"] = use(l["202-3"]), use(l["204-5"])
    l["212-c1"], l["213-4"] = use(l["212-a3"] + l["212-b3"]), use(l["213-3"])
    l["201-1"], l["201-2"] = n("201 line 1", home_carryover), n("201 line 2", home_features)
    if l["201-2"] > 500:
        raise ValueError(f"{p} 201 line 2 cannot exceed $500 a residence.")
    l["201-3"] = use(l["201-1"] + l["201-2"])
    l["201-4"] = l["201-1"] + l["201-2"] - l["201-3"]
    l["203-1"], l["203-2"] = n("203 line 1", guard_carryover), n("203 line 2", guard_insurance_premiums)
    l["203-3"] = use(l["203-1"] + l["203-2"])
    l["203-4"] = l["203-1"] + l["203-2"] - l["203-3"]
    l["206-1"], l["206-3"] = n("206 line 1", disaster_carryover), n("206 line 3", disaster_assistance)
    l["206-5"] = min(l["206-3"], Decimal(500))
    l["206-6"] = use(l["206-1"] + l["206-5"])
    l["206-7"] = l["206-1"] + l["206-5"] - l["206-6"]
    l["208-1"] = n("208 line 1", foster_carryover)
    l["208-2"] = Decimal(2000 * k("208 line 2", foster_children_before_2021))
    l["208-3"] = use(l["208-1"] + l["208-2"])
    l["208-4"] = l["208-1"] + l["208-2"] - l["208-3"]
    l["214-1"], l["214-2"] = n("214 line 1", teacher_carryover), Decimal(3000 if teacher_credit else 0)
    l["214-3"] = l["214-1"] + l["214-2"]
    l["214-4"] = use(l["214-3"])
    l["214-5"] = l["214-3"] - l["214-4"]
    for line, source in (("1", "201-3"), ("2", "202-4"), ("3", "203-3"), ("4", "204-6"), ("6", "206-6"),
                         ("8", "208-3"), ("10", "212-c1"), ("11", "213-4"), ("12", "214-4")):
        l[line] = l[source]
    l["13"] = sum((l[i] for i in ("1", "2", "3", "4", "6", "8", "10", "11", "12")), ZERO)
    return l
