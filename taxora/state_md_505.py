"""Maryland 2025 nonresident returns: Form 505 with Form 505NR, and Form 515 (nonresidents of jurisdictions that tax Maryland residents).

Sources (pinned in data/md-2025-sources-sha256.json): Forms 505 (COM/RAD-022 09/25), 505NR (COM/RAD-318 09/25), 515
(COM/RAD-023 09/25) with its instructions, and the nonresident booklet.
  Income: column 3 = column 1 - column 2. 18 = losses of column 3 (lines 1-14) + its line 16. 21 = 17(1) + 18 + 19; 25 = 21 - 22 - 23.
  Factor (14A) = 25 / 17(1), six places, 0 to 1. 505: 26 = deduction x factor; 30 = 28 x factor; 31 = 25 - 26 - 30.
  505NR: 6b = column 3 income (no losses) not already in lines 5 or 6a; 8 = 4 - 5 - 6a - 6b; 9 = 8 / 3; 10 and 12 use line 9;
  13 = 8 - 10 - 12; 15 = 13 / 1; 16 = 2 x 15; 17 = 2.25% of 13 (Form 505); 18 = local rate x 13 (Form 515).
  Poverty level credit: 5% of earned income x 505NR line 9 when line 21 and earned income are not above the guideline; Form 515 also
  the local rate (Anne Arundel .0270).
  515 line 51: the Maryland tax of line 38 for a Pennsylvania resident.
Refused: unreviewed input, a Maryland amount on a line without that column, an amount above the overpayment on the applied line,
line 31a when federal AGI is $350,000 or less.
Not built: Form 502UP, 502B, 505SU (entered), business credits (electronic filing only).
"""
from decimal import Decimal

from taxora import state_md_schedules as md
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_md_502 import (GRADUATED, LOCAL_RATES, STATUSES, WIDE, exemption_amount, income_factor, local_rate, local_tax,
                                 state_tax)
from taxora.whole_dollars import ZERO, amount, check_common, signed, whole
from .diagnostics import refuse

INCOME = ("wages", "taxable interest", "dividends", "state tax refunds", "alimony received", "business income or loss",
          "capital gain or loss", "other gains or losses", "pensions, IRA distributions, annuities",
          "rents, royalties, partnerships, estates, trusts", "farm income or loss", "unemployment compensation",
          "Social Security and railroad retirement", "other income")
_LOSS = ("6", "7", "8", "10", "11", "14")
_ROWS = tuple((str(n), f"Line {n}: {v}") for n, v in enumerate(INCOME, 1)) + (("16", "Line 16: adjustments"),)
COLUMNS = grid(_ROWS, ("A", "(1) Federal"), ("B", "(2) Maryland"))
_NO_MARYLAND = {"505": ("4", "9", "12", "13"), "515": tuple(str(n) for n in range(2, 15))}
ENTRY_TABLES = {"income": COLUMNS, "form_502cr": md.FORM_502CR, "form_502cg": md.FORM_502CG}
_COMMON = {"other_additions": "Line 19: other additions", "military_income": "Line 22: military income of a nonresident",
           "other_subtractions": "Line 23: other subtractions (Form 505SU)", "itemized_total": "Federal itemized deductions",
           "itemized_income_taxes": "State and local income taxes in itemized deductions", "earned_income": "505NR line 3a: earned income",
           "subtracted_in_column_3": "Part of lines 22 and 23 already in column 3 income", "household": "Persons in the household (0: no poverty credit)",
           "other_agi": "Joint federal AGI when separate here", "exemptions": "Exemptions: yourself, spouse and dependents",
           "contributions_bay": "Chesapeake Bay fund", "contributions_disabilities": "Developmental Disabilities fund",
           "contributions_cancer": "Maryland Cancer Fund", "contributions_campaign": "Fair Campaign Financing Fund",
           "contributions_veterans": "Veterans Trust Fund"}
ENTRY_CAPTIONS = {**_COMMON, "withholding": "Maryland tax withheld", "estimated": "Estimated and extension payments",
                  "nonresident_sale": "505 line 45: MW506NRS withholding", "pte_tax": "505 line 47: tax paid by pass-through entities",
                  "applied": "Applied to 2026 estimated tax", "interest": "Interest charges (Form 502UP or late filing)",
                  "county": "County where you were employed", "pennsylvania_resident": "Pennsylvania resident (515 line 51)"}
