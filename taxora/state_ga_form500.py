"""Georgia 2025 Form 500 Individual Income Tax Return, full-year residents and (with Schedule 3) part-year/nonresidents: lines 7c-31.

Sources (pinned): 2025 IT-511 Individual Income Tax Instruction Booklet (`it511.pdf`, SHA-256 in data/ga-2025-sources-sha256.json), pages 15-19
(line instructions), 16 (line 9 note: part-year residents and nonresidents skip lines 9-14), 17 (Low Income Credit paragraph and line 15a
instructions), 18 (lines 18-19), 26-28 (Schedule 3, Part-Year and Nonresidents, with the page 27 worked example), 34 (other state(s) tax credit
worksheet, full-year and part-year sections) and 35 (Low Income Credit Worksheet table, read from the rendered page).
  rate 5.19% (line 16, rounded to the nearest dollar, half up); standard deduction (line 11) $24,000 married filing jointly, $12,000 otherwise;
  dependent exemption (line 14) $4,000 x line 7c, where 7c = qualified dependents (7a) + unborn dependents (7b);
  line 10 = line 8 + line 9; line 13 = line 10 - line 11 (or line 12c = 12a - 12b when itemizing); line 15a = 13 - 14 (not below zero);
  line 15b Georgia NOL: pre-2018 carryforwards up to line 15a, plus 2018-and-later carryforwards limited to 80% of line 15a, with the total not above
  line 15a; line 15c = 15a - 15b; line 22 = lines 17 through 21 and may not exceed line 16; line 23 = line 16 - line 22; line 28 = lines 24-27;
  line 29 = line 23 - line 28 when positive; line 30 = line 28 - line 23 when positive; line 31 is the part of line 30 credited to next year;
  lines 32-41 are ten charity donations (whole dollars, each zero or at least $1); line 42 estimated tax penalty (Form 500 UET), line 43 late
  payment/filing penalty, line 44 interest; line 45 = line 29 + lines 32 through 44 (amount due); line 46 = line 30 - lines 31 through 44
  (refund), refused when lines 31 through 44 exceed the line 30 overpayment.
  Low Income Credit (line 17): federal AGI under $20,000, not claimed as a dependent, not an inmate; line 4 = exemptions (self, spouse, natural or
  adopted children; no unborn) + 1 if one spouse is 65 or older (2 if both are); credit per exemption by federal AGI: under $6,000 $26,
  $6,000-$7,999 $20, $8,000-$9,999 $14, $10,000-$14,999 $8, $15,000-$19,999 $5; line 17c = line 4 x credit.  Part-year residents may claim the
  credit only if they were residents at the end of the tax year (page 17), so part-year/nonresident returns must pass `resident_at_year_end`;
  False gives no credit, None refuses a return that would otherwise get one.
  Eligible itemizer credit (line 19): up to $300 per taxpayer, only when itemizing, and not above line 16.  In part-year/nonresident mode the
  return also needs `georgia_resident_183_days_or_last_day=True` (page 18: a part-year resident who itemized and lived in Georgia 183 days or
  longer, or lived in Georgia on the last day of the year).
  Part-year residents and nonresidents (`part_year_or_nonresident=True`): Form 500 lines 9-14 are skipped (page 16).  Give `schedule3_inputs`
  (the `lines`, `itemizing` and line 10 keys of `taxora.state_ga_schedule3.compute_schedule3`; status, dependents and reviewed come from this
  call).  Line 15a is Schedule 3 line 14 (not below zero), then lines 15b-31 follow the full-year rules.  The other-state credit worksheet
  (`other_state_credit_inputs`) uses the page 34 part-year section (`part_year_credit`) and must agree with Schedule 3 lines 8 and 13.
Refused (ValueError): a part-year or nonresident return without Schedule 3 inputs; Schedule 1 or Form 500 lines 12a-12b inputs on a part-year or
nonresident return; itemizing with line 12b above line 12a; a married-filing-separate spouse who itemizes when this return takes the standard
deduction; credits above line 16; line 31 above line 30; negative amounts; an unreviewed input.
Entered, not computed: federal AGI (8), Schedule 1 net adjustment (9: enter it directly, or give the reviewed Schedule 1 inputs as `schedule1_inputs` and line 9 is computed from Schedule 1 line 14), itemized deductions and the line 12b adjustment, NOL carryforwards, the other-state
credit (18: enter it directly, or give the reviewed page 34 worksheet inputs as `other_state_credit_inputs` and line 18 is computed here), IND-CR credits (20),
Schedule 2 credits (21), withholding (24-25), estimates (26), refundable credits (27).
Not built: Form 500 UET penalty calculation (line 42 is a reviewed entry).
Rounding: line 16 is rounded as printed, and Schedule 3 line 13 is rounded to the whole dollar as the page 27 example shows.  The pinned text does
not state rounding for the other lines, so amounts are kept to the cent.
"""
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from taxora.money import money
from taxora.state_ga_other_state_credit import full_year_credit, part_year_credit
from taxora.state_ga_schedule1 import compute_schedule1
from taxora.state_ga_schedule3 import compute_schedule3
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATE = Decimal("0.0519")
STANDARD = {"mfj": Decimal("24000"), "single": Decimal("12000"), "mfs": Decimal("12000"), "hoh": Decimal("12000"),
            "qss": Decimal("12000")}
