"""Michigan city income tax returns for 2025: Grand Rapids CF-1040 (resident, nonresident, part-year with Schedule TC) and the wage allocation
schedule; the same calculation for another Michigan city with rates the preparer enters.

Sources (pinned in data/mi-2025-sources-sha256.json): the 2025 Grand Rapids resident, nonresident and part-year form sets.
  Column C = A - B; 12 = lines 2-11; 13 = lines 1-11; 15 = 13 - 14; 16b = exemptions x $600; 17 = 15 - 16b; 18b = 17 x 1.5% resident or 0.75%
  nonresident, or Schedule TC line 24c; 19d = 19a + 19b + 19c; 21 and 22 balance due or overpayment; 25 = 22 - 23d - 24.
  Schedule TC: exemptions reduce resident income first and the unused part reduces nonresident income; each column has its own rate.
  Wage schedule: 13 = 11 - 12; 15 = 14 / 13; 16 = (8 + 9) x 15; 17 = 8 + 9 - 16.
Readings: line 15 of the wage schedule is a percentage with two decimals. The resident credit for another city's tax is not more than the tax.
Refused: unreviewed input, a credit for another city's tax on a nonresident return, wages or withholding below zero, a capital loss over $3,000,
  options above the overpayment, a federal amount on Schedule TC that does not cover the city columns of the same sign, days that do not fit.
Entered, not computed: columns A and B, the other city's credit, interest and penalty. Not built: Schedule RZ, CF-2106, corporate and partnership
  city returns. Other cities: no city form was read; rates and exemption are entered, the result is labeled and nothing prints.
"""
from decimal import Decimal, InvalidOperation

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, ratio, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RESIDENT_RATE, NONRESIDENT_RATE, EXEMPTION = Decimal("0.015"), Decimal("0.0075"), Decimal(600)
_INCOME = (("1", "Wages"), ("2", "Taxable interest"), ("3", "Ordinary dividends"), ("4", "Business income or loss"), ("5", "Capital gain or loss"),
           ("6", "Other gains or losses"), ("7", "Taxable IRA distributions"), ("8", "Taxable pensions and annuities"),
           ("9", "Rental real estate and royalties"), ("10", "Partnership, estate, trust"))
_OTHER = (("1", "Alimony received"), ("2", "S corporation"), ("3", "Farm income or loss"), ("4", "Gambling"), ("5", "Other income"))
_DEDUCTIONS = (("14", "IRA deduction"), ("15", "SEP, SIMPLE and qualified plans"), ("16", "Employee business expenses"),
               ("17", "Moving expenses (military)"), ("18", "Alimony paid"), ("19", "Renaissance Zone deduction"))
_AB, _ACD = (("a", "Federal"), ("b", "Excluded")), (("a", "Federal"), ("c", "While a resident"), ("d", "In the city while a nonresident"))
ENTRY_TABLES = {
    "income": grid(_INCOME, *_AB), "other_income": grid(_OTHER, *_AB),
    "part_year_income": grid(_INCOME + (("11", "Other income"),), *_ACD), "part_year_deductions": grid(_DEDUCTIONS, *_ACD),
    "deductions": form_lines("1 IRA deduction; 2 SEP, SIMPLE and qualified plans; 3 Employee business expenses; 4 Moving expenses (military);"
                             " 5 Alimony paid; 6 Renaissance Zone deduction"),
    "payments": form_lines("19a City tax withheld; 19b Other tax payments; 19c Credit for tax paid to another city (residents); 20a Interest;"
                           " 20b Penalty; 23a Donation: American flags; 23b Donation: Children's Fund; 24 Credit to 2026"),
    "employers": grid((("8", "Wages (W-2 box 1)"), ("9", "Wages not on the W-2"), ("11", "Days on the job"), ("12", "Vacation, holiday and sick days"),
                       ("14", "Days worked in the city"), ("18", "Resident excludible wages")), ("1", "Employer 1"), ("2", "Employer 2"),
                      ("3", "Employer 3"))}
ENTRY_CAPTIONS = {"other_income": "Schedule A other income", "employers": "Wages and excludible wages schedule", "exemptions": "Exemptions (line 1f)",
                  "resident_rate": "Resident rate, percent", "nonresident_rate": "Nonresident rate, percent"}
ENTRY_CHOICES = {"residency": ("resident", "nonresident")}
_LOSSES = ("4", "5", "6", "9", "10", "11")
OTHER_CITY = "UNVERIFIED: the rates and the exemption were entered by the preparer; this city's own 2025 form was not read. Not for filing."


