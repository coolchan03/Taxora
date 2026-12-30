"""Rhode Island 2025 Form RI-1040NR and the RI-1040 page 3 schedules, with Form RI-1040H.

Official pinned sources (references/state-local/US-RI/2025/, SHA-256 in data/ri-2025-sources-sha256.json; tax.ri.gov):
  2025_1040NRWE_w.pdf (RI-1040NR pages 1-2), 2025 1040NR Instructions 122025.pdf,
  2025 RI-1040NR Schedule II_w.pdf and 2025 RI-1040NR Schedule III_w.pdf (printed pages 13 and 15),
  2025 1040H_w.pdf and 2025 Tax Rate and Worksheets.pdf (RI-1040H computation table), 2025 RI Schedule CR_w.pdf.
Rules read: RI-1040 Schedule II = least of line 23, 23 x 24 / 25 and the tax paid. Schedule EIC = 16% of the federal credit, times the allocation on RI-1040NR.
  RI-1040NR line 9 = lesser of line 8 and 25% of the federal child care credit (Schedule I line 25); line 10 = 8 - 9;
  line 11 = line 10 x the allocation (Schedule II line 13 for nonresidents, column A line 12 over column B line 12; Schedule III
  line 14 for part-year residents, all income while resident plus Rhode Island income while nonresident over total income), less the
  Part 2 credit for tax paid to another state (Schedule III lines 17-28).
  The wage-day and three-factor business allocations of Schedule II Parts 2 and 3. 17f = 17a through 17e; 17g previously issued
  overpayments is 0 for an original return; 17h = 17f - 17g. RI-1040H: tax or 20% of rent less 3% to 6% of household income, up to $700
  (the printed computation table: 3% under $6,991; 4% to $10,480; 5% to $13,970; 5% for 2 or more people to $17,460; 6% above).
Whole dollars, 50 cents and over rounds up.
Refused: a schedule that does not agree with line 3, household income over $40,730, both rent and property tax without rented land, more than one other state.
"""
from decimal import Decimal

from taxora import state_ri_1040 as base
from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

F = "Rhode Island RI-1040NR"
SOURCES = (
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025_1040NRWE_w.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2025-12/2025%201040NR%20Instructions%20122025.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI-1040NR%20Schedule%20II_w.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI-1040NR%20Schedule%20III_w.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%201040H_w.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20Tax%20Rate%20and%20Worksheets.pdf",
    "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI%20Schedule%20CR_w.pdf",
)
VERIFICATION = "Official pinned 2025 Rhode Island RI-1040NR, Schedules II and III, RI-1040H, instructions and computation table (tax.ri.gov)."
INCOME = (("1", "Wages, salaries, tips"), ("2", "Interest and dividends"), ("3", "Business income"), ("4", "Sale of property"),
          ("5", "Pensions, rents, royalties, etc."), ("6", "Farm income"), ("7", "Miscellaneous income"), ("9", "Adjustments"), ("11", "Modifications"))
HOUSEHOLD = form_lines(
    "14 Wages; 15 Interest and dividends, all; 16 State refunds; 17 Alimony received; 18 Business income or loss; 19 Sale of property; "
    "20 IRA, pensions, annuities; 21 Rental, partnerships, trusts; 22 Farm income or loss; 23 Unemployment; 24 Social security, railroad (gross); "
    "25 Other income; 27 Federal deductions, Form 1040 line 10; 29 Cash public assistance; 30 Other nontaxable income; 31 Addback of losses")
USE_TAX = record(("purchases", "Option 1 line 1: purchases subject to use tax"), ("sales_tax_paid", "Option 1 line 3: sales tax paid in other states"),
                 ("federal_agi", "Option 2 line 5: federal AGI"),
                 ("large_purchases", "Lines 7a-7d: purchases of $1,000 or more", rows(("cost", "Cost"), ("sales_tax_paid", "Sales tax paid"), limit=4)))
