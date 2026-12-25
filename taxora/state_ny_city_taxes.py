"""New York 2025 city resident-status, Yonkers and commuter (MCTMT) taxes: Forms IT-360.1 and Y-203 and the IT-201 worksheets.

Sources (pinned in data/ny-2025-sources-sha256.json): IT-360.1, IT-360.1-I, Y-203, Y-203-I, IT-201-I (2025).
  compute_it3601: part-year New York City resident tax (Parts 1, 3, 4) and part-year Yonkers surcharge (Part 5). The
  standard deduction and $1,000 dependent exemptions are prorated by full months; the City rate schedule (not the
  table) applies; the City household credit is prorated by months / 12. Columns: "1" = all sources, "1b" = City
  resident period, "1c" = Yonkers resident period.
  compute_y203: Yonkers nonresident earnings tax, 0.5% after the exclusion table, with Schedules A and C.
  yonkers_resident_surcharge: IT-201 line 55 worksheet, 16.75% of State tax after the refundable credits.
  mctmt: 0.60% (Zone 1) and 0.34% (Zone 2) of net earnings when the zone's amount is over $50,000.
Refused: unreviewed input, unknown status, months outside 1-12, a column that is not all from column A, an itemized
deduction for the City period (Part 2 of IT-360.1 must be done by hand and entered as line 36).
Entered, not computed: lump-sum taxes (lines 51, 52), UBT credit (line 54), accumulation credit, Part 5 credit totals.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import form_lines, ZERO, count, gate_inputs, nonneg, ratio, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES, _CITY, _STANDARD, _exact, _group, city_household_credit
from .diagnostics import refuse

_INCOME = tuple(str(i) for i in range(1, 16))
_ENTRY = _INCOME + ("17", "19")


def _column(prefix, title, amounts, suffix):
    amounts = dict(amounts or {})
    unknown = set(map(str, amounts)) - set(_ENTRY)
    if unknown:
        raise refuse('State NY City Taxes', '1', f"{prefix} {title} has no line {sorted(unknown)[0]}; enter lines 1-15, 17 and 19.", f"{prefix} {title} has no line {sorted(unknown)[0]}; enter lines 1-15, 17 and 19.")
    out = {k + suffix: signed(amounts.get(k, "0")) for k in _ENTRY}
    out["16" + suffix] = sum((out[k + suffix] for k in _INCOME), ZERO)
    out["18" + suffix] = out["16" + suffix] - out["17" + suffix]
    out["20" + suffix] = out["18" + suffix] + out["19" + suffix]
    return out
_COLUMN = form_lines(
    "1 Wages; 2 Taxable interest; 3 Dividends; 4 State refunds; 5 Alimony received; 6 Business "
    "income (loss); 7 Capital gain (loss); 8 Other gains (losses); 9 Taxable IRA distributions; 10 "
    "Taxable pensions and annuities; 11 Rents, royalties, partnerships, S corporations; 12 Farm "
    "income (loss); 13 Unemployment compensation; 14 Taxable social security; 15 Other income; 17 "
    "Federal adjustments; 19 New York modifications")
ENTRY_TABLES = {
    "all_sources": _COLUMN,
    "nyc_resident_period": _COLUMN,
    "yonkers_resident_period": _COLUMN,
}
ENTRY_CAPTIONS = {
    "all_sources": "Column A: total from all sources",
    "nyc_resident_period": "New York City resident period",
    "yonkers_resident_period": "Yonkers resident period",
}


def compute_it3601(*, filing_status, all_sources, nyc_resident_period=None, yonkers_resident_period=None,
                   nyc_months=0, claimed_dependent=False, dependents=0, itemized_line_36=None, gifts_trust="0",
                   accumulation_credit="0", lump_sum_taxes="0", ubt_credit="0", state_full_year=True,
                   state_taxes="0", state_credits="0", state_base_tax="0", state_nonrefundable_credits="0",
                   state_other_taxes="0", state_refundable_credits="0", nyc_school_credit="0", reviewed=False):
    """One spouse's columns when only one changed residence; file a second form for the other spouse."""
    require_state_package("NY")
    p = "New York IT-360.1"
    gate_inputs(p, reviewed, False)
    status(p, filing_status, STATUSES)
    if claimed_dependent and filing_status in ("mfj", "widowed"):
        raise refuse('State NY City Taxes', 'n/a', f"{p} a claimed filer on a joint return is not supported.", f"{p} a claimed filer on a joint return is not supported.")
    if not nyc_resident_period and not yonkers_resident_period:
        raise refuse('State NY City Taxes', 'n/a', f"{p} needs a New York City or a Yonkers resident-period column.", f"{p} needs a New York City or a Yonkers resident-period column.")
    n = lambda label, v: nonneg(p, "line " + label, v)
    deps = count(p, "line 41", dependents)
    l = _column(p, "column A", all_sources, "")
    if nyc_resident_period:
        months = count(p, "line 39", nyc_months, 12)
        if not months:
            raise refuse('State NY City Taxes', '39', f"{p} line 39 must be 1 to 12 full months.", f"{p} line 39 must be 1 to 12 full months.")
        l.update(_column(p, "column B", nyc_resident_period, "b"))
        l["39"] = Decimal(months)
        l["40"] = whole(Decimal(1000 * months) / 12)
        l["41"] = Decimal(deps)
        l["42"] = l["40"] * deps
        l["43"] = l["20b"] + n("43 gifts", gifts_trust)
        standard = Decimal(3100 if claimed_dependent else _STANDARD[filing_status])
        l["44"] = whole(standard * months / 12)
        if itemized_line_36 is not None:
            l["36"] = l["44"] = n("36", itemized_line_36)
        l["45"] = max(ZERO, l["43"] - l["44"])
        l["46"] = l["42"]
        l["47"] = max(ZERO, l["45"] - l["46"])
        l["48"] = whole(_exact(l["47"], _CITY[_group(filing_status)]))
        household = ZERO
        if not claimed_dependent:
            household = city_household_credit(filing_status=filing_status, federal_agi=str(l["18"]), dependents=deps)
        l["49"] = whole(household * months / 12) + n("49", accumulation_credit)
        l["50"] = max(ZERO, l["48"] - l["49"])
        l["51-52"] = n("51-52", lump_sum_taxes)
        l["53"] = l["50"] + l["51-52"]
        l["54"] = n("54", ubt_credit)
        l["55"] = max(ZERO, l["53"] - l["54"])
    if yonkers_resident_period:
        l.update(_column(p, "column C", yonkers_resident_period, "c"))
        share = ratio(l["20c"], l["20"])
        l["73" if state_full_year else "73b"] = share                 # the form has one box per residency column
        if state_full_year:
            l["56"], l["64"] = n("56", state_taxes), n("57-63", state_credits)
            l["65"] = max(ZERO, l["56"] - l["64"])
            l["74"] = whole(l["65"] * share)
            l["77"] = whole(l["74"] * Decimal("0.1675"))
        else:
            l["66"], l["67"] = n("66", state_base_tax), n("67", state_nonrefundable_credits)
            l["68"] = max(ZERO, l["66"] - l["67"])
            l["69"] = n("69", state_other_taxes)
            l["70"] = l["68"] + l["69"]
            l["71"], l["71b"] = n("71", state_refundable_credits), n("71b", nyc_school_credit)
            l["71c"] = l["71"] + l["71b"]
            l["72"] = max(ZERO, l["70"] - l["71c"])
            l["75"] = whole(l["72"] * share)
            l["77"] = whole(l["75"] * Decimal("0.1675"))
    return l