def _check(p, reviewed, s, capital="5a"):
    if not reviewed:
        raise refuse('State MI City', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if s(capital) < -3000:
        raise refuse('State MI City', '5', f"{p} line 5: a capital loss is limited to $3,000.", f"{p} line 5: a capital loss is limited to $3,000.")


def _full_year(p, rate, exemption, income, other_income, deductions, exemptions, payments, resident, reviewed):
    s = Sheet(p).columns(income, dict.fromkeys((n for n, _ in _INCOME), "ab"), _LOSSES)
    _check(p, reviewed, s)
    o = Sheet(p + " Schedule A", "s").columns(other_income, dict.fromkeys("12345", "ab"), "2345")
    for sheet, lines in ((o, range(1, 6)), (s, range(1, 11))):
        for n in lines:
            if f"{sheet.pre}{n}a" in sheet or f"{sheet.pre}{n}b" in sheet:
                sheet[f"{sheet.pre}{n}c"] = sheet(f"{n}a") - sheet(f"{n}b")
    for c in "abc":
        if o:
            s["11" + c] = o["s6" + c] = sum((o(f"{n}{c}") for n in range(1, 6)), ZERO)
        s["12" + c] = sum((s(f"{n}{c}") for n in range(2, 12)), ZERO)
        s["13" + c] = s("1" + c) + s["12" + c]
    d = Sheet(p + " deductions", "d").typed(deductions, "1 2 3 4 5 6")
    s["14"] = d.total("7", "1:6")
    s["15"] = s["13c"] - s["14"]
    s["1f"] = s["16a"] = count(p, "exemptions", exemptions)
    s["16b"] = s["16a"] * exemption
    s["17"] = max(s["15"] - s["16b"], ZERO)
    s["18b"] = whole(s["17"] * rate)
    return {**_finish(p, s, payments, resident), **o, **d}


def _finish(p, s, payments, resident):
    s.typed(payments, "19a 19b 19c 20a 20b 23a 23b 24", label="payment line")
    if s("19c") and not resident:
        raise refuse('State MI City', '19c', f"{p} line 19c: only residents have a credit for tax paid to another city.", f"{p} line 19c: only residents have a credit for tax paid to another city.")
    if s("19c") > s["18b"]:
        raise refuse('State MI City', '19c', f"{p} line 19c cannot be more than the tax on line 18b.", f"{p} line 19c cannot be more than the tax on line 18b.")
    s.total("19d", "19a 19b 19c")
    s.total("20c", "20a 20b")
    s.total("21", "18b 20c -19d", least=0)
    s.total("22", "19d -18b -20c", least=0)
    s.total("23d", "23a 23b")
    if s["23d"] + s("24") > s["22"]:
        raise refuse('State MI City', 'n/a', f"{p}: donations and the credit to 2026 cannot be more than the overpayment.", f"{p}: donations and the credit to 2026 cannot be more than the overpayment.")
    s.total("25", "22 -23d -24")
    return dict(s)


def compute_gr1040r(*, income=None, other_income=None, deductions=None, exemptions=1, payments=None, reviewed=False):
    require_state_package("MI")
    return _full_year("Grand Rapids CF-1040 resident", RESIDENT_RATE, EXEMPTION, income, other_income, deductions, exemptions, payments, True, reviewed)


def compute_gr1040nr(*, income=None, other_income=None, deductions=None, exemptions=1, payments=None, reviewed=False):
    require_state_package("MI")
    return _full_year("Grand Rapids CF-1040 nonresident", NONRESIDENT_RATE, EXEMPTION, income, other_income, deductions, exemptions, payments, False,
                      reviewed)


def compute_gr1040py(*, part_year_income=None, part_year_deductions=None, exemptions=1, payments=None, reviewed=False):
    require_state_package("MI")
    p = "Grand Rapids CF-1040 part-year"
    t = Sheet(p + " Schedule TC").columns(part_year_income, dict.fromkeys((str(n) for n in range(1, 12)), "acd"), _LOSSES)
    _check(p, reviewed, t)
    for n in range(1, 12):
        if any(f"{n}{c}" in t for c in "acd"):
            t[f"{n}b"] = t(f"{n}a") - t(f"{n}c") - t(f"{n}d")
            if str(n) not in _LOSSES and t[f"{n}b"] < 0:
                raise refuse('State MI City', 'see message', f"{p} Schedule TC line {n}: columns C and D cannot be more than the federal amount.", f"{p} Schedule TC line {n}: columns C and D cannot be more than the federal amount.")
    for c in "abcd":
        t["12" + c] = sum((t(f"{n}{c}") for n in range(2, 12)), ZERO)
        t["13" + c] = t("1" + c) + t["12" + c]
    t.columns(part_year_deductions, {**dict.fromkeys(("14", "15", "17", "18"), "acd"), "16": "cd", "19": "cd"})
    for n in ("14", "15", "17", "18"):
        if any(n + c in t for c in "acd"):
            t[n + "b"] = t(n + "a") - t(n + "c") - t(n + "d")
            if t[n + "b"] < 0:
                raise refuse('State MI City', 'see message', f"{p} Schedule TC line {n}: columns C and D cannot be more than the federal amount.", f"{p} Schedule TC line {n}: columns C and D cannot be more than the federal amount.")
    for c in "cd":
        t["20" + c] = sum((t(f"{n}{c}") for n in range(14, 20)), ZERO)
        t["21" + c] = t["13" + c] - t["20" + c]
    t["22a"] = count(p, "exemptions", exemptions)
    t["22b"] = t["22a"] * EXEMPTION
    t["22c"] = max(t["22b"] - max(t["21c"], ZERO), ZERO)
    t["23a"], t["23b"] = max(t["21c"] - t["22b"], ZERO), max(t["21d"] - t["22c"], ZERO)
    t["24a"], t["24b"] = whole(t["23a"] * RESIDENT_RATE), whole(t["23b"] * NONRESIDENT_RATE)
    t["24c"] = t["24a"] + t["24b"]
    s = Sheet(p)
    s["1f"], s["18a"], s["18b"] = t["22a"], "X", t["24c"]
    return {**_finish(p, s, payments, True), "schedule_tc": dict(t)}


def allocate_city_wages(*, employers=None, reviewed=False):
    require_state_package("MI")
    p = "Grand Rapids wage schedule"
    if not reviewed:
        raise refuse('State MI City', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p).columns(employers, {n: "123" for n in ("8", "9", "11", "12", "14", "18")})
    for c in "123":
        wages = s("8" + c) + s("9" + c)
        if not wages:
            continue
        s["13" + c] = s("11" + c) - s("12" + c)
        if s["13" + c] < 0 or s("14" + c) > s["13" + c]:
            raise refuse('State MI City', 'n/a', f"{p}: days worked in the city cannot be more than days worked.", f"{p}: days worked in the city cannot be more than days worked.")
        s["15" + c] = ratio(s("14" + c), s["13" + c]) * 100 if s("11" + c) else Decimal(100)
        s["16" + c] = whole(wages * s["15" + c] / 100)
        s["17" + c] = wages - s["16" + c]
        s["20" + c] = s["17" + c] + s("18" + c)
        s["21" + c] = wages - s["20" + c]
        if s["21" + c] < 0:
            raise refuse('State MI City', 'n/a', f"{p}: excluded wages cannot be more than the wages.", f"{p}: excluded wages cannot be more than the wages.")
    s["22"] = sum((s("8" + c) + s("9" + c) for c in "123"), ZERO)
    s["23"] = sum((s("20" + c) for c in "123"), ZERO)
    s["24"] = s["22"] - s["23"]
    return dict(s)


def compute_mi_other_city(*, residency="resident", resident_rate="", nonresident_rate="", exemption_amount=0, income=None, other_income=None,
                          deductions=None, exemptions=1, payments=None, reviewed=False):
    require_state_package("MI")
    p = "Michigan city return"
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State MI City', 'n/a', f"{p}: residency must be resident or nonresident.", f"{p}: residency must be resident or nonresident.")
    try:
        rate = Decimal(str(resident_rate if residency == "resident" else nonresident_rate)) / 100
    except InvalidOperation:
        raise refuse('State MI City', 'n/a', f"{p}: enter the city's {residency} rate as a percent from the city's own form.", f"{p}: enter the city's {residency} rate as a percent from the city's own form.") from None
    if not 0 < rate <= Decimal("0.03"):
        raise refuse('State MI City', 'n/a', f"{p}: the rate must be above 0 and at most 3 percent.", f"{p}: the rate must be above 0 and at most 3 percent.")
    out = _full_year(p, rate, nonneg(p, "exemption amount", exemption_amount), income, other_income, deductions, exemptions, payments,
                     residency == "resident", reviewed)
    return {**out, "verification": OTHER_CITY}