ENTRY_TABLES = {
    "schedule_2": grid(INCOME, ("rhode_island", "A Rhode Island"), ("federal", "B Federal return")),
    "schedule_3": grid(INCOME, ("resident", "B While RI resident"), ("nonresident", "C While nonresident"), ("ri_source", "D Column C from RI")),
    "other_state": record(("state", "Line 22: state", "text"), ("income", "Line 18: income taxed there while resident"),
                          ("tax", "Line 22: tax paid"), ("agi", "Line 24: other state's AGI")),
    "household": HOUSEHOLD, "schedule_u": USE_TAX,
    **{k: record(("rhode_island", "Rhode Island"), ("everywhere", "Everywhere")) for k in ("property", "payroll", "sales")},
}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 1: federal AGI", "modifications": "Line 2: modifications, Schedule M", "exemptions": "Line 6: exemptions",
    "claimed_as_dependent": "Can be claimed as a dependent", "federal_care_credit": "Line 23: federal child care credit",
    "schedule_2": "Schedule II: nonresident", "schedule_3": "Schedule III: part-year resident", "other_state": "Schedule III Part 2: other state tax",
    "other_credits": "Line 12: other credits, Schedule CR", "recapture": "Line 13b: recapture", "contributions": "Line 14: contributions",
    "use_tax": "Line 15a: use tax (0 if none)", "mandate_penalty": "Line 15b: mandate penalty (0 if none)", "withholding": "Line 17a: RI tax withheld",
    "estimated_payments": "Line 17b: estimated payments", "real_estate_withholding": "Line 17c: real estate withholding",
    "federal_eitc": "Line 35: federal earned income credit", "other_payments": "Line 17e: other payments", "underestimating_interest": "Line 18b: RI-2210 interest",
    "credit_to_estimated": "Line 21: applied to 2026", "wages": "Line 1: total wages", "days_in_year": "Line 2: days in the year",
    "sick_days": "Line 3: sick days", "vacation_days": "Line 4: vacation days", "other_days": "Line 5: other nonworking days",
    "days_outside": "Line 8: days worked outside RI", "income": "Lines 9-13: business income to allocate", "property": "Lines 1-4: property (rent x 8)",
    "payroll": "Line 5: payroll", "sales": "Line 6: sales", "household": "Part 5: household income", "persons": "Line 1f: persons in the household",
    "property_tax": "Line 2: property tax", "rent": "Line 7: rent paid", "rented_land": "Home on rented land",
    "eligible": "Questions A-E answered yes (domiciled all year, taxed home, taxes current, 65 or disabled, household income limit)",
    "schedule_u": "Schedule U: consumer use tax", "use_tax_option": "Schedule U option (1 actual or 2 lookup table)",
    "prior_year_tax": "RI-2210A line 5: 2024 Rhode Island income tax", "tax_after_credits": "RI-2210A line 1: 2025 tax after credits",
    "paid_withholding_and_estimated": "RI-2210A line 8: withholding plus estimated payments", "days_paid_before_due": "RI-2210A line 11: days paid before 4/15/2026",
}


def earned_income_credit(prefix, federal_eitc, allocation="1"):
    """Schedule EIC."""
    require_state_package("RI")
    return whole(whole(nonneg(prefix, "federal earned income credit", federal_eitc) * Decimal("0.16")) * Decimal(allocation))


def other_state_credit(prefix, other_state, *, tax, modified_agi):
    """RI-1040 Schedule II lines 23-29 for one state (or totals from Form RI-1040MU)."""
    require_state_package("RI")
    n = lambda k: nonneg(prefix, "Schedule II " + k, other_state.get(k) or "0")
    part = ratio(n("income"), modified_agi, cap=True)
    return min(tax, whole(tax * part), n("tax"))


def _column(table, column):
    unknown = set(table) - {k for k, _ in INCOME}
    if unknown:
        raise refuse('State RI Schedules', 'see message', f"{F} schedule has no line {sorted(unknown)[0]}.", f"{F} schedule has no line {sorted(unknown)[0]}.")
    v = {k: signed((table.get(k) or {}).get(column) or "0") for k, _ in INCOME}
    v["8"] = sum((v[str(i)] for i in range(1, 8)), ZERO)
    v["10"] = v["8"] - v["9"]
    v["12"] = v["10"] + v["11"]
    return v


