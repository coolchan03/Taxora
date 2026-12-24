"""Nebraska 2025 Form 1040N (residents, part-year residents and nonresidents): lines 4-63 with Schedules I, II, III and Form 2441N.

Sources (pinned in data/ne-2025-sources-sha256.json): f_1040N.pdf, f_Individual_Income_Tax_Booklet.pdf and
2025_Tax_Calculation_Schedule.pdf (8-460-2025).
  4 = personal exemptions; 6 = standard deduction chart by filing status and line 2a boxes (booklet "Line 6"), the
  smaller of it and federal line 12e when the taxpayer can be claimed; 9 = 7 - 8; 10 = larger of 6, 9;
  14 = 5 - 10 + 12 - 13, not below zero; 15 = Tax Calculation Schedule (2.46/3.51/5.01/5.20%); 16 = 29.6% of the
  federal lump-sum and early distribution tax; 17 = 15 + 16; 18 = $171 x line 4; 35 = 17 - 34, not below zero, and
  when lines 12 - 13 are under $5,000 not above the federal tax before credits (1040 line 16 + Schedule 2 lines 2
  and 8, booklet line 35 worksheet); 44 = 10% of the federal EIC; 53 = 36..52; 55 = 53 - 54; 57 = 35 + 56;
  59/60 = difference of 55 and 57 + 58; 63 = 60 - 61 - 62. Rounding: 50 cents and over rounds up.
  23 = 25% of the federal child care credit; 58 = 5.5% state use tax + typed local use tax.
Refused: unreviewed input, unknown status, negative amounts other than lines 5 and 11, line 23 with AGI of $29,000 or less, line 42 with
AGI above $29,000, lines 61 + 62 above line 60, credits a nonresident or part-year resident cannot claim, a total and its schedule together.
Entered, not computed: lines 7 and 8, the federal tax for line 35, credit forms (CDN, 3800N, NFC, PTC and certificates), 2210N penalty
(unless Form 2210N is given as form2210n),
local use tax. Not built: amended-return page, NOL worksheet, 4797N, 2210N, PTC.
"""
from decimal import Decimal

from taxora import state_ne_schedules as sch
from taxora._state_lines import ZERO, count, detail, form_lines, nonneg, signed, status, whole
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


CREDITS = form_lines(
    "21 Community development, Form CDN; 22 Form 3800N nonrefundable; 24 Financial institution tax, Form NFC; 25 TANF recipient expenses; "
    "26 Extremely blighted area, 1040N-EB; 27 Employing convicted felons; 28 School readiness, providers; 29 Child care contributors; "
    "30 Opportunity scholarships; 31 CHIEF credit; 32 Family caregiver, Form 3165; 33 Pregnancy help contributors")
REFUNDABLE = form_lines(
    "45 Community college property tax, Form PTC; 46 Volunteer emergency responders; 47 Stillborn child; 48 Child care, parent, Form 7203; "
    "49 School readiness, staff; 50 Reverse osmosis system; 51 Direct support professional")