ENTRY_CHOICES = {"filing_status": STATUSES, "county": tuple(sorted((*LOCAL_RATES, *GRADUATED)))}
FUNDS = ("bay", "disabilities", "cancer", "campaign", "veterans")


def _income(form, columns):
    """Lines 1-17 in three columns."""
    name, l = f"Maryland {form}", {}
    unknown = sorted(set(columns) - {k for k, _c in _ROWS})
    if unknown:
        raise refuse('State MD 505', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")
    for k, _caption in _ROWS:
        cell = columns.get(k) or {}
        for c in "AB":
            v = cell.get(c, "0")
            l[f"{k}_{c}"] = signed(v) if k in _LOSS else amount(name, f"line {k}", v)
        if k in _NO_MARYLAND[form]:
            if l[k + "_B"]:
                raise refuse('State MD 505', 'see message', f"{name} line {k} has no Maryland column.", f"{name} line {k} has no Maryland column.")
            del l[k + "_B"]
        l[k + "_C"] = l[k + "_A"] - l.get(k + "_B", ZERO)
    for c in "ABC":
        l["15_" + c] = sum((l.get(f"{n}_{c}", ZERO) for n in range(1, 15)), ZERO)
        l["17_" + c] = l["15_" + c] - l["16_" + c]
    return l


def _base(form, *, filing_status, columns, exemptions, age_or_blind_boxes, other_additions, military_income, other_subtractions,
          subtracted_in_column_3, itemized_total, itemized_income_taxes, earned_income):
    """(lines shared by both returns, 505NR lines 1-17, deduction before the factor, exemption total)"""
    name = f"Maryland {form}"
    a = lambda label, v: amount(name, label, v)
    l = _income(form, columns)
    column_c = [l[f"{n}_C"] for n in range(1, 15)]
    l["18"] = sum((-v for v in column_c if v < 0), ZERO) + l["16_C"]
    l["19"] = a("line 19", other_additions)
    l["20"] = l["18"] + l["19"]
    l["21"] = l["17_A"] + l["20"]
    l["22"], l["23"] = a("line 22", military_income), a("line 23", other_subtractions)
    l["24"] = l["22"] + l["23"]
    l["25"] = l["21"] - l["24"]
    factor = income_factor(l["25"], l["17_A"])
    itemized = None
    if itemized_total is None:
        deduction = Decimal(6700 if filing_status in WIDE else 3350)
    else:
        itemized = {"b": a("itemized deductions", itemized_total), "c": a("income taxes", itemized_income_taxes),
                    "d": whole(max(ZERO, l["17_A"] - (100000 if filing_status == "mfs" else 200000)) * Decimal("0.075"))}
        deduction = itemized["e"] = max(ZERO, itemized["b"] - itemized["c"] - itemized["d"])
    exemption = exemption_amount(filing_status, str(l["17_A"]), exemptions, age_or_blind_boxes)
    net = l["25"] - whole(deduction * factor)
    allowance = whole(exemption * factor)
    taxable = max(ZERO, net - allowance)
    n = {"1": taxable, "2": state_tax(filing_status, str(taxable)), "3": l["17_A"], "3a": a("earned income", earned_income),
         "4": l["21"], "5": l["22"], "6a": l["23"]}
    already = a("subtractions in column 3", subtracted_in_column_3)
    outside = sum((v for v in column_c if v > 0), ZERO)
    if already > min(outside, l["24"]):
        raise refuse('State MD 505', '22', f"{name} the part already in column 3 cannot exceed column 3 income or lines 22 and 23.", f"{name} the part already in column 3 cannot exceed column 3 income or lines 22 and 23.")
    n["6b"] = outside - already
    n["7"] = n["5"] + n["6a"] + n["6b"]
    n["8"] = n["4"] - n["7"]
    n["9"] = income_factor(n["8"], n["3"])
    n["10b" if itemized else "10a"] = whole(deduction * n["9"])
    n["11"] = n["8"] - whole(deduction * n["9"])
    n["12"] = whole(exemption * n["9"])
    n["13"] = n["11"] - n["12"]
    n["14"] = n["2"]
    n["15"] = income_factor(n["13"], n["1"]) if n["1"] else ZERO
    n["16"] = whole(n["14"] * n["15"])
    return l, n, (factor, deduction, itemized, exemption, net, allowance, taxable)


def _poverty(l, n, filing_status, household, other_agi, rate):
    """Worksheet 20A of Form 505 and 19A of Form 515, times 505NR line 9."""
    if not household or filing_status == "dependent":
        return ZERO
    income = max(l["21"], n["3a"], amount("Maryland poverty level credit", "joint federal AGI", other_agi))
    return whole(whole(n["3a"] * rate) * n["9"]) if income <= md.household_limit(household) else ZERO


def _credits(form, given, *, filing_status, l, taxable, gain, tax, surtax):
    if not given:
        return None
    return md.form_502cr(filing_status=filing_status, federal_agi=l["17_A"], taxable=taxable, gain=gain, tax=tax, surtax=surtax,
                         resident=False, **given)


def compute_505(*, filing_status, income, exemptions, age_or_blind_boxes=0, other_additions="0", military_income="0",
                other_subtractions="0", subtracted_in_column_3="0", itemized_total=None, itemized_income_taxes="0", earned_income="0",
                household=0, other_agi="0", form_502cg=None, form_502cr=None, contributions_bay="0", contributions_disabilities="0",
                contributions_cancer="0", contributions_campaign="0", contributions_veterans="0", withholding="0",
                nonresident_sale="0", estimated="0", pte_tax="0", applied="0", interest="0", reviewed=False):
    require_state_package("MD")
    name = "Maryland 505"
    check_common(name, reviewed=reviewed, part_year_or_nonresident=False, filing_status=filing_status, statuses=STATUSES)
    a = lambda label, v: amount(name, label, v)
    l, n, (factor, deduction, itemized, exemption, net, allowance, taxable) = _base(
        "505", filing_status=filing_status, columns=income, exemptions=exemptions, age_or_blind_boxes=age_or_blind_boxes,
        other_additions=other_additions, military_income=military_income, other_subtractions=other_subtractions,
        subtracted_in_column_3=subtracted_in_column_3, itemized_total=itemized_total, itemized_income_taxes=itemized_income_taxes,
        earned_income=earned_income)
    l.update({"26" + k: v for k, v in itemized.items()} if itemized else {"26a": deduction})
    l["26f"] = l["29"] = factor
    l["26"], l["27"], l["28"], l["30"], l["31"] = whole(deduction * factor), net, exemption, allowance, taxable
    extra = {"form_505nr": n}
    n["17"] = whole(max(ZERO, n["13"]) * Decimal("0.0225"))
    l["31a"] = ZERO
    if form_502cg:
        extra["form_502cg"] = md.form_502cg(federal_agi=str(l["17_A"]), **form_502cg)
        l["31a"] = extra["form_502cg"]["9"]
    l["32a"], l["32b"], l["32d"] = n["16"], n["17"], whole(l["31a"] * Decimal("0.02"))
    cr = _credits("505", form_502cr, filing_status=filing_status, l=l, taxable=n["13"], gain=l["31a"], tax=l["32a"] + l["32b"], surtax=l["32d"])
    if cr:
        extra["form_502cr"] = cr
    cr = cr or {}
    l["32c"] = cr.get("dd1", ZERO)
    l["32e"] = l["32a"] + l["32b"] + l["32c"] + l["32d"]
    l["33"] = _poverty(l, n, filing_status, household, other_agi, Decimal("0.05"))
    l["34"] = cr.get("aa14", ZERO)
    l["36"] = l["33"] + l["34"]
    l["37"] = max(ZERO, l["32e"] - l["36"])
    for k, v in zip(range(38, 43), (contributions_bay, contributions_disabilities, contributions_cancer, contributions_campaign,
                                    contributions_veterans)):
        l[str(k)] = a(f"line {k}", v)
    l["43"] = sum((l[str(k)] for k in range(37, 43)), ZERO)
    l["44"], l["45"], l["46"] = a("line 44", withholding), a("line 45", nonresident_sale), a("line 46", estimated)
    l["47"], l["48"] = a("line 47", pte_tax), cr.get("cc10", ZERO)
    l["49"] = sum((l[str(k)] for k in range(44, 49)), ZERO)
    l["50"], l["51"] = max(ZERO, l["43"] - l["49"]), max(ZERO, l["49"] - l["43"])
    l["52"], l["54"] = a("line 52", applied), a("line 54", interest)
    if l["52"] > l["51"]:
        raise refuse('State MD 505', '52', f"{name} line 52 cannot exceed the overpayment.", f"{name} line 52 cannot exceed the overpayment.")
    l["53"], l["55"] = l["51"] - l["52"], l["50"] + l["54"]
    l.update(extra)
    return l


def compute_515(*, filing_status, income, exemptions, county, age_or_blind_boxes=0, other_additions="0", military_income="0",
                other_subtractions="0", subtracted_in_column_3="0", itemized_total=None, itemized_income_taxes="0", earned_income="0",
                household=0, other_agi="0", form_502cr=None, pennsylvania_resident=False, contributions_bay="0",
                contributions_disabilities="0", contributions_cancer="0", contributions_campaign="0", contributions_veterans="0",
                withholding="0", estimated="0", applied="0", interest="0", reviewed=False):
    require_state_package("MD")
    name = "Maryland 515"
    check_common(name, reviewed=reviewed, part_year_or_nonresident=False, filing_status=filing_status, statuses=STATUSES)
    a = lambda label, v: amount(name, label, v)
    l, n, (factor, deduction, _itemized, exemption, net, allowance, taxable) = _base(
        "515", filing_status=filing_status, columns=income, exemptions=exemptions, age_or_blind_boxes=age_or_blind_boxes,
        other_additions=other_additions, military_income=military_income, other_subtractions=other_subtractions,
        subtracted_in_column_3=subtracted_in_column_3, itemized_total=itemized_total, itemized_income_taxes=itemized_income_taxes,
        earned_income=earned_income)
    l["27"], l["28"], l["29"], l["30"], l["31"], l["32"] = whole(deduction * factor), net, exemption, factor, allowance, taxable
    n["18"] = local_tax(county, filing_status, str(max(ZERO, n["13"])))
    extra, cr = {"form_505nr": n}, _credits("515", form_502cr, filing_status=filing_status, l=l, taxable=n["13"], gain=ZERO,
                                            tax=n["16"], surtax=ZERO)
    if cr:
        extra["form_502cr"] = cr
    cr = cr or {}
    l["33"], l["33a"] = n["16"], cr.get("dd1", ZERO)
    l["34"] = _poverty(l, n, filing_status, household, other_agi, Decimal("0.05"))
    l["35"] = cr.get("aa14", ZERO)
    l["37"] = l["34"] + l["35"]
    l["38"] = max(ZERO, l["33"] + l["33a"] - l["37"])
    l["39"] = n["18"]
    rate = local_rate(county)
    if rate is None:
        rate = next(r for r in map(Decimal, ("0.0225", "0.0275", "0.0296", "0.0320")) if whole(max(ZERO, n["13"]) * r) == n["18"])
    l["40"] = _poverty(l, n, filing_status, household, other_agi, rate)
    l["41"] = max(ZERO, l["39"] - l["40"])
    l["42"] = l["38"] + l["41"]
    for k, v in zip(range(43, 48), (contributions_bay, contributions_disabilities, contributions_cancer, contributions_campaign,
                                    contributions_veterans)):
        l[str(k)] = a(f"line {k}", v)
    l["48"] = sum((l[str(k)] for k in range(42, 48)), ZERO)
    l["49"], l["50"] = a("line 49", withholding), a("line 50", estimated)
    l["51"], l["52"] = l["38"] if pennsylvania_resident else ZERO, cr.get("cc10", ZERO)
    l["53"] = sum((l[str(k)] for k in range(49, 53)), ZERO)
    l["54"], l["55"] = max(ZERO, l["48"] - l["53"]), max(ZERO, l["53"] - l["48"])
    l["56"], l["58"] = a("line 56", applied), a("line 58", interest)
    if l["56"] > l["55"]:
        raise refuse('State MD 505', '56', f"{name} line 56 cannot exceed the overpayment.", f"{name} line 56 cannot exceed the overpayment.")
    l["57"], l["59"] = l["55"] - l["56"], l["54"] + l["58"]
    l.update(extra)
    return l