def use_tax_schedule_u(entry, *, option=1):
    """2025 RI Schedule U. Option 1: 7% of purchases less sales tax paid elsewhere. Option 2: the lookup
    table by federal AGI (0.08% from $100,300), plus 7% of each purchase of $1,000 or more."""
    require_state_package("RI")

    def no(message):
        return refuse('State RI Schedules', '15a', f"{F} Schedule U: {message}", f"{F} Schedule U: {message}")

    n = lambda label, v: nonneg(F, "Schedule U " + label, v or "0")
    if str(option) == "1":
        if not entry.get("purchases"):
            raise no("enter the purchases subject to use tax.")
        due = whole(n("line 1", entry["purchases"]) * Decimal("0.07")) - n("line 3", entry.get("sales_tax_paid"))
        return {"option": 1, "use_tax": max(ZERO, due)}
    if str(option) != "2":
        raise no("choose option 1 (actual purchases) or 2 (lookup table).")
    if not str(entry.get("federal_agi") or "").strip():
        raise no("enter federal AGI for the lookup table.")
    agi = signed(entry["federal_agi"])
    if agi <= 0:
        table = ZERO
    elif agi >= 100300:
        table = whole(agi * Decimal("0.0008"))
    else:
        edges = (8350, 16700, 25050, 33400, 41750, 50150, 58500, 66850, 75200, 83550, 91950)   # as printed
        table = Decimal(5 * (1 + sum(agi >= edge for edge in edges)))
    large = ZERO
    for row in entry.get("large_purchases") or []:
        cost = n("line 7 cost", row.get("cost"))
        if cost < 1000:
            raise no("lines 7a-7d are for single purchases of $1,000 or more.")
        large += max(ZERO, whole(cost * Decimal("0.07")) - n("line 7 tax paid", row.get("sales_tax_paid")))
    return {"option": 2, "use_tax": table + large}


def compute_ri1040nr(*, filing_status, federal_agi, exemptions, modifications="0", claimed_as_dependent=False, federal_care_credit="0",
                     schedule_2=None, schedule_3=None, other_state=None, other_credits="0", recapture="0", contributions="0", use_tax=None,
                     mandate_penalty=None, withholding="0", estimated_payments="0", real_estate_withholding="0", federal_eitc="0", other_payments="0",
                     underestimating_interest="0", credit_to_estimated="0", schedule_u=None, use_tax_option=1,
                     amended=False, reviewed=False):
    require_state_package("RI")
    if not reviewed:
        raise refuse('State RI Schedules', 'n/a', f"{F} input must be reviewed.", f"{F} input must be reviewed.")
    if amended:
        raise refuse('State RI Schedules', 'n/a', f"{F} amended returns are not supported.", f"{F} amended returns are not supported.")
    if use_tax is None or mandate_penalty is None:
        raise refuse('State RI Schedules', '15a', f"{F} lines 15a use tax and 15b mandate penalty must be entered (enter 0 when none is owed).", f"{F} lines 15a use tax and 15b mandate penalty must be entered (enter 0 when none is owed).")
    if schedule_2 and schedule_3:
        raise refuse('State RI Schedules', 'n/a', f"{F}: complete Schedule II (nonresident) or Schedule III (part-year resident), not both.", f"{F}: complete Schedule II (nonresident) or Schedule III (part-year resident), not both.")
    if other_state and not schedule_3:
        raise refuse('State RI Schedules', 'n/a', f"{F}: the credit for tax paid to another state is for part-year residents with Schedule III.", f"{F}: the credit for tax paid to another state is for part-year residents with Schedule III.")
    n = lambda label, v: nonneg(F, label, v)
    resident = base.compute_ri1040(filing_status=filing_status, federal_agi=federal_agi, exemptions=count(F, "line 6 exemptions", exemptions),
                                   modifications=modifications, claimed_as_dependent=claimed_as_dependent, use_tax="0", mandate_penalty="0", reviewed=True)
    l = {k: resident[k] for k in "12345678"}
    l["23"] = n("line 23", federal_care_credit)
    l["24"] = whole(l["23"] * Decimal("0.25"))
    l["9"] = l["25"] = min(l["8"], l["24"])
    l["10"] = l["8"] - l["9"]
    allocation, sheet = Decimal(1), {}
    if schedule_2:
        a, b = _column(schedule_2, "rhode_island"), _column(schedule_2, "federal")
        total, part = b["12"], a["12"]
        sheet.update({k + "A": v for k, v in a.items()} | {k + "B": v for k, v in b.items()})
    elif schedule_3:
        b, c, d = (_column(schedule_3, k) for k in ("resident", "nonresident", "ri_source"))
        a = {k: b[k] + c[k] for k in b}
        total, part = a["12"], b["12"] + d["12"]
        sheet.update({k + name: v for name, col in zip("ABCD", (a, b, c, d)) for k, v in col.items()})
    if schedule_2 or schedule_3:
        if total != l["3"]:
            raise refuse('State RI Schedules', '12', f"{F} schedule line 12 must equal line 3: {total} is not {l['3']}.", f"{F} schedule line 12 must equal line 3: {total} is not {l['3']}.")
        allocation = ratio(part, total, cap=True)
    l["allocation"] = allocation
    l["11"] = whole(l["10"] * allocation)
    if other_state:
        o = lambda k: nonneg(F, "Schedule III Part 2 " + k, other_state.get(k) or "0")
        s = {"17": l["11"], "18": o("income"), "19": part, "22": o("tax"), "24": o("agi")}
        s["20"] = ratio(s["18"], s["19"], cap=True)
        s["21"], s["25"] = whole(s["17"] * s["20"]), ratio(s["18"], s["24"], cap=True)
        s["26"] = whole(s["22"] * s["25"])
        s["27"] = min(s["17"], s["21"], s["26"])
        l["11"] = s["28"] = s["17"] - s["27"]
        sheet.update(s)
    l["12"] = n("line 12", other_credits)
    l["13a"] = max(ZERO, l["11"] - l["12"])
    l["13b"], l["14"] = n("line 13b", recapture), n("line 14", contributions)
    l["15a"], l["15b"] = n("line 15a", use_tax), n("line 15b", mandate_penalty)
    if schedule_u:
        if l["15a"]:
            raise refuse('State RI Schedules', '15a', f"{F} line 15a: enter Schedule U or the use tax, not both.", f"{F} line 15a: enter Schedule U or the use tax, not both.")
        sheet["use_tax"] = use_tax_schedule_u(schedule_u, option=use_tax_option)
        l["15a"] = sheet["use_tax"]["use_tax"]
    l["16a"] = l["16b"] = l["13a"] + l["13b"] + l["14"] + l["15a"] + l["15b"]
    l["35"] = n("line 35", federal_eitc)
    l["17a"], l["17b"], l["17c"] = n("line 17a", withholding), n("line 17b", estimated_payments), n("line 17c", real_estate_withholding)
    l["17d"] = l["39"] = earned_income_credit(F, federal_eitc, str(allocation))
    l["17e"] = n("line 17e", other_payments)
    l["17f"] = sum((l["17" + k] for k in "abcde"), ZERO)
    l["17g"] = ZERO                              # previously issued overpayments: original returns only
    l["17h"] = l["17f"] - l["17g"]
    l["18b"] = n("line 18b", underestimating_interest)
    over = l["17h"] - l["16b"]
    l["18a"], l["18c"], l["19"] = max(ZERO, -over), max(ZERO, l["18b"] - over), max(ZERO, over - l["18b"])
    l["21"] = n("line 21", credit_to_estimated)
    if l["21"] > l["19"]:
        raise refuse('State RI Schedules', '21', f"{F} line 21 cannot exceed the line 19 overpayment.", f"{F} line 21 cannot exceed the line 19 overpayment.")
    l["20"] = l["19"] - l["21"]
    return {**l, "schedule": sheet, "verification": VERIFICATION, "sources": SOURCES}