DEPENDENT_EXEMPTION = Decimal("4000")
NOL_LIMIT = Decimal("0.80")
LOW_INCOME_TABLE = ((Decimal("6000"), Decimal("26")), (Decimal("8000"), Decimal("20")), (Decimal("10000"), Decimal("14")),
                    (Decimal("15000"), Decimal("8")), (Decimal("20000"), Decimal("5")))
ITEMIZER_CAP = Decimal("300")


def _a(label, v, signed=False):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 and not signed:
        raise refuse('State GA Form500', 'n/a', f"Georgia Form 500 {label} cannot be negative.", f"Georgia Form 500 {label} cannot be negative.")
    return m


def _donation(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 or m != m.to_integral_value():
        raise refuse('State GA Form500', 'n/a', f"Georgia Form 500 {label} must be a whole dollar amount, zero or at least $1.", f"Georgia Form 500 {label} must be a whole dollar amount, zero or at least $1.")
    return m


def _count(label, v):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise refuse('State GA Form500', 'n/a', f"Georgia Form 500 {label} must be a non-negative whole number.", f"Georgia Form 500 {label} must be a non-negative whole number.")
    return v


def low_income_credit(federal_agi, exemptions, age_65_count, claimed_as_dependent=False, inmate=False):
    require_state_package("GA")
    agi = _a("line 8", federal_agi, signed=True)
    if claimed_as_dependent or inmate or agi >= Decimal("20000"):
        return {"line17a": ZERO, "line17b": ZERO, "line17c": ZERO}
    ex = _count("exemptions", exemptions)
    if age_65_count not in (0, 1, 2):
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 low income credit age count must be 0, 1 or 2.", "Georgia Form 500 low income credit age count must be 0, 1 or 2.")
    l4 = ex + (1 if age_65_count == 1 else 2 if age_65_count == 2 else 0)
    l5 = next(credit for limit, credit in LOW_INCOME_TABLE if agi < limit) if agi >= 0 else LOW_INCOME_TABLE[0][1]
    return {"line17a": Decimal(l4), "line17b": l5, "line17c": Decimal(l4) * l5}


def form500(*, status, federal_agi, schedule1_net_adjustment="0", schedule1_inputs=None, qualified_dependents=0, unborn_dependents=0,
            itemized_deductions_12a=None, itemized_adjustment_12b="0", spouse_itemizes=False,
            nol_before_2018="0", nol_2018_and_later="0", low_income_exemptions=None, age_65_count=0,
            claimed_as_dependent=False, inmate=False, other_state_credit="0", other_state_credit_inputs=None,
            eligible_itemizer_credit="0",
            ind_cr_credits="0", schedule2_credits="0", withholding_w2_1099="0", withholding_g2="0",
            estimated_payments="0", refundable_credits="0", credited_to_next_year="0", donations=("0",) * 10,
            estimated_tax_penalty="0", late_penalty="0", interest="0", part_year_or_nonresident=False,
            schedule3_inputs=None, resident_at_year_end=None, georgia_resident_183_days_or_last_day=None,
            reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 input must be reviewed.", "Georgia Form 500 input must be reviewed.")
    if type(part_year_or_nonresident) is not bool:
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 part_year_or_nonresident must be true or false.", "Georgia Form 500 part_year_or_nonresident must be true or false.")
    if resident_at_year_end is not None and type(resident_at_year_end) is not bool:
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 resident_at_year_end must be true, false or left out.", "Georgia Form 500 resident_at_year_end must be true, false or left out.")
    if georgia_resident_183_days_or_last_day is not None and type(georgia_resident_183_days_or_last_day) is not bool:
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 georgia_resident_183_days_or_last_day must be true, false or left out.", "Georgia Form 500 georgia_resident_183_days_or_last_day must be true, false or left out.")
    if not part_year_or_nonresident:
        if schedule3_inputs is not None:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500 schedule3_inputs needs part_year_or_nonresident=True.", "Georgia Form 500 schedule3_inputs needs part_year_or_nonresident=True.")
        if resident_at_year_end is not None:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500 resident_at_year_end applies only to part-year or nonresident returns.", "Georgia Form 500 resident_at_year_end applies only to part-year or nonresident returns.")
        if georgia_resident_183_days_or_last_day is not None:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500 georgia_resident_183_days_or_last_day applies only to part-year or "
                             "nonresident returns.", "Georgia Form 500 georgia_resident_183_days_or_last_day applies only to part-year or "
                             "nonresident returns.")
    if status not in STANDARD:
        raise refuse('State GA Form500', 'n/a', "Georgia Form 500 status must be single, mfj, mfs, hoh or qss.", "Georgia Form 500 status must be single, mfj, mfs, hoh or qss.")
    l8 = _a("line 8", federal_agi, signed=True)
    l7a, l7b = _count("line 7a", qualified_dependents), _count("line 7b", unborn_dependents)
    l7c = l7a + l7b
    s3 = None
    if part_year_or_nonresident:
        # Page 16: part-year residents and nonresidents skip lines 9-14 and follow Schedule 3.
        if schedule3_inputs is None:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500 part-year and nonresident returns need Schedule 3 inputs "
                             "(schedule3_inputs).", "Georgia Form 500 part-year and nonresident returns need Schedule 3 inputs "
                             "(schedule3_inputs).")
        if type(schedule3_inputs) is not dict:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500 schedule3_inputs must be a dictionary.", "Georgia Form 500 schedule3_inputs must be a dictionary.")
        if set(schedule3_inputs) & {"status", "dependents", "reviewed"}:
            raise refuse('State GA Form500', 'n/a', "Georgia Form 500: give status, dependents and reviewed through Form 500, not inside "
                             "schedule3_inputs.", "Georgia Form 500: give status, dependents and reviewed through Form 500, not inside "
                             "schedule3_inputs.")
        unknown = sorted(set(schedule3_inputs) - {"lines", "itemizing", "itemized_deductions", "itemized_reduction"})
        if unknown:
            raise refuse('State GA Form500', 'n/a', f"Georgia Form 500 schedule3_inputs has unknown key(s): {', '.join(unknown)}.", f"Georgia Form 500 schedule3_inputs has unknown key(s): {', '.join(unknown)}.")
        if "lines" not in schedule3_inputs:
            raise refuse('State GA Form500', '1', "Georgia Form 500 schedule3_inputs needs lines (Schedule 3 lines 1, 2, 3, 4, 6 and 7).", "Georgia Form 500 schedule3_inputs needs lines (Schedule 3 lines 1, 2, 3, 4, 6 and 7).")
        if schedule1_inputs is not None or _a("line 9", schedule1_net_adjustment, signed=True) != 0:
            raise refuse('State GA Form500', '9', "Georgia Form 500 lines 9-14 are skipped by part-year residents and nonresidents; report "
                             "the adjustments in Schedule 3 line 6 or line 7.", "Georgia Form 500 lines 9-14 are skipped by part-year residents and nonresidents; report "
                             "the adjustments in Schedule 3 line 6 or line 7.")
        if itemized_deductions_12a is not None or _a("line 12b", itemized_adjustment_12b) != 0 or spouse_itemizes:
            raise refuse('State GA Form500', '9', "Georgia Form 500 lines 9-14 are skipped by part-year residents and nonresidents; give "
                             "the standard or itemized deduction in schedule3_inputs.", "Georgia Form 500 lines 9-14 are skipped by part-year residents and nonresidents; give "
                             "the standard or itemized deduction in schedule3_inputs.")
        s3 = compute_schedule3(status=status, dependents=l7c, reviewed=True, **schedule3_inputs)
        itemizing = s3["itemizing"]
        l15a = max(ZERO, s3["line14"])
        out = {"line7c": l7c, "line8": l8, "schedule3": s3, "line15a": l15a}
    else:
        if schedule1_inputs is not None:
            if _a("line 9", schedule1_net_adjustment, signed=True) != 0:
                raise refuse('State GA Form500', '9', "Georgia Form 500 line 9: give schedule1_net_adjustment or schedule1_inputs, not both.", "Georgia Form 500 line 9: give schedule1_net_adjustment or schedule1_inputs, not both.")
            l9 = _a("line 9", compute_schedule1(**schedule1_inputs)["line14"], signed=True)
        else:
            l9 = _a("line 9", schedule1_net_adjustment, signed=True)
        l10 = l8 + l9
        itemizing = itemized_deductions_12a is not None
        out = {"line7c": l7c, "line10": l10}
        if itemizing:
            l12a, l12b = _a("line 12a", itemized_deductions_12a), _a("line 12b", itemized_adjustment_12b)
            if l12b > l12a:
                raise refuse('State GA Form500', '12b', "Georgia Form 500 line 12b cannot exceed line 12a.", "Georgia Form 500 line 12b cannot exceed line 12a.")
            deduction = l12a - l12b
            out.update({"line12a": l12a, "line12b": l12b, "line12c": deduction})
        else:
            if status == "mfs" and spouse_itemizes:
                raise refuse('State GA Form500', 'n/a', "Georgia Form 500: a married-filing-separately spouse who itemizes requires itemizing here too.", "Georgia Form 500: a married-filing-separately spouse who itemizes requires itemizing here too.")
            deduction = STANDARD[status]
            out["line11"] = deduction
        l13 = l10 - deduction
        out["line13"] = l13
        l14 = DEPENDENT_EXEMPTION * l7c
        l15a = max(ZERO, l13 - l14)
        out.update({"line14": l14, "line15a": l15a})
    old, new = _a("pre-2018 NOL", nol_before_2018), _a("2018-and-later NOL", nol_2018_and_later)
    n4 = min(old, l15a)
    n5 = min(new, (l15a * NOL_LIMIT).quantize(Decimal("1"), rounding=ROUND_DOWN), l15a - n4)  # whole dollars, never over 80%
    l15b = n4 + n5
    l15c = l15a - l15b
    l16 = (l15c * RATE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    out.update({"line15b": l15b, "line15c": l15c, "line16": l16})
    ex = low_income_exemptions if low_income_exemptions is not None else 1
    lic = low_income_credit(l8, ex, age_65_count, claimed_as_dependent, inmate)
    if part_year_or_nonresident:
        if resident_at_year_end is False:
            lic = {"line17a": ZERO, "line17b": ZERO, "line17c": ZERO}
        elif resident_at_year_end is None and lic["line17c"] > 0:
            raise refuse('State GA Form500', '17', "Georgia Form 500 line 17: part-year residents may claim the Low Income Credit only if "
                             "they were residents at the end of the tax year. Pass resident_at_year_end=True or False.", "Georgia Form 500 line 17: part-year residents may claim the Low Income Credit only if "
                             "they were residents at the end of the tax year. Pass resident_at_year_end=True or False.")
    out.update(lic)
    if other_state_credit_inputs is not None:
        if _a("line 18", other_state_credit) != 0:
            raise refuse('State GA Form500', '18', "Georgia Form 500 line 18: give other_state_credit or other_state_credit_inputs, not both.", "Georgia Form 500 line 18: give other_state_credit or other_state_credit_inputs, not both.")
        if part_year_or_nonresident:
            if type(other_state_credit_inputs) is not dict:
                raise refuse('State GA Form500', 'n/a', "Georgia Form 500 other_state_credit_inputs must be a dictionary.", "Georgia Form 500 other_state_credit_inputs must be a dictionary.")
            # Page 34 part-year worksheet: line 2 = Schedule 3 line 8 column C; line 4 = Schedule 3 line 13.
            if "georgia_agi" in other_state_credit_inputs and \
                    _a("other state credit line 2", other_state_credit_inputs["georgia_agi"], signed=True) != s3["line8"]["c"]:
                raise refuse('State GA Form500', '2', "Georgia Form 500 other state credit worksheet line 2 must equal Schedule 3 line 8, "
                                 "column C.", "Georgia Form 500 other state credit worksheet line 2 must equal Schedule 3 line 8, "
                                 "column C.")
            if "schedule3_ratio_deduction" in other_state_credit_inputs and \
                    _a("other state credit line 4", other_state_credit_inputs["schedule3_ratio_deduction"]) != s3["line13"]:
                raise refuse('State GA Form500', '4', "Georgia Form 500 other state credit worksheet line 4 must equal Schedule 3 line 13.", "Georgia Form 500 other state credit worksheet line 4 must equal Schedule 3 line 13.")
            l18 = _a("line 18", part_year_credit(**other_state_credit_inputs)["form500_line18"])
        else:
            l18 = _a("line 18", full_year_credit(**other_state_credit_inputs)["form500_line18"])
    else:
        l18 = _a("line 18", other_state_credit)
    l19 = _a("line 19", eligible_itemizer_credit)
    if l19 > 0:
        taxpayers = 2 if status == "mfj" else 1
        if not itemizing:
            raise refuse('State GA Form500', '19', "Georgia Form 500 line 19 requires itemized deductions.", "Georgia Form 500 line 19 requires itemized deductions.")
        if l19 > ITEMIZER_CAP * taxpayers:
            raise refuse('State GA Form500', '19', "Georgia Form 500 line 19 cannot exceed $300 per taxpayer.", "Georgia Form 500 line 19 cannot exceed $300 per taxpayer.")
        if part_year_or_nonresident and georgia_resident_183_days_or_last_day is not True:
            raise refuse('State GA Form500', '19', "Georgia Form 500 line 19: only a part-year resident who itemized and lived in Georgia "
                             "183 days or longer, or lived in Georgia on the last day of the tax year, may claim "
                             "this credit. Pass georgia_resident_183_days_or_last_day=True if that applies.", "Georgia Form 500 line 19: only a part-year resident who itemized and lived in Georgia "
                             "183 days or longer, or lived in Georgia on the last day of the tax year, may claim "
                             "this credit. Pass georgia_resident_183_days_or_last_day=True if that applies.")
    l20, l21 = _a("line 20", ind_cr_credits), _a("line 21", schedule2_credits)
    l22 = lic["line17c"] + l18 + l19 + l20 + l21
    if l22 > l16:
        raise refuse('State GA Form500', '22', "Georgia Form 500 total credits (line 22) cannot exceed line 16.", "Georgia Form 500 total credits (line 22) cannot exceed line 16.")
    l23 = l16 - l22
    l24, l25 = _a("line 24", withholding_w2_1099), _a("line 25", withholding_g2)
    l26, l27 = _a("line 26", estimated_payments), _a("line 27", refundable_credits)
    l28 = l24 + l25 + l26 + l27
    l29 = max(ZERO, l23 - l28)
    l30 = max(ZERO, l28 - l23)
    l31 = _a("line 31", credited_to_next_year)
    if l31 > l30:
        raise refuse('State GA Form500', '31', "Georgia Form 500 line 31 cannot exceed line 30.", "Georgia Form 500 line 31 cannot exceed line 30.")
    out.update({"line18": l18, "line19": l19, "line20": l20, "line21": l21, "line22": l22, "line23": l23, "line28": l28,
                "line29": l29, "line30": l30, "line31": l31})
    if len(donations) != 10:
        raise refuse('State GA Form500', '32', "Georgia Form 500 lines 32 through 41 need ten donation amounts.", "Georgia Form 500 lines 32 through 41 need ten donation amounts.")
    don = tuple(_donation(f"line {32 + i}", v) for i, v in enumerate(donations))
    l42, l43, l44 = _a("line 42", estimated_tax_penalty), _a("line 43", late_penalty), _a("line 44", interest)
    extras = sum(don, ZERO) + l42 + l43 + l44
    if l30 > 0:
        if l31 + extras > l30:
            raise refuse('State GA Form500', '31', "Georgia Form 500 lines 31 through 44 cannot exceed the line 30 overpayment.", "Georgia Form 500 lines 31 through 44 cannot exceed the line 30 overpayment.")
        l45, l46 = ZERO, l30 - l31 - extras
    else:
        l45, l46 = l29 + extras, ZERO
    for i, value in enumerate(don):
        out[f"line{32 + i}"] = value
    out.update({"line42": l42, "line43": l43, "line44": l44, "line45": l45, "line46": l46})
    return out
