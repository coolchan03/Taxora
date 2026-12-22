"""Nebraska 2025 Form 1040N (full-year resident): lines 4-63.

Sources (pinned in data/ne-2025-sources-sha256.json): f_1040N.pdf, f_Individual_Income_Tax_Booklet.pdf and
2025_Tax_Calculation_Schedule.pdf (8-460-2025).
  4 = personal exemptions; 6 = standard deduction chart by filing status and line 2a boxes (booklet "Line 6"), the
  smaller of it and federal line 12e when the taxpayer can be claimed; 9 = 7 - 8; 10 = larger of 6, 9;
  14 = 5 - 10 + 12 - 13, not below zero; 15 = Tax Calculation Schedule (2.46/3.51/5.01/5.20%); 16 = 29.6% of the
  federal lump-sum and early distribution tax; 17 = 15 + 16; 18 = $171 x line 4; 35 = 17 - 34, not below zero, and
  when lines 12 - 13 are under $5,000 not above the federal tax before credits (1040 line 16 + Schedule 2 lines 2
  and 8, booklet line 35 worksheet); 44 = 10% of the federal EIC; 53 = 36..52; 55 = 53 - 54; 57 = 35 + 56;
  59/60 = difference of 55 and 57 + 58; 63 = 60 - 61 - 62. Rounding: 50 cents and over rounds up.
Refused: unreviewed input, part-year/nonresident (Schedule III), unknown status, negative amounts other than lines
5 and 11, line 23 with AGI of $29,000 or less, line 42 with AGI above $29,000, lines 61 + 62 above line 60.
Entered, not computed: lines 7, 8, 12, 13 (Schedule I), the federal tax for line 35, 19-33, 36-43, 45-52, 54, 56,
58 (use tax). Not built: Schedules I, II, III and the credit forms.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Nebraska Form 1040N"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_STANDARD = {"single": (8600, 10600, 12600), "mfj": (17200, 18850, 20500, 22150, 23800),
             "widowed": (17200, 18850, 20500), "mfs": (8600, 10250, 11900, 13550, 15200),
             "hoh": (12600, 14600, 16600)}
_SINGLE = ((0, "0", "0.0246"), (4030, "99.14", "0.0351"), (24120, "804.30", "0.0501"), (38870, "1543.28", "0.052"))
_SCHEDULE = {"single": _SINGLE, "mfs": _SINGLE,
             "mfj": ((0, "0", "0.0246"), (8040, "197.78", "0.0351"), (48250, "1609.15", "0.0501"),
                     (77730, "3086.10", "0.052")),
             "hoh": ((0, "0", "0.0246"), (7510, "184.75", "0.0351"), (38590, "1275.66", "0.0501"),
                     (57630, "2229.56", "0.052"))}
_SCHEDULE["widowed"] = _SCHEDULE["mfj"]


def standard_deduction(*, filing_status, boxes=0, claimed_as_dependent=False, federal_deduction="0"):
    require_state_package("NE")
    status(_P, filing_status, STATUSES)
    chart = _STANDARD[filing_status]
    d = Decimal(chart[count(_P, "line 2a boxes", boxes, len(chart) - 1)])
    if claimed_as_dependent:
        d = min(d, nonneg(_P, "federal line 12e", federal_deduction))
    return d


def tax_calculation(*, filing_status, taxable_income):
    require_state_package("NE")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 14", taxable_income)
    for over, base, rate in reversed(_SCHEDULE[filing_status]):
        if t > over:
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


def compute_1040n(*, filing_status, federal_agi, exemptions, boxes=0, claimed_as_dependent=False,
                  federal_deduction="0", itemized="0", state_income_taxes="0", increases="0", decreases="0",
                  lump_sum_and_early_tax="0", other_state_credit="0", elderly_credit="0", other_credits="0",
                  child_care_nonrefundable="0", federal_tax_before_credits=None, w2_withholding="0",
                  other_withholding="0", k1n_withholding="0", ptet_credit="0", estimated_payments="0",
                  refundable_3800n="0", child_care_refundable="0", farmer_credit="0", federal_eic="0",
                  other_refundable="0", amended_paid="0", amended_overpaid="0", penalty="0", use_tax="0",
                  apply_to_estimates="0", wildlife_donation="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("NE")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"4": Decimal(count(_P, "line 4 exemptions", exemptions)), "5": signed(federal_agi)}
    l["6"] = standard_deduction(filing_status=filing_status, boxes=boxes, claimed_as_dependent=claimed_as_dependent,
                                federal_deduction=federal_deduction)
    l["7"], l["8"] = n("7", itemized), n("8", state_income_taxes)
    l["9"] = max(ZERO, l["7"] - l["8"])
    l["10"] = max(l["6"], l["9"])
    l["11"] = l["5"] - l["10"]
    l["12"], l["13"] = n("12", increases), n("13", decreases)
    l["14"] = max(ZERO, l["11"] + l["12"] - l["13"])
    l["15"] = tax_calculation(filing_status=filing_status, taxable_income=str(l["14"]))
    l["16"] = whole(n("16c", lump_sum_and_early_tax) * Decimal("0.296"))
    l["17"] = l["15"] + l["16"]
    l["18"] = Decimal(171) * l["4"]
    l["19"], l["20"] = n("19", other_state_credit), n("20", elderly_credit)
    l["21-22,24-33"] = n("21-33", other_credits)
    l["23"] = n("23", child_care_nonrefundable)
    l["42"] = n("42", child_care_refundable)
    if l["23"] and l["5"] <= 29000:
        raise ValueError(f"{_P} line 23 is only for federal AGI above $29,000.")
    if l["42"] and l["5"] > 29000:
        raise ValueError(f"{_P} line 42 is only for federal AGI of $29,000 or less.")
    l["34"] = l["18"] + l["19"] + l["20"] + l["21-22,24-33"] + l["23"]
    l["35"] = max(ZERO, l["17"] - l["34"])
    l["federal_tax_limit_used"] = False
    if l["35"] and l["12"] - l["13"] < 5000:
        if federal_tax_before_credits is None:
            raise ValueError(f"{_P} line 35 needs the federal tax before credits.")
        limit = n("35 federal tax", federal_tax_before_credits)
        if limit < l["35"]:
            l["35"], l["federal_tax_limit_used"] = limit, True
    for line, value in (("36", w2_withholding), ("37", other_withholding), ("38", k1n_withholding),
                        ("39", ptet_credit), ("40", estimated_payments), ("41", refundable_3800n),
                        ("43", farmer_credit), ("45-51", other_refundable), ("52", amended_paid),
                        ("54", amended_overpaid), ("56", penalty), ("58", use_tax)):
        l[line] = n(line, value)
    l["44"] = whole(n("44 federal EIC", federal_eic) * Decimal("0.10"))
    l["53"] = sum((l[k] for k in ("36", "37", "38", "39", "40", "41", "42", "43", "44", "45-51", "52")), ZERO)
    l["55"] = l["53"] - l["54"]
    l["57"] = l["35"] + l["56"]
    owed = l["57"] + l["58"]
    l["59"], l["60"] = max(ZERO, owed - l["55"]), max(ZERO, l["55"] - owed)
    l["61"], l["62"] = n("61", apply_to_estimates), n("62", wildlife_donation)
    if l["61"] + l["62"] > l["60"]:
        raise ValueError(f"{_P} lines 61 and 62 cannot exceed the line 60 overpayment.")
    l["63"] = l["60"] - l["61"] - l["62"]
    return l