def allocate_wages(*, wages, days_outside, sick_days=0, vacation_days=0, other_days=0, days_in_year=365, reviewed=False):
    """RI-1040NR Schedule II Part 2: wages by days worked."""
    require_state_package("RI")
    if not reviewed:
        raise refuse('State RI Schedules', 'n/a', f"{F} input must be reviewed.", f"{F} input must be reviewed.")
    d = lambda label, v: count(F, label, v, 366)
    l = {"1": nonneg(F, "Part 2 line 1", wages), "2": d("line 2", days_in_year), "3": d("line 3", sick_days), "4": d("line 4", vacation_days),
         "5": d("line 5", other_days), "8": d("line 8", days_outside)}
    l["6"] = l["3"] + l["4"] + l["5"]
    l["7"] = l["2"] - l["6"]
    l["9"] = l["7"] - l["8"]
    if l["7"] <= 0 or l["9"] < 0:
        raise refuse('State RI Schedules', 'n/a', f"{F} Part 2: the nonworking and outside days are more than the days in the year.", f"{F} Part 2: the nonworking and outside days are more than the days in the year.")
    l["10"] = ratio(Decimal(l["9"]), Decimal(l["7"]))
    l["11"] = whole(l["1"] * l["10"])
    return {**l, "verification": VERIFICATION, "sources": SOURCES}


