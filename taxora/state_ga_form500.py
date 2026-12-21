"""Georgia 2025 Form 500 Individual Income Tax Return, full-year residents: lines 7c-31.

Sources (pinned): 2025 IT-511 Individual Income Tax Instruction Booklet (`it511.pdf`, SHA-256 in data/ga-2025-sources-sha256.json), pages 15-19
(line instructions), 17 (Low Income Credit paragraph) and 35 (Low Income Credit Worksheet table, read from the rendered page).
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
  $6,000-$7,999 $20, $8,000-$9,999 $14, $10,000-$14,999 $8, $15,000-$19,999 $5; line 17c = line 4 x credit.
  Eligible itemizer credit (line 19): up to $300 per taxpayer, only when itemizing, and not above line 16.
Refused (ValueError): part-year residents and nonresidents (Schedule 3 prorating); itemizing with line 12b above line 12a; a married-filing-separate
spouse who itemizes when this return takes the standard deduction; credits above line 16; line 31 above line 30; negative amounts; an unreviewed input.
Entered, not computed: federal AGI (8), Schedule 1 net adjustment (9: enter it directly, or give the reviewed Schedule 1 inputs as `schedule1_inputs` and line 9 is computed from Schedule 1 line 14), itemized deductions and the line 12b adjustment, NOL carryforwards, the other-state
credit (18: enter it directly, or give the reviewed page 34 worksheet inputs as `other_state_credit_inputs` and line 18 is computed here), IND-CR credits (20),
Schedule 2 credits (21), withholding (24-25), estimates (26), refundable credits (27).
Not built: Schedule 3, Form 500 UET penalty calculation (line 42 is a reviewed entry).
Rounding: line 16 is rounded as printed. The pinned text does not state rounding for other lines, so amounts are kept to the cent.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.state_ga_other_state_credit import full_year_credit
from taxora.state_ga_schedule1 import compute_schedule1
from taxora.release_scope import require_state_package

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
        raise ValueError(f"Georgia Form 500 {label} cannot be negative.")
    return m


def _donation(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0 or m != m.to_integral_value():
        raise ValueError(f"Georgia Form 500 {label} must be a whole dollar amount, zero or at least $1.")
    return m


def _count(label, v):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise ValueError(f"Georgia Form 500 {label} must be a non-negative whole number.")
    return v


def low_income_credit(federal_agi, exemptions, age_65_count, claimed_as_dependent=False, inmate=False):
    require_state_package("GA")
    agi = _a("line 8", federal_agi, signed=True)
    if claimed_as_dependent or inmate or agi >= Decimal("20000"):
        return {"line17a": ZERO, "line17b": ZERO, "line17c": ZERO}
    ex = _count("exemptions", exemptions)
    if age_65_count not in (0, 1, 2):
        raise ValueError("Georgia Form 500 low income credit age count must be 0, 1 or 2.")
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
            reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise ValueError("Georgia Form 500 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Georgia Form 500 part-year and nonresident returns need Schedule 3; not supported.")
    if status not in STANDARD:
        raise ValueError("Georgia Form 500 status must be single, mfj, mfs, hoh or qss.")
    l8 = _a("line 8", federal_agi, signed=True)
    if schedule1_inputs is not None:
        if _a("line 9", schedule1_net_adjustment, signed=True) != 0:
            raise ValueError("Georgia Form 500 line 9: give schedule1_net_adjustment or schedule1_inputs, not both.")
        l9 = _a("line 9", compute_schedule1(**schedule1_inputs)["line14"], signed=True)
    else:
        l9 = _a("line 9", schedule1_net_adjustment, signed=True)
    l10 = l8 + l9
    l7a, l7b = _count("line 7a", qualified_dependents), _count("line 7b", unborn_dependents)
    l7c = l7a + l7b
    itemizing = itemized_deductions_12a is not None
    out = {"line7c": l7c, "line10": l10}
    if itemizing:
        l12a, l12b = _a("line 12a", itemized_deductions_12a), _a("line 12b", itemized_adjustment_12b)
        if l12b > l12a:
            raise ValueError("Georgia Form 500 line 12b cannot exceed line 12a.")
        deduction = l12a - l12b
        out.update({"line12a": l12a, "line12b": l12b, "line12c": deduction})
    else:
        if status == "mfs" and spouse_itemizes:
            raise ValueError("Georgia Form 500: a married-filing-separately spouse who itemizes requires itemizing here too.")
        deduction = STANDARD[status]
        out["line11"] = deduction
    l13 = l10 - deduction
    out["line13"] = l13
    l14 = DEPENDENT_EXEMPTION * l7c
    l15a = max(ZERO, l13 - l14)
    old, new = _a("pre-2018 NOL", nol_before_2018), _a("2018-and-later NOL", nol_2018_and_later)
    n4 = min(old, l15a)
    n5 = min(new, (l15a * NOL_LIMIT).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), l15a - n4)
    l15b = n4 + n5
    l15c = l15a - l15b
    l16 = (l15c * RATE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    out.update({"line14": l14, "line15a": l15a, "line15b": l15b, "line15c": l15c, "line16": l16})
    ex = low_income_exemptions if low_income_exemptions is not None else 1
    lic = low_income_credit(l8, ex, age_65_count, claimed_as_dependent, inmate)
    out.update(lic)
    if other_state_credit_inputs is not None:
        if _a("line 18", other_state_credit) != 0:
            raise ValueError("Georgia Form 500 line 18: give other_state_credit or other_state_credit_inputs, not both.")
        l18 = _a("line 18", full_year_credit(**other_state_credit_inputs)["form500_line18"])
    else:
        l18 = _a("line 18", other_state_credit)
    l19 = _a("line 19", eligible_itemizer_credit)
    if l19 > 0:
        taxpayers = 2 if status == "mfj" else 1
        if not itemizing:
            raise ValueError("Georgia Form 500 line 19 requires itemized deductions.")
        if l19 > ITEMIZER_CAP * taxpayers:
            raise ValueError("Georgia Form 500 line 19 cannot exceed $300 per taxpayer.")
    l20, l21 = _a("line 20", ind_cr_credits), _a("line 21", schedule2_credits)
    l22 = lic["line17c"] + l18 + l19 + l20 + l21
    if l22 > l16:
        raise ValueError("Georgia Form 500 total credits (line 22) cannot exceed line 16.")
    l23 = l16 - l22
    l24, l25 = _a("line 24", withholding_w2_1099), _a("line 25", withholding_g2)
    l26, l27 = _a("line 26", estimated_payments), _a("line 27", refundable_credits)
    l28 = l24 + l25 + l26 + l27
    l29 = max(ZERO, l23 - l28)
    l30 = max(ZERO, l28 - l23)
    l31 = _a("line 31", credited_to_next_year)
    if l31 > l30:
        raise ValueError("Georgia Form 500 line 31 cannot exceed line 30.")
    out.update({"line18": l18, "line19": l19, "line20": l20, "line21": l21, "line22": l22, "line23": l23, "line28": l28,
                "line29": l29, "line30": l30, "line31": l31})
    if len(donations) != 10:
        raise ValueError("Georgia Form 500 lines 32 through 41 need ten donation amounts.")
    don = tuple(_donation(f"line {32 + i}", v) for i, v in enumerate(donations))
    l42, l43, l44 = _a("line 42", estimated_tax_penalty), _a("line 43", late_penalty), _a("line 44", interest)
    extras = sum(don, ZERO) + l42 + l43 + l44
    if l30 > 0:
        if l31 + extras > l30:
            raise ValueError("Georgia Form 500 lines 31 through 44 cannot exceed the line 30 overpayment.")
        l45, l46 = ZERO, l30 - l31 - extras
    else:
        l45, l46 = l29 + extras, ZERO
    for i, value in enumerate(don):
        out[f"line{32 + i}"] = value
    out.update({"line42": l42, "line43": l43, "line44": l44, "line45": l45, "line46": l46})
    return out