RESIDENCY = ("resident", "part-year", "nonresident")
ENTRY_CHOICES = {"filing_status": STATUSES, "residency": RESIDENCY}
ENTRY_TABLES = {"increases": sch.INCREASES, "decreases": sch.DECREASES, "nebraska_income": sch.NEBRASKA_INCOME, "other_states": sch.OTHER_STATES,
                "other_credits": CREDITS, "other_refundable": REFUNDABLE, "child_care": sch.CARE}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 5: federal AGI", "exemptions": "Line 4: personal exemptions", "boxes": "Line 2a: age 65 or blind boxes checked",
    "claimed_as_dependent": "Line 2b: claimed as a dependent", "federal_deduction": "Line 6: federal standard deduction, if a dependent",
    "itemized": "Line 7: federal itemized deductions", "state_income_taxes": "Line 8: state and local income taxes on Schedule A",
    "increases": "Schedule I Part A: increases", "decreases": "Schedule I Part B: decreases",
    "lump_sum_and_early_tax": "Line 16c: total, if not split", "lump_sum_tax": "Line 16a: federal Form 4972 tax",
    "early_distribution_tax": "Line 16b: federal early distribution tax", "nebraska_income": "Schedule III: Nebraska income",
    "other_states": "Schedule II: tax paid to other states", "other_state_credit": "Line 19, if no Schedule II",
    "elderly_credit": "Line 20: elderly or disabled credit", "other_credits": "Lines 21-33: other nonrefundable credits",
    "child_care_nonrefundable": "Line 23, if not computed", "federal_child_care_credit": "Line 23: federal child care credit (AGI over $29,000)",
    "child_care": "Form 2441N: child care (AGI $29,000 or less)", "qualifying_persons": "Form 2441N: qualifying persons",
    "child_care_refundable": "Line 42, if no Form 2441N", "federal_tax_before_credits": "Line 35: federal tax before credits",
    "w2_withholding": "Line 36: withheld on W-2s", "other_withholding": "Line 37: withheld on 1099s and W-2Gs",
    "k1n_withholding": "Line 38: withheld on K-1Ns", "ptet_credit": "Line 39: PTET credit", "estimated_payments": "Line 40: estimated payments",
    "refundable_3800n": "Line 41: Form 3800N refundable", "farmer_credit": "Line 43: beginning farmer", "federal_eic": "Line 44: federal earned income credit",
    "eic_children": "Line 44: qualifying children", "other_refundable": "Lines 45-51: refundable credits", "amended_paid": "Line 52: paid with original return",
    "amended_overpaid": "Line 54: overpayment on original return", "penalty": "Line 56: 2210N penalty", "use_tax_purchases": "Line 58: purchases without sales tax",
    "use_tax": "Line 58: other use tax, local", "apply_to_estimates": "Line 61: applied to 2026", "wildlife_donation": "Line 62: wildlife donation",
}