def allocate_business(*, income, property=None, payroll=None, sales=None, reviewed=False):
    """RI-1040NR Schedule II Part 3: three-factor percentage; a factor with nothing everywhere is left out."""
    require_state_package("RI")
    if not reviewed:
        raise refuse('State RI Schedules', 'n/a', f"{F} input must be reviewed.", f"{F} input must be reviewed.")
    l, parts = {}, []
    for line, name, factor in (("4", "property", property), ("5", "payroll", payroll), ("6", "sales", sales)):
        here, all_ = (nonneg(F, f"Part 3 {name}", (factor or {}).get(k) or "0") for k in ("rhode_island", "everywhere"))
        if here > all_:
            raise refuse('State RI Schedules', 'n/a', f"{F} Part 3 {name}: Rhode Island cannot be more than everywhere.", f"{F} Part 3 {name}: Rhode Island cannot be more than everywhere.")
        if all_:
            l[line] = ratio(here, all_)
            parts.append(l[line])
    if not parts:
        raise refuse('State RI Schedules', 'n/a', f"{F} Part 3 needs at least one factor.", f"{F} Part 3 needs at least one factor.")
    l["7"] = sum(parts, ZERO)
    l["8"] = ratio(l["7"], Decimal(len(parts)))
    l["amount"] = whole(signed(income) * l["8"])
    return {**l, "verification": VERIFICATION, "sources": SOURCES}


def compute_ri1040h(*, household, persons, property_tax="0", rent="0", rented_land=False, eligible=False, reviewed=False):
    """RI-1040H property tax relief claim."""
    require_state_package("RI")
    f = "Rhode Island RI-1040H"
    if not reviewed:
        raise refuse('State RI Schedules', 'n/a', f"{f} input must be reviewed.", f"{f} input must be reviewed.")
    if not eligible:
        raise refuse('State RI Schedules', 'n/a', f"{f}: questions A to E (domiciled all year, taxed home, taxes current, 65 or disabled, household income limit) must all be yes.", f"{f}: questions A to E (domiciled all year, taxed home, taxes current, 65 or disabled, household income limit) must all be yes.")
    people, allowed = count(f, "line 1f persons", persons), [b.name for b in HOUSEHOLD.boxes]
    if not people:
        raise refuse('State RI Schedules', '1f', f"{f} line 1f persons must be at least 1.", f"{f} line 1f persons must be at least 1.")
    l = {k: ZERO for k in allowed}
    for k, v in household.items():
        if k not in allowed:
            raise refuse('State RI Schedules', 'see message', f"{f} has no entry line {k}.", f"{f} has no entry line {k}.")
        l[k] = signed(v) if k in ("18", "19", "21", "22", "25") else nonneg(f, "line " + k, v)
    l["26"] = sum((l[str(i)] for i in range(14, 26)), ZERO)
    l["28"] = l["26"] - l["27"]
    income = l["32"] = l["28"] + l["29"] + l["30"] + l["31"]
    if income > 40730:
        raise refuse('State RI Schedules', '32', f"{f} line 32: household income over $40,730 is not eligible.", f"{f} line 32: household income over $40,730 is not eligible.")
    l["3"] = Decimal(3 if income < 6991 else 4 if income <= 10480 else 5 if income <= 13970 or (income <= 17460 and people > 1) else 6)
    tax, l["7"] = nonneg(f, "line 2", property_tax), nonneg(f, "line 7", rent)
    if tax and l["7"] and not rented_land:
        raise refuse('State RI Schedules', 'n/a', f"{f}: enter property tax or rent, not both, unless the home is on rented land.", f"{f}: enter property tax or rent, not both, unless the home is on rented land.")
    l["1b"], l["1f"], l["2"] = income, people, tax
    l["4"] = l["10"] = whole(max(ZERO, income) * l["3"] / 100)
    l["8"] = whole(l["7"] * Decimal("0.20"))
    if tax:
        # Homeowners (including a home on rented land: 20% of the rent is added to line 2).
        l["5"] = max(ZERO, tax + (l["8"] if rented_land else ZERO) - l["4"])
        l["6"] = min(Decimal(700), l["5"])
        l["13"] = l["6"]
    if l["7"]:
        l["11"] = max(ZERO, l["8"] - l["10"])
        l["12"] = min(Decimal(700), l["11"])
        if not tax:
            l["13"] = l["12"]
    return {**l, "verification": VERIFICATION, "sources": SOURCES}
