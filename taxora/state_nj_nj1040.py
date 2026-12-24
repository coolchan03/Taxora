"""New Jersey 2025 Form NJ-1040 (full-year resident): lines 6-80.

Sources (pinned in data/nj-2025-sources-sha256.json): 1040.pdf (2025 NJ-1040) and 1040i.pdf (2025 booklet).
  13 = $1,000 per self/spouse, age 65, blind or disabled box, $6,000 per veteran, $1,500 per dependent, $1,000 per
  college dependent; 27 = 15, 16a, 17-20a, 21-26 (category losses make no entry); 28a = smaller of line 20a and the
  pension table (age 62+/disabled, line 27 up to $150,000); 29 = 27 - 28c; 31 = medical over 2% of line 29 plus MSA
  and self-employed health (Worksheet F); 39 = 29 - 38, not below zero; 41/56 = Worksheet H (deduction up to
  $15,000, $7,500 MFS, when it saves $50, $25 MFS, else a $50/$25 credit); 43 = tax table under $100,000 (middle of
  each $50 row) and rate schedules page 63 from $100,000; no tax when line 29 is at or below $10,000 (single, MFS)
  or $20,000; 58 = 40% of federal EIC, or $260 under the age exception; 64 = Worksheet J; 65 = child tax credit for
  children 5 and under; 28b = Worksheet D or E; 44 = Schedule NJ-COJ and Worksheet I. Whole dollars, 50 cents up.
Part-year residents: months_nj_resident prorates lines 28a and 28b (income up to $100,000), 30, 56, 58, 64 and 65;
  eligibility uses income and taxable income for the whole year. Amounts entered must be for the resident months.
Refused: unreviewed input, nonresident income (NJ-1040NR), unknown status, negative amounts, property taxes together
with a typed line 44 (enter the jurisdictions instead), child credits on MFS, line 69-77 above line 68.
Schedules NJ-BUS-1 and NJ-BUS-2 (lines 18, 21, 22, 23, 35), NJ-DOP (line 19) and NJ-WWC (line 62): see state_nj_schedules.
Entered, not computed: income lines 15-26 when no schedule is filled, the special exclusion, 32-37c, 40a, property-tax eligibility (booklet page
25), 46-48, 51, 52 (unless Form NJ-2210 is given as nj2210), 53c, 55, 57, 59-63. Not built: Schedule NJ-HCC (names and months only).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, detail, form_lines, gate_inputs, nonneg, status, whole
from taxora.entry_state_tables import Box, rows, values
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_nj_schedules import business_schedules, caregiver_credit, dispositions

_P = "New Jersey NJ-1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_A = ((0, "0.014", "0"), (20000, "0.0175", "70"), (35000, "0.035", "682.50"), (40000, "0.05525", "1492.50"),
      (75000, "0.0637", "2126.25"), (500000, "0.0897", "15126.25"), (1000000, "0.1075", "32926.25"))
_B = ((0, "0.014", "0"), (20000, "0.0175", "70"), (50000, "0.0245", "420"), (70000, "0.035", "1154.50"),
      (80000, "0.05525", "2775"), (150000, "0.0637", "4042.50"), (500000, "0.0897", "17042.50"),
      (1000000, "0.1075", "34842.50"))


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("NJ")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 42", taxable_income)
    x = t if t >= 100000 else Decimal(int(t) // 50 * 50 + 25)
    for over, rate, subtract in reversed(_A if filing_status in ("single", "mfs") else _B):
        if x > over:
            return whole(x * Decimal(rate) - Decimal(subtract))
    return ZERO


_MAXIMUM = (100000, 75000, 50000)
_SHARES = (("0.50", "0.375", "0.25"), ("0.25", "0.1875", "0.125"))


def _exclusion_limit(filing_status, year_income, base, months=12):
    """The booklet page 20 and 21 charts: a dollar maximum up to $100,000 of income, then a percentage of `base`."""
    group = 0 if filing_status == "mfj" else 2 if filing_status == "mfs" else 1
    if year_income > 150000:
        return ZERO
    if year_income <= 100000:
        return whole(Decimal(_MAXIMUM[group]) * months / 12)
    return whole(base * Decimal(_SHARES[year_income > 125000][group]))


def pension_exclusion(*, filing_status, total_income, pension_income, months=12, whole_year_income=None):
    """Line 28a for a taxpayer who is 62 or older or disabled."""
    require_state_package("NJ")
    status(_P, filing_status, STATUSES)
    income, pension = nonneg(_P, "line 27", total_income), nonneg(_P, "line 20a", pension_income)
    year = income if whole_year_income is None else nonneg(_P, "whole-year income", whole_year_income)
    return min(pension, _exclusion_limit(filing_status, year, pension, count(_P, "months", months, 12)))


def excess_contributions(*, ui_wf_swf=(), disability=(), family_leave=(), reviewed=False):
    """Lines 59-61 for one person: 2025 employee contributions over $184.02, $380.42 and $545.82 (booklet page 43).

    One amount per employer. Refused with fewer than two employers in a column, or one employer above the maximum."""
    require_state_package("NJ")
    gate_inputs(_P, reviewed, False)
    out = {}
    for line, name, given, top in (("59", "UI/WF/SWF", ui_wf_swf, "184.02"), ("60", "disability", disability, "380.42"),
                                   ("61", "family leave", family_leave, "545.82")):
        amounts = [money(v) for v in given]
        if any(v < 0 or v > Decimal(top) for v in amounts):
            raise ValueError(f"{_P} {name} withheld by one employer must be from 0 to {top}; that employer refunds the rest.")
        out[line] = whole(max(ZERO, sum(amounts, ZERO) - Decimal(top)))
    return out


_GIVEN = tuple(str(i) for i in range(70, 78))
ENTRY_TABLES = {
    "business_schedule": form_lines("1 Net profits from business; 2 Partnership income; 3 S corporation income; 4 Rents, royalties, patents;"
                                    " 5 Loss carryforward from 2024"),
    "property_sales": form_lines("1 Sales of property, net; 2 Capital gain distributions; 3 Other net gains"),
    "caregiver": form_lines("1 Federal disability compensation; 4 Your share of the care, percent"),
    "other_deductions": form_lines("33 Conservation contribution; 34 Health enterprise zone; 35 Alternative business "
                                   "calculation; 36 Organ or bone marrow donation; 37a NJBEST; 37b NJCLASS; 37c Tuition"),
    "other_nonrefundable": form_lines("46 Sheltered workshop; 47 Gold Star counseling; 48 Employer of organ donor"),
    "other_refundable": form_lines("59 Excess UI/WF/SWF; 60 Excess disability insurance; 61 Excess family leave; "
                                   "62 Wounded Warrior caregivers; 63 Pass-through business tax credit"),
    "ui_wf_swf": values("UI/WF/SWF withheld, one employer"), "disability": values("Disability insurance, one employer"),
    "family_leave": values("Family leave insurance, one employer"),
    "donations": form_lines("70 Endangered Wildlife; 71 Children's Trust; 72 Vietnam Veterans' Memorial; 73 Breast "
                            "Cancer Research; 74 U.S.S. New Jersey; 75 Other fund; 76 Other fund; 77 Other fund"),
    "other_jurisdictions": rows(Box("name", "Jurisdiction", "text", True), Box("income", "Line 1: income taxed by both", "text", True),
                                Box("tax_paid", "Line 9a: tax paid to it", "text", True)),
}
from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("A", "April 15"), ("B", "June 15"), ("C", "September 15"), ("D", "January 15"))
_COLS3 = _record(("A", "Through March 31"), ("B", "Through May 31"), ("C", "Through August 31"))
ENTRY_TABLES["nj2210"] = _record(
    ("prior_year_tax", "NJ-2210 line 4b: 2024 tax (NJ-1040 line 50; blank with no 12-month 2024 return)"),
    ("farmer", "Qualified farmer (two-thirds)", "bool"),
    ("estimated_payments", "Line 6: estimated tax paid by each due date (2024 credit in column B)", _COLS4),
    ("withheld", "Line 6: withholding and credits actually paid in each period", _COLS4),
    ("later_payments", "Option 2: payments made after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("exception2_tax", "Exception 2 worksheet line 6"),
    ("exception3_tax", "Exception 3 worksheet line 8", _COLS3),
    ("exception4_tax", "Exception 4 worksheet line 4", _COLS3))

ENTRY_CAPTIONS = {
    "business_schedule": "Schedule NJ-BUS-1 (losses allowed): lines 18, 21, 22, 23 and 35", "property_sales": "Schedule NJ-DOP: line 19",
    "caregiver": "Schedule NJ-WWC: line 62",
    "wages": "Line 15: wages (W-2 box 16)", "interest": "Line 16a: taxable interest", "tax_exempt_interest": "Line 16b: tax-exempt interest",
    "dividends": "Line 17: dividends", "business": "Line 18: business profits", "property_gains": "Line 19: gains on property",
    "pensions": "Line 20a: taxable pensions and IRAs", "excludable_pensions": "Line 20b: excludable pensions",
    "partnership": "Line 21: partnership income", "s_corp": "Line 22: S corporation income", "rents": "Line 23: rents and royalties",
    "gambling": "Line 24: gambling winnings", "alimony_received": "Line 25: alimony received", "other_income": "Line 26: other income",
    "other_deductions": "Lines 33-37c", "property_taxes": "Line 40a: property tax or 18% of rent",
    "other_jurisdictions": "Schedule NJ-COJ: tax paid to other jurisdictions", "other_nonrefundable": "Lines 46-48",
    "use_tax": "Line 51: use tax", "withholding": "Line 55: New Jersey tax withheld", "estimated_payments": "Line 57: estimated payments",
    "other_refundable": "Lines 59-63", "donations": "Lines 70-77: donations", "months_nj_resident": "Months a New Jersey resident",
    "use_unclaimed_exclusion": "Age 62 or older: use the unclaimed exclusion (Worksheet D or E)",
}


def _replaced(lines, typed, computed):
    if any(nonneg(_P, "line " + lines, v) for v in typed):
        raise ValueError(f"{_P} enter the schedule or the amounts of lines {lines}, not both.")
    return [str(v) for v in computed]


def _with_line(table, line, amount):
    """A table of typed lines with one line taken from a schedule."""
    if not isinstance(table, dict) and money(table):
        raise ValueError(f"{_P} enter the lines one by one when a schedule gives line {line}.")
    table = dict(table) if isinstance(table, dict) else {}
    if table.get(line) and money(table[line]):
        raise ValueError(f"{_P} line {line} comes from its schedule; do not enter it.")
    return {**table, line: str(amount)}


def _other_jurisdictions(l, rows_, tax_a, tax_b, deducted):
    """Schedule NJ-COJ lines 1-9 for each jurisdiction; returns the column A and column B credits."""
    a = b = ZERO
    for i, row in enumerate(rows_, 1):
        if not str(row.get("name", "")).strip():
            raise ValueError(f"{_P} Schedule NJ-COJ needs the jurisdiction's name.")
        income, paid = nonneg(_P, "NJ-COJ line 1", row["income"]), nonneg(_P, "NJ-COJ line 9a", row["tax_paid"])
        if not income or income > l["29"]:
            raise ValueError(f"{_P} NJ-COJ line 1 must be more than zero and no more than line 29.")
        share = (income / l["29"]).quantize(Decimal("0.0000001"), rounding=ROUND_HALF_UP)
        l[f"coj{i}-1"], l[f"coj{i}-3"], l[f"coj{i}-box9a"] = income, share * 100, paid
        for col, tax in (("A", tax_a), ("B", tax_b)):
            l[f"coj{i}-8{col}"] = whole(tax * share)
            l[f"coj{i}-9{col}"] = min(l[f"coj{i}-8{col}"], paid)
        columns = {"A": tax_a, "B": tax_b}
        l["schedule_coj" + ("" if i == 1 else f"_{i}")] = part = {"1": income, "2": l["29"], "3": share * 100, "9a": paid}
        for col, deduction in (("A", deducted), ("B", ZERO)):
            if deducted or col == "B":
                part.update({"4" + col: l["39"], "6" + col: max(ZERO, l["39"] - deduction), "7" + col: columns[col],
                             "8" + col: l[f"coj{i}-8{col}"], "9" + col: l[f"coj{i}-9{col}"]})
        if deducted:
            part["5a"], part["5A"] = l["40a"], deducted
        a, b = a + l[f"coj{i}-9A"], b + l[f"coj{i}-9B"]
    return a, b


def compute_nj1040(*, filing_status, wages="0", interest="0", dividends="0", business="0", property_gains="0",
                   pensions="0", partnership="0", s_corp="0", rents="0", gambling="0", alimony_received="0",
                   other_income="0", pension_exclusion_eligible=False, other_retirement_exclusion="0",
                   age_65_count=0, blind_disabled_count=0, veteran_count=0, dependent_children=0,
                   other_dependents=0, college_dependents=0, medical_expenses="0", msa="0", se_health="0",
                   alimony_paid="0", other_deductions="0", property_taxes="0", property_tax_eligible=False,
                   other_state_credit="0", other_nonrefundable="0", use_tax="0", estimate_interest="0",
                   shared_responsibility="0", withholding="0", estimated_payments="0", federal_eic="0",
                   eic_age_exception=False, other_refundable="0", federal_care_credit="0", children_5_or_under=0,
                   apply_to_estimates="0", donations="0", tax_exempt_interest="0", excludable_pensions="0",
                   use_unclaimed_exclusion=False, other_jurisdictions=None, months_nj_resident=12, whole_year_income=None,
                   whole_year_taxable_income=None, whole_year_earned_income=None, business_schedule=None, property_sales=None,
                   caregiver=None, part_year_or_nonresident=False, nj2210=None,
                   reviewed=False):
    require_state_package("NJ")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    months = count(_P, "months a New Jersey resident", months_nj_resident, 12)
    if not months:
        raise ValueError(f"{_P} is for residents; use NJ-1040NR for a year with no month as a resident.")
    if months < 12 and (whole_year_income is None or whole_year_taxable_income is None):
        raise ValueError(f"{_P} part-year return needs income and taxable income for the whole year.")
    prorate = lambda amount: whole(amount * months / 12)
    mfs, joint = filing_status == "mfs", filing_status == "mfj"
    people = 2 if joint else 1
    kids = count(_P, "line 10", dependent_children)
    others = count(_P, "line 11", other_dependents)
    l = {"13": Decimal(1000 * people
                       + 1000 * count(_P, "line 7", age_65_count, people)
                       + 1000 * count(_P, "line 8", blind_disabled_count, people)
                       + 6000 * count(_P, "line 9", veteran_count, people)
                       + 1500 * (kids + others)
                       + 1000 * count(_P, "line 12", college_dependents, kids + others))}
    parts = {}
    if business_schedule:
        x = parts["schedule_bus"] = business_schedules(_P, business_schedule)
        business, partnership, s_corp, rents = _replaced("18, 21, 22 and 23", (business, partnership, s_corp, rents),
                                                         [max(ZERO, x.get(f"x{i}", ZERO)) for i in range(1, 5)])
        other_deductions = _with_line(other_deductions, "35", x.get("w11", ZERO))
    if property_sales:
        parts["schedule_dop"] = d = dispositions(_P, property_sales)
        property_gains, = _replaced("19", (property_gains,), [max(ZERO, d["4"])])
    if caregiver:
        parts["schedule_wwc"] = d = caregiver_credit(_P, caregiver)
        other_refundable = _with_line(other_refundable, "62", d["5"])
    for line, value in (("15", wages), ("16a", interest), ("17", dividends), ("18", business),
                        ("19", property_gains), ("20a", pensions), ("21", partnership), ("22", s_corp),
                        ("23", rents), ("24", gambling), ("25", alimony_received), ("26", other_income)):
        l[line] = n(line, value)
    l["27"] = sum((l[k] for k in ("15", "16a", "17", "18", "19", "20a", "21", "22", "23", "24", "25", "26")), ZERO)
    l["16b"], l["20b"] = n("16b", tax_exempt_interest), n("20b", excludable_pensions)
    year = l["27"] if months == 12 else n("whole-year income", whole_year_income)
    if year < l["27"]:
        raise ValueError(f"{_P} whole-year income cannot be less than line 27.")
    l["28a"] = pension_exclusion(filing_status=filing_status, total_income=str(l["27"]), pension_income=str(l["20a"]),
                                 months=months, whole_year_income=str(year)) if pension_exclusion_eligible else ZERO
    l["28b"] = n("28b", other_retirement_exclusion)
    if use_unclaimed_exclusion:                              # Worksheet D, or E for part-year residents
        earned = l["15"] + l["18"] + l["21"] + l["22"]
        if months < 12:
            if whole_year_earned_income is None:
                raise ValueError(f"{_P} Worksheet E needs wages and business income for the whole year.")
            earned = n("whole-year earned income", whole_year_earned_income)
        if earned <= 3000:
            l["28b"] += max(ZERO, _exclusion_limit(filing_status, year, l["27"], months) - l["28a"])
    l["28c"] = l["28a"] + l["28b"]
    l["29"] = max(ZERO, l["27"] - l["28c"])
    l["30"] = prorate(l["13"])
    l["31"] = max(ZERO, n("31", medical_expenses) - whole(l["29"] * Decimal("0.02"))) + n("31 MSA", msa) \
        + n("31 health insurance", se_health)
    l["32"], l["33-37c"] = n("32", alimony_paid), detail(
        _P, "33-37c", other_deductions, ("33", "34", "35", "36", "37a", "37b", "37c"), l)
    l["38"] = l["30"] + l["31"] + l["32"] + l["33-37c"]
    l["39"] = max(ZERO, l["29"] - l["38"])
    threshold = 10000 if filing_status in ("single", "mfs") else 20000
    under = (l["29"] if months == 12 else year) <= threshold
    l["40a"], typed_credit = n("40a", property_taxes), n("44", other_state_credit)
    if typed_credit and (l["40a"] or other_jurisdictions):
        raise ValueError(f"{_P} enter the other jurisdictions (Schedule NJ-COJ) instead of a line 44 total.")
    l["41"] = l["56"] = ZERO
    tax = lambda amount: ZERO if under else tax_on_taxable_income(filing_status=filing_status,
                                                                  taxable_income=str(amount))
    deduction = min(l["40a"], Decimal(7500 if mfs else 15000)) if property_tax_eligible else ZERO
    credit = prorate(Decimal(25 if mfs else 50))
    with_deduction, without = tax(max(ZERO, l["39"] - deduction)), tax(l["39"])
    credit_a, l["44"] = _other_jurisdictions(l, other_jurisdictions, with_deduction, without, deduction) \
        if other_jurisdictions else (ZERO, min(typed_credit, without))
    if property_tax_eligible and l["40a"] and not under:     # Worksheet H, or Worksheet I with other jurisdictions
        if max(ZERO, without - l["44"]) - max(ZERO, with_deduction - credit_a) >= credit:
            l["41"], l["44"] = deduction, credit_a
        else:
            l["56"] = credit
    elif property_tax_eligible and l["40a"] and (age_65_count or blind_disabled_count):
        l["56"] = credit                                     # not required to file, 65 or older, blind or disabled
    l["42"] = max(ZERO, l["39"] - l["41"])
    l["43"] = tax(l["42"])
    l["45"] = max(ZERO, l["43"] - l["44"])
    l["49"] = detail(_P, "46-48", other_nonrefundable, ("46", "47", "48"), l)
    l["50"] = max(ZERO, l["45"] - l["49"])
    l["51"], l["52"] = n("51", use_tax), n("52", estimate_interest)
    l["53c"] = n("53c", shared_responsibility)
    l["54"] = l["50"] + l["51"] + l["52"] + l["53c"]
    l["55"], l["57"] = n("55", withholding), n("57", estimated_payments)
    eic = n("58 federal EIC", federal_eic)
    if eic and eic_age_exception:
        raise ValueError(f"{_P} line 58 age exception applies only without a federal EIC.")
    l["58"] = prorate(Decimal(260)) if eic_age_exception else whole(eic * months / 12 * Decimal("0.40"))
    l["59-63"] = detail(_P, "59-63", other_refundable, ("59", "60", "61", "62", "63"), l)
    care = n("64 federal credit", federal_care_credit)
    young = count(_P, "line 65 children", children_5_or_under, kids + others)
    if mfs and (care or young or eic_age_exception):
        raise ValueError(f"{_P} these credits on a married separate return are not supported.")
    t = l["42"] if months == 12 else n("whole-year taxable income", whole_year_taxable_income)
    share = next((s for top, s in ((30000, "0.5"), (60000, "0.4"), (90000, "0.3"), (120000, "0.2"), (150000, "0.1"))
                  if t <= top), "0")
    l["64"] = whole(care * Decimal(share) * months / 12)
    each = next((a for top, a in ((30000, 1000), (40000, 800), (50000, 600), (60000, 400), (80000, 200)) if t <= top), 0)
    l["65"], l["65-children"] = prorate(Decimal(each * young)), Decimal(young)
    l["66"] = sum((l[k] for k in ("55", "56", "57", "58", "59-63", "64", "65")), ZERO)
    if nj2210 is not None:
        from taxora.state_nj_2210 import compute_nj2210
        given = {**nj2210}
        if set(given) & {"line1", "line2"}:
            raise ValueError(f"{_P}: Form NJ-2210 takes its tax and withholding from this NJ-1040.")
        if l["52"]:
            raise ValueError(f"{_P} line 52 cannot be both entered and computed from Form NJ-2210.")
        parts["nj2210"] = compute_nj2210(
            line1=l["50"], line2=sum((l[k] for k in ("55", "56", "58", "59-63", "64", "65")), ZERO), **given)
        l["52"] = parts["nj2210"]["penalty"]
        l["54"] = l["50"] + l["51"] + l["52"] + l["53c"]
    l["67"], l["68"] = max(ZERO, l["54"] - l["66"]), max(ZERO, l["66"] - l["54"])
    credit, gifts = n("69", apply_to_estimates), detail(_P, "70-77", donations, _GIVEN, l)
    l["69"] = credit
    l["78"] = credit + gifts
    if (l["68"] or not l["67"]) and l["78"] > l["68"]:
        raise ValueError(f"{_P} line 78 cannot exceed the line 68 overpayment.")
    if l["67"] and credit:
        raise ValueError(f"{_P} line 69 needs an overpayment.")
    l["79"] = l["67"] + l["78"] if l["67"] else ZERO
    l["80"] = l["68"] - l["78"] if l["68"] else ZERO
    l.update(parts)
    return l
