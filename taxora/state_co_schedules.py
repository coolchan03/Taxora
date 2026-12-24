"""Colorado 2025 schedules for the DR 0104: DR 0104AD, DR 0104PN, DR 0104CR and DR 0104AMT.

Sources (pinned in data/co-2025-sources-sha256.json): dr0104AD.pdf, dr0104PN.pdf, dr0104CR.pdf, dr0104AMT.pdf and Book104_2025.pdf (pages 18-22,
line instructions). Whole dollars; percentages to four decimals (xxx.xxxx).
  DR 0104AD 3-6: social security in full at 65, or at 55-64 when federal adjusted gross income is at most $75,000 single / $95,000 joint; otherwise
  up to $20,000. Pension up to $24,000 (65 or older) or $20,000 (55-64) less the social security line. Under 55 only as a survivor, up to $20,000.
  7-8 military retirement to $15,000 under 55. 9 to $100,000. 10 and 11 to $25,400 ($38,100 joint) for each beneficiary. 12 = contributions - $500
  without itemizing.
  DR 0104PN: 21 = Colorado lines 5 to 19; 25 = 21 - 23; 28 = 24 + 26; 29 = 25 + 27; 32 = 28 - 30; 33 = 29 - 31; 34 = 33 / 32; 36 = 35 x 34.
  DR 0104CR: 5 = 50% of the federal earned income credit, 6 = part-year share; 26 = refundable credits to DR 0104 line 31; 34 = lesser of the other
  state's tax and line 28 x (29 / 30); 65 to DR 0104 line 17.
  DR 0104AMT: 6 = 3.47% x (federal alternative minimum income + additions - subtractions), apportioned for part-year residents and nonresidents;
  8 = excess over the normal tax.
Refused: unreviewed input, negative amounts where the form has none, limits exceeded where the entry itself must be corrected (credit used above
credit available, itemizer on line 12, survivor and age tests). More than one other state (Colorado requires those to be filed electronically).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import REQUIRED, sheet, total
from taxora.release_scope import require_state_package

STATUSES = ("single", "mfj", "mfs", "hoh")
_POINT = Decimal("0.0001")


def percent(top, bottom, cap=False):
    """xxx.xxxx percent; not below zero."""
    require_state_package("CO")
    if bottom <= 0:
        return Decimal(100) if top > 0 else ZERO
    value = max(ZERO, (top * 100 / bottom).quantize(_POINT, rounding="ROUND_HALF_UP"))
    return min(Decimal(100), value) if cap else value


def _retirement(l, ss, pension, age, survivor, full_to, agi):
    who = f"Colorado DR 0104AD lines {ss} and {pension}"
    if not l[ss] and not l[pension]:
        return
    if age is None:
        raise ValueError(who + " need the person's age on December 31, 2025.")
    if age < 55 and not survivor:
        raise ValueError(who + ": a person under 55 may subtract only benefits received because of a death.")
    limit = Decimal(24000 if age >= 65 else 20000)
    if age < 65 and not (age >= 55 and full_to and agi <= full_to):
        l[ss] = min(l[ss], Decimal(20000))
    l[pension] = min(l[pension], max(ZERO, limit - l[ss]))


@sheet("CO", "Colorado DR 0104AD", "1 state tax refund; 2 us government interest; 3 taxable social security; 4 taxable pension and annuity; "
       "5 spouse taxable social security; 6 spouse taxable pension and annuity; 7 military retirement; 8 spouse military retirement; "
       "9 agricultural land capital gain; 10 collegeinvest contribution; 11 able contribution; 12 charitable contributions total; 13 reservation income; "
       "14 pera dpsrs; 15 railroad benefit; 16 marijuana and natural medicine business; 17 reacquired residency military; "
       "18 employer home savings contribution; 19 famli benefits; 20 other; 21 carryforward hb21 1002",
       filing_status=REQUIRED, federal_agi="0", age_count=None, spouse_age_count=None, benefits_because_of_a_death=False,
       spouse_benefits_because_of_a_death=False, itemized_on_federal_return=False)
def compute_dr0104ad(l, filing_status, federal_agi, age_count, spouse_age_count, benefits_because_of_a_death, spouse_benefits_because_of_a_death,
                     itemized_on_federal_return):
    """age_count is the age in years on December 31, 2025."""
    require_state_package("CO")
    if filing_status not in STATUSES:
        raise ValueError("Colorado DR 0104AD filing status must be one of " + ", ".join(STATUSES) + ".")
    joint = filing_status == "mfj"
    if not joint and (l["5"] or l["6"] or l["8"]):
        raise ValueError("Colorado DR 0104AD spouse lines 5, 6 and 8 are only for a joint return.")
    agi = Decimal(str(federal_agi or 0))
    age, spouse_age = (int(a) if a not in (None, "") else None for a in (age_count, spouse_age_count))
    full_to = {"single": 75000, "mfj": 95000}.get(filing_status)
    _retirement(l, "3", "4", age, benefits_because_of_a_death, full_to, agi)
    _retirement(l, "5", "6", spouse_age, spouse_benefits_because_of_a_death, full_to, agi)
    for line, years in (("7", age), ("8", spouse_age)):
        if l[line] and (years is None or years >= 55):
            raise ValueError(f"Colorado DR 0104AD line {line} is only for a person under 55.")
        l[line] = min(l[line], Decimal(15000))
    l["9"] = min(l["9"], Decimal(100000))
    for line in ("10", "11"):
        l[line] = min(l[line], Decimal(38100 if joint else 25400))
    if l["12"] and itemized_on_federal_return:
        raise ValueError("Colorado DR 0104AD line 12 is not allowed with federal itemized deductions.")
    l["12t"] = l["12"]
    l["12"] = max(ZERO, l["12"] - 500)
    l["22"] = total(l, *(str(n) for n in range(1, 22)))


@sheet("CO", "Colorado DR 0104PN", "4 federal wages; 5 colorado wages; 6 federal interest and dividends; 7 colorado interest and dividends; "
       "8 federal unemployment or famli; 9 colorado unemployment or famli; 10 federal capital gains; 11 colorado capital gains; "
       "12 federal pensions ira social security; 13 colorado pensions ira social security; 14 federal business and farm; 15 colorado business and farm; "
       "16 federal schedule e; 17 colorado schedule e; 18 federal other income; 19 colorado other income; 20 federal total income; "
       "22 federal adjustments; 23 colorado adjustments; 24 federal agi; 26 additions dr0104 lines 5 to 7 and 9; 27 colorado additions; "
       "30 subtractions dr0104 line 11; 31 colorado subtractions; 35 tax table on dr0104 line 12", signed="10 11 14 15 16 17 18 19 20 24")
def compute_dr0104pn(l):
    require_state_package("CO")
    l["21"] = total(l, *(str(n) for n in range(5, 20, 2)))
    l["25"] = l["21"] - l["23"]
    if l["20"] - l["22"] != l["24"]:
        raise ValueError("Colorado DR 0104PN line 24 must be line 20 less line 22 (federal Form 1040 total income, adjustments and adjusted gross income).")
    l["28"], l["29"] = l["24"] + l["26"], l["25"] + l["27"]
    l["32"], l["33"] = l["28"] - l["30"], l["29"] - l["31"]
    l["34"] = percent(l["33"], l["32"])
    l["36"] = whole(l["35"] * l["34"] / 100)


_REFUNDABLE = ("1 child tax credit dr0104cn; 2 child and dependent care dr0347; 3 earned income; 4 federal earned income credit; "
               "7 business personal property; 8 renewable energy dr1366; 9 itin or under 25 earned income dr0104tn; 10 early childhood educator dr1703; "
               "11 composite or salt parity share; 12 employee owned business; 13 alternative transportation; 14 heat pump dr1322; "
               "15 energy storage assigned dr1307; 16 greenhouse gas avoidance; 17 food accessibility; 18 lawn equipment retailer; 19 film incentive; "
               "20 chips zone dr1370; 21 promise tuition; 22 aircraft unleaded fuel; 23 apprenticeship; 24 disability assistance; 25 care worker dr1217")
_OTHER = {35: "plastic recycling carryforward", 36: "minimum tax credit", 37: "historic property carryforward", 38: "child care center investment",
          39: "employer child care facility", 40: "school to career carryforward", 41: "colorado works carryforward", 42: "child care contribution dr1317",
          43: "long term care insurance", 44: "aircraft manufacturer carryforward", 45: "contaminated land dr0349", 46: "job growth incentive",
          47: "disability funding carryforward", 48: "advanced industry", 49: "chfa housing", 50: "historic structures carryforward",
          51: "historic structures", 53: "rural jump start dr0113", 54: "rural preceptor", 55: "residence visitability",
          56: "employer 529 dr0289", 57: "organ donation leave carryforward", 58: "wildfire mitigation", 59: "enterprise zone contribution",
          60: "energy storage dr1307", 61: "homeless contribution", 63: "employer home purchase"}


@sheet("CO", "Colorado DR 0104CR", _REFUNDABLE + "; 28 dr0104 lines 13 and 14; 29 income from the other state; 30 modified colorado agi; "
       "33 tax liability to the other state; " + "; ".join(f"{n}a available {w}; {n}b used {w}" for n, w in _OTHER.items()),
       part_year_percentage_dr0104pn_line_34=None, colorado_nonresident=False, dr0104cn=None, dr0347=None,
       dr0104tn=None)
def compute_dr0104cr(l, part_year_percentage_dr0104pn_line_34, colorado_nonresident, dr0104cn, dr0347, dr0104tn):
    require_state_package("CO")
    if dr0104tn is not None:
        # Line 9 from Form DR 0104TN (line 18, or line 19 for a part-year resident), state_co_dr0104tn.
        from taxora.state_co_dr0104tn import compute_dr0104tn
        given = dict(dr0104tn)
        if l["9"]:
            raise ValueError("Colorado DR 0104CR line 9 comes from Form DR 0104TN; don't enter it too.")
        if {"part_year_percentage", "reviewed"} & set(given):
            raise ValueError("Colorado DR 0104CR: Form DR 0104TN takes the DR 0104PN percentage from this form.")
        if colorado_nonresident:
            raise ValueError("Colorado DR 0104CR line 9: a full-year nonresident cannot claim the Colorado EITC.")
        tn = compute_dr0104tn(part_year_percentage=part_year_percentage_dr0104pn_line_34, reviewed=True, **given)
        l["dr0104tn"] = tn
        l["9"] = tn["credit"]
    if dr0347 is not None:
        # Line 2 from Form DR 0347 (line 9 or 12, or line 14 for a part-year resident), state_co_dr0347.
        from taxora.state_co_dr0347 import compute_dr0347
        given = dict(dr0347)
        if l["2"]:
            raise ValueError("Colorado DR 0104CR line 2 comes from Form DR 0347; don't enter it too.")
        if {"nonresident", "part_year_percentage", "reviewed"} & set(given):
            raise ValueError("Colorado DR 0104CR: Form DR 0347 takes residency and the DR 0104PN percentage from this form.")
        care = compute_dr0347(nonresident=colorado_nonresident, part_year_percentage=part_year_percentage_dr0104pn_line_34,
                              reviewed=True, **given)
        l["dr0347"] = care
        l["2"] = care["credit"]
    if dr0104cn is not None:
        # Line 1 from Form DR 0104CN (line 11, or line 13 for a part-year resident), state_co_dr0104cn.
        from taxora.state_co_dr0104cn import compute_dr0104cn
        given = dict(dr0104cn)
        if l["1"]:
            raise ValueError("Colorado DR 0104CR line 1 comes from Form DR 0104CN; don't enter it too.")
        if {"nonresident", "part_year_percentage", "reviewed"} & set(given):
            raise ValueError("Colorado DR 0104CR: Form DR 0104CN takes residency and the DR 0104PN percentage from this form.")
        cn = compute_dr0104cn(nonresident=colorado_nonresident, part_year_percentage=part_year_percentage_dr0104pn_line_34,
                              reviewed=True, **given)
        l["dr0104cn"] = cn
        l["1"] = cn.get("13", cn["11"])
    if colorado_nonresident and (l["4"] or l["33"]):
        raise ValueError("Colorado DR 0104CR lines 4 and 33 are not allowed for a full-year nonresident.")
    l["5"] = whole(l["4"] / 2)
    share = part_year_percentage_dr0104pn_line_34
    earned = l["5"]
    if share not in (None, ""):
        share = Decimal(str(share))
        if share < 0:
            raise ValueError("Colorado DR 0104CR part-year percentage cannot be negative.")
        earned = l["6"] = whole(l["5"] * min(share, Decimal(100)) / 100)
    l["26"] = l["1"] + l["2"] + earned + sum((l[str(n)] for n in range(7, 26)), ZERO)
    l["31"] = percent(l["29"], l["30"], cap=True)
    l["32"] = whole(l["28"] * l["31"] / 100)
    l["34"] = min(l["32"], l["33"])
    for n in _OTHER:
        if l[f"{n}b"] > l[f"{n}a"]:
            raise ValueError(f"Colorado DR 0104CR line {n}: credit used cannot exceed credit available.")
    l["64a"] = sum((l[f"{n}a"] for n in _OTHER), ZERO)
    l["65"] = sum((l[f"{n}b"] for n in _OTHER), ZERO) + l["34"]


@sheet("CO", "Colorado DR 0104AMT", "1 federal form 6251 line 6; 2 additions dr0104 lines 3 to 7 and 9; 4 subtractions dr0104ad except line 1; 7 dr0104 line 13; "
       + "; ".join(f"t{n} total {w}; c{n} colorado {w}" for n, w in ((1, "form 6251 line 1"), (2, "itemized adjustments"), (3, "other adjustments"),
                                                                    (4, "tax preference items"), (6, "additions"), (8, "subtractions"))),
       signed="1 t1 c1 t2 c2 t3 c3 t4 c4", part_year_or_nonresident=False)
def compute_dr0104amt(l, part_year_or_nonresident):
    """Lines t and c are the total and Colorado columns of the apportionment worksheet."""
    require_state_package("CO")
    sheet_lines = [c + n for c in "tc" for n in "123468"]
    share = Decimal(100)
    if part_year_or_nonresident:
        for c in "tc":
            l[c + "5"] = total(l, *(c + n for n in "1234"))
            l[c + "7"] = l[c + "5"] + l[c + "6"]
            l[c + "9"] = l[c + "7"] - l[c + "8"]
        share = l["w10"] = l["percent"] = percent(l["c9"], l["t9"])
    else:
        if any(l[k] for k in sheet_lines):
            raise ValueError("Colorado DR 0104AMT worksheet is only for a part-year resident or nonresident.")
        for k in sheet_lines:
            del l[k]
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"] = whole(max(ZERO, l["5"]) * Decimal("0.0347") * share / 100)
    l["8"] = max(ZERO, l["6"] - l["7"])


from taxora.entry_state_tables import record as _record, rows as _rows  # noqa: E402

ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "dr0104cn": _record(
    ("federal_agi", "DR 0104CN line 1: federal AGI (Form 1040 line 11a)"),
    ("joint", "Married filing jointly", "bool"),
    ("children_born_2020_or_later", "Lines 2 and 5: qualifying children born 2020 or later", "count"),
    ("children_born_2009_to_2019", "Line 8: qualifying children born 2009 through 2019", "count")),
    "dr0347": _record(
    ("federal_agi", "DR 0347 line 4: federal AGI"), ("joint", "Married filing jointly", "bool"),
    ("married_filing_separately", "Married filing separately (no credit)", "bool"),
    ("children", "Part II: qualifying persons (up to four)", _rows(("year_of_birth", "Year of birth", "count"), ("expenses", "Expenses paid in 2025"), limit=4)),
    ("earned_income", "Line 2(f): your earned income"), ("spouse_earned_income", "Line 2(g): spouse's earned income"),
    ("federal_2441_line9a", "Line 5: federal Form 2441 line 9a"), ("federal_2441_line11", "Line 8: federal Form 2441 line 11"),
    ("federal_1040_line18", "Line 6: federal Form 1040 line 18")),
    "dr0104tn": _record(
    ("checklist_met", "Eligibility checklist Parts 1-4 all point to the credit", "bool"),
    ("federal_agi", "Line 14: federal AGI"), ("joint", "Married filing jointly", "bool"),
    ("qualifying_children", "Qualifying children (Part 3)", "count"), ("investment_income", "Part 5a: investment income"),
    ("lines", "DR 0104TN lines", _record(("1", "Line 1: Form 1040 line 1z"), ("2", "Line 2: clergy wages on Schedule SE"),
        ("3", "Line 3: church employee wages"), ("4", "Line 4: Medicaid waiver payments excluded"), ("7", "Line 7: combat pay included"),
        ("9a", "Line 9a: Schedule SE line 3"), ("9b", "Line 9b: Schedule SE lines 4b and 5a"), ("9d", "Line 9d: Schedule SE line 13"),
        ("10a", "Line 10a: farm profit or loss"), ("10b", "Line 10b: business profit or loss"), ("11", "Line 11: statutory employee"))),
    ("under_25_basis", "Section D: not_specified_student, specified_student, homeless_youth or former_foster_youth"))}