def compute_1040n(*, filing_status, federal_agi, exemptions, residency="resident", boxes=0, claimed_as_dependent=False,
                  federal_deduction="0", itemized="0", state_income_taxes="0", increases="0", decreases="0", lump_sum_tax="0",
                  early_distribution_tax="0", lump_sum_and_early_tax="0", nebraska_income=None, other_states=None, other_state_credit="0",
                  elderly_credit="0", other_credits="0", federal_child_care_credit="0", child_care_nonrefundable="0",
                  federal_tax_before_credits=None, w2_withholding="0", other_withholding="0", k1n_withholding="0", ptet_credit="0",
                  estimated_payments="0", refundable_3800n="0", child_care=None, qualifying_persons=0, child_care_refundable="0",
                  farmer_credit="0", federal_eic="0", eic_children=0, other_refundable="0", amended_paid="0", amended_overpaid="0",
                  penalty="0", use_tax_purchases="0", use_tax="0", apply_to_estimates="0", wildlife_donation="0", form2210n=None,
                  reviewed=False):
    require_state_package("NE")
    if not reviewed:
        raise ValueError(f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    status(f"{_P} residency:", residency, RESIDENCY)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    nested, resident = {}, residency == "resident"
    l = {"4": Decimal(count(_P, "line 4 exemptions", exemptions)), "5": signed(federal_agi)}
    l["6"] = standard_deduction(filing_status=filing_status, boxes=boxes, claimed_as_dependent=claimed_as_dependent,
                                federal_deduction=federal_deduction)
    l["7"], l["8"] = n("7", itemized), n("8", state_income_taxes)
    l["9"] = max(ZERO, l["7"] - l["8"])
    l["10"] = max(l["6"], l["9"])
    l["11"] = l["5"] - l["10"]
    credit_lines = {}
    others = detail(_P, "lines 21-33", other_credits, [b.name for b in CREDITS.boxes], credit_lines)
    if isinstance(increases, dict) or isinstance(decreases, dict):
        up, down = (v if isinstance(v, dict) else {} for v in (increases, decreases))
        if not isinstance(increases, dict) and n("12", increases) or not isinstance(decreases, dict) and n("13", decreases):
            raise ValueError(f"{_P} lines 12 and 13: enter both by Schedule I line or both as totals.")
        if credit_lines.get("24") and "4" not in up:            # the NFC credit is added back on Schedule I line 4
            up = {**up, "4": str(credit_lines["24"])}
        nested["schedule_1"] = one = sch.schedule_1(_P, up, down, separate=filing_status == "mfs")
        l["12"], l["13"] = one["13"], one["44"]
    else:
        l["12"], l["13"] = n("12", increases), n("13", decreases)
    l["14"] = max(ZERO, l["11"] + l["12"] - l["13"])
    total_income = l["5"] + l["12"] - l["13"]
    tax = tax_calculation(filing_status=filing_status, taxable_income=str(l["14"]))
    l["16a"], l["16b"] = n("16a", lump_sum_tax), n("16b", early_distribution_tax)
    l["16c"] = l["16a"] + l["16b"]
    if n("16c", lump_sum_and_early_tax):
        if l["16c"]:
            raise ValueError(f"{_P} line 16: enter lines 16a and 16b or the total, not both.")
        l["16c"] = n("16c", lump_sum_and_early_tax)
    l["20"] = n("20", elderly_credit)
    l["23"] = whole(n("23 federal credit", federal_child_care_credit) * Decimal("0.25")) + n("23", child_care_nonrefundable)
    if l["23"] and l["5"] <= 29000:
        raise ValueError(f"{_P} line 23 is only for federal AGI above $29,000.")
    if residency == "nonresident" and (l["20"] or l["23"] or child_care or n("42", child_care_refundable) or n("44 federal EIC", federal_eic)):
        raise ValueError(f"{_P}: a nonresident cannot claim the elderly, child care or earned income credits.")
    if not resident and (other_states or n("19", other_state_credit)):
        raise ValueError(f"{_P} line 19: Schedule II is for full-year residents only.")
    exemption = Decimal(171) * l["4"]
    share = None
    if resident:
        if nebraska_income:
            raise ValueError(f"{_P}: Schedule III is for part-year residents and nonresidents only.")
        l["15"], l["16"], l["18"] = tax, whole(l["16c"] * Decimal("0.296")), exemption
    else:
        if not nebraska_income:
            raise ValueError(f"{_P}: enter the Schedule III Nebraska income.")
        nested["schedule_3"] = three = sch.schedule_3(
            _P, nebraska_income, total_income=total_income, taxable_income=l["14"], tax=tax, exemption_credit=exemption, elderly=str(l["20"]),
            child_care=str(l["23"]), lump_sum_tax=str(l["16c"] - l["16b"]), early_tax=str(l["16b"]), federal_eic=federal_eic, children=eic_children)
        l["15"], l["16"], l["18"], share = three["9"], three["10"], ZERO, three["4"]
        l["20"] = l["23"] = ZERO                                # used on Schedule III lines 6b and 6c
    l["17"] = l["15"] + l["16"]
    l["19"] = n("19", other_state_credit)
    by_state = {}
    for line, columns in (other_states or {}).items():
        for c, v in columns.items():
            by_state.setdefault(c, {})[line] = v
    if by_state and l["19"]:
        raise ValueError(f"{_P} line 19: enter Schedule II or the credit, not both.")
    for i, c in enumerate(sorted(by_state), 1):
        nested["schedule_2" + ("" if i == 1 else f"_{i}")] = two = sch.schedule_2(_P, by_state[c], tax=l["17"], total_income=total_income)
        l["19"] = min(l["17"], l["19"] + two["6"])
    l.update(credit_lines)
    if not credit_lines:
        l["21-22,24-33"] = others
    l["34"] = l["18"] + l["19"] + l["20"] + l["23"] + others
    l["35"] = max(ZERO, l["17"] - l["34"])
    l["federal_tax_limit_used"] = False
    if l["35"] and l["12"] - l["13"] < 5000:
        if federal_tax_before_credits in (None, ""):
            raise ValueError(f"{_P} line 35 needs the federal tax before credits.")
        limit = n("35 federal tax", federal_tax_before_credits)
        if limit < l["35"]:
            l["35"], l["federal_tax_limit_used"] = limit, True
    for line, value in (("36", w2_withholding), ("37", other_withholding), ("38", k1n_withholding), ("39", ptet_credit), ("40", estimated_payments),
                        ("41", refundable_3800n), ("42", child_care_refundable), ("43", farmer_credit), ("52", amended_paid),
                        ("54", amended_overpaid), ("56", penalty), ("91", use_tax_purchases)):
        l[line] = n(line, value)
    if child_care:
        if l["42"]:
            raise ValueError(f"{_P} line 42: enter Form 2441N or the credit, not both.")
        nested["form_2441n"] = care = sch.form_2441n(_P, child_care, federal_agi=l["5"], persons=count(_P, "qualifying persons", qualifying_persons, 20),
                                                     joint=filing_status == "mfj", separate=filing_status == "mfs", share=share)
        l["42"] = care["11"] if resident else care["12"]
    if l["42"] and l["5"] > 29000:
        raise ValueError(f"{_P} line 42 is only for federal AGI of $29,000 or less.")
    l["98"] = n("44 federal EIC", federal_eic)
    l["97"] = Decimal(count(_P, "line 44 qualifying children", eic_children, 20))
    l["44"] = whole(l["98"] * Decimal("0.10")) if resident else nested["schedule_3"]["12"]
    more = {}
    refundable = detail(_P, "lines 45-51", other_refundable, [b.name for b in REFUNDABLE.boxes], more)
    l.update(more or {"45-51": refundable})
    l["53"] = sum((l[str(k)] for k in range(36, 45)), ZERO) + refundable + l["52"]
    l["55"] = l["53"] - l["54"]
    if form2210n is not None:
        from taxora.state_ne_2210n import compute_2210n
        given = {**form2210n}
        if set(given) & {"line1", "line2", "line5"}:
            raise ValueError(f"{_P}: Form 2210N takes its tax, credits and withholding from this Form 1040N.")
        if l["56"]:
            raise ValueError(f"{_P} line 56 cannot be both entered and computed from Form 2210N.")
        nested["form2210n"] = compute_2210n(
            line1=l["35"], line2=l["39"] + sum((l[str(k)] for k in range(41, 45)), ZERO) + refundable,
            line5=l["36"] + l["37"] + l["38"], **given)
        l["56"] = nested["form2210n"]["penalty"]
    l["57"] = l["35"] + l["56"]
    l["92"] = whole(l["91"] * Decimal("0.055"))
    l["58"] = l["92"] + n("58", use_tax)
    owed = l["57"] + l["58"]
    l["59"], l["60"] = max(ZERO, owed - l["55"]), max(ZERO, l["55"] - owed)
    l["61"], l["62"] = n("61", apply_to_estimates), n("62", wildlife_donation)
    if l["61"] + l["62"] > l["60"]:
        raise ValueError(f"{_P} lines 61 and 62 cannot exceed the line 60 overpayment.")
    l["63"] = l["60"] - l["61"] - l["62"]
    return {**{k: v for k, v in l.items() if v or k not in ("16a", "16b", "16c", "91", "92", "97", "98")}, **nested}


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "April 15"), ("b", "June 15"), ("c", "September 15"), ("d", "January 15"))
ENTRY_TABLES = {**ENTRY_TABLES, "form2210n": _record(
    ("prior_year_tax", "2210N line 7: 2024 tax (blank with a short 2024 year)"),
    ("prior_agi_over_limit", "2024 federal AGI over $150,000 ($75,000 married filing separately)", "bool"),
    ("no_2024_liability", "No 2024 Nebraska liability (full year)", "bool"),
    ("first_time_filer", "First-time Nebraska filer", "bool"),
    ("farmer", "Farmer or rancher (two-thirds of gross income)", "bool"),
    ("farmer_paid_by_march_1", "Farmer or rancher who filed and paid by March 1, 2026", "bool"),
    ("balance_paid_by_january_31", "Return filed and balance paid by January 31, 2026", "bool"),
    ("required_installments", "Line 10 from an annualized schedule", _COLS4),
    ("estimated_payments", "Line 11: estimated tax paid for each quarter", _COLS4),
    ("withheld", "Line 11: withholding actually withheld each quarter", _COLS4),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))}