def work_days(prefix, *, total_days, nonworking_days, days_worked_outside, days_at_home, wages):
    """Wage allocation by days (IT-203-B Schedule A, Y-203 Schedule A). Days at home count as days in the state or city."""
    require_state_package("NY")
    total, off = count(prefix, "total days", total_days, 366), count(prefix, "nonworking days", nonworking_days, 366)
    outside, home = count(prefix, "days outside", days_worked_outside, 366), count(prefix, "days at home", days_at_home, 366)
    worked = total - off
    if worked <= 0 or outside > worked or home > outside:
        raise refuse('State NY City Taxes', 'n/a', f"{prefix} the day counts do not agree: nonworking days must leave days worked, days outside "
                         "cannot exceed days worked, and days at home cannot exceed days outside.", f"{prefix} the day counts do not agree: nonworking days must leave days worked, days outside "
                         "cannot exceed days worked, and days at home cannot exceed days outside.")
    inside = worked - (outside - home)
    share = (Decimal(inside) / worked).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    pay = nonneg(prefix, "wages", wages)
    return {"worked": Decimal(worked), "outside": Decimal(outside - home), "inside": Decimal(inside), "share": share,
            "wages": pay, "allocated": whole(pay * share)}


def compute_y203(*, wages="0", net_earnings="0", start_up_ny_wages="0", nonresident_months=12, total_days=None,
                 nonworking_days=0, days_worked_outside=0, days_at_home=0, wages_to_allocate="0", property_total="0",
                 property_yonkers="0", payroll_total="0", payroll_yonkers="0", gross_income_total="0",
                 gross_income_yonkers="0", net_earnings_to_allocate=None, reviewed=False):
    require_state_package("NY")
    p = "Yonkers Y-203"
    gate_inputs(p, reviewed, False)
    n = lambda label, v: nonneg(p, "line " + label, v)
    months = count(p, "months of nonresidence", nonresident_months, 12)
    if not months:
        raise refuse('State NY City Taxes', 'n/a', f"{p} needs 1 to 12 months of Yonkers nonresidence.", f"{p} needs 1 to 12 months of Yonkers nonresidence.")
    l = {"1": n("1", wages)}
    if total_days is not None:
        d = work_days(p + " Schedule A", total_days=total_days, nonworking_days=nonworking_days,
                      days_worked_outside=days_worked_outside, days_at_home=days_at_home, wages=wages_to_allocate)
        l.update({"7": Decimal(total_days), "13": Decimal(nonworking_days), "14": d["worked"], "17": d["outside"],
                  "15": Decimal(days_worked_outside), "16": Decimal(days_at_home), "18": d["inside"], "19": d["worked"],
                  "20": d["share"], "21": d["wages"], "22": d["allocated"]})
        l["1"] += l["22"]
    l["2"] = max(ZERO, signed(net_earnings))
    if net_earnings_to_allocate is not None:
        percents = []
        for line, name, whole_amount, inside in (("26", "property", property_total, property_yonkers),
                                                 ("27", "payroll", payroll_total, payroll_yonkers),
                                                 ("28", "gross income", gross_income_total, gross_income_yonkers)):
            total, part = n(line + " " + name, whole_amount), n(line + " " + name, inside)
            if part > total:
                raise refuse('State NY City Taxes', 'see message', f"{p} line {line}: the Yonkers amount cannot exceed the total.", f"{p} line {line}: the Yonkers amount cannot exceed the total.")
            if total:
                l[line] = ratio(part, total) * 100
                percents.append(l[line])
        if not percents:
            raise refuse('State NY City Taxes', 'n/a', f"{p} Schedule C needs at least one factor.", f"{p} Schedule C needs at least one factor.")
        l["29"] = sum(percents, ZERO)
        l["30"] = (l["29"] / len(percents)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l["31"] = max(ZERO, signed(net_earnings_to_allocate))
        l["32"] = whole(l["31"] * l["30"] / 100)
        l["2"] += l["32"]
    l["3"] = l["1"] + l["2"]
    l["3a"] = n("3a", start_up_ny_wages)
    if l["3a"] > l["3"]:
        raise refuse('State NY City Taxes', '3a', f"{p} line 3a cannot exceed line 3.", f"{p} line 3a cannot exceed line 3.")
    l["3b"] = l["3"] - l["3a"]
    year = next((e for top, e in ((10000, 3000), (20000, 2000), (30000, 1000)) if l["3b"] <= top), 0)
    l["4"] = whole(Decimal(year * months) / 12)
    l["5"] = max(ZERO, l["3b"] - l["4"])
    l["6"] = whole(l["5"] * Decimal("0.005"))
    return l


def yonkers_resident_surcharge(*, line_46, child_credit="0", care_credit="0", eitc="0", noncustodial_eic="0",
                               property_credit="0", college_credit="0", nyc_school_credits="0", att_line_13="0",
                               star_reconciliation="0"):
    """IT-201 line 55 worksheet, full-year Yonkers residents."""
    require_state_package("NY")
    p = "New York IT-201 line 55 worksheet"
    credits = sum((nonneg(p, k, v) for k, v in (
        ("b", child_credit), ("c", care_credit), ("d", eitc), ("e", noncustodial_eic), ("f", property_credit),
        ("g", college_credit), ("h", nyc_school_credits), ("i", att_line_13))), ZERO)
    credits -= nonneg(p, "k", star_reconciliation)
    return whole(max(ZERO, nonneg(p, "a", line_46) - credits) * Decimal("0.1675"))


def mctmt(*, zone_1_net_earnings="0", zone_2_net_earnings="0"):
    """One person's lines 54a-54e. A joint return adds the two spouses' bases that are over the limit."""
    require_state_package("NY")
    one, two = (nonneg("New York MCTMT", k, v) for k, v in (("Zone 1 net earnings", zone_1_net_earnings),
                                                            ("Zone 2 net earnings", zone_2_net_earnings)))
    l = {"54a": one if one > 50000 else ZERO, "54b": two if two > 50000 else ZERO}
    l["54c"], l["54d"] = whole(l["54a"] * Decimal("0.0060")), whole(l["54b"] * Decimal("0.0034"))
    l["54e"] = l["54c"] + l["54d"]
    return l
