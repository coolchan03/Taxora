"""New Mexico 2025 Form PIT-1 (full-year resident).

Sources (pinned in data/nm-2025-sources-sha256.json): "2025 PIT Packet_Final.pdf" (forms and tax rate table) and
"2025pit-1-ins.pdf" (instructions), served by the file widget embedded on tax.newmexico.gov forms page.
Whole dollars (instructions "Round all numbers and enter only whole dollar amounts").
  13 = $4,000 x (qualified dependents - 1), head of household or married filing jointly only.
  14 (worksheet page PIT-1-26): when line 9 is not over $36,667 single / $55,000 joint, surviving spouse or head of
  household / $27,500 separate: ($2,500 - rate x (line 9 - floor)) x exemptions; floors $20,000 / $30,000 /
  $30,000 / $15,000 and rates .15 / .10 / .10 / .20.
  17 = 9 + 10 + 11 - 12 - 13 - 14 - 15 (not below zero).
  18: tax rate table ($100 rows at the midpoint of the printed row) up to $100,000, then the printed over-$100,000
  formulas. The rate brackets used to reproduce the table match its rows (checked 2026-12-22).
  22 = 18 + 19 - 20 - 21; 32 = 24 through 31; 33 = 22 - 32; 38 = 33 + 34 + 36 + 37; 39 = 32 - 22; 42 = 39 - 40 - 41.
Filing status: "1" single, "2" married filing jointly, "3" married filing separately, "4" head of household,
"5" qualifying surviving spouse.
  Part-year, first-year and nonresident: line 18 is the PIT-B line 14 tax. 25 = 25% of the federal earned income credit (25a).
Refused: part-year, first-year and nonresident without that tax, a person claimed as a dependent, unreviewed input, unknown
filing status.
Entered, not computed: lines 10, 11, 12, 15 (PIT-ADJ), 19-21, 24-26, 29-31, 34, 36, 37, 40.
PIT-ADJ, PIT-RC, PIT-CR, PIT-B and the line 20 worksheet are in taxora/state_nm_schedules.py. Not built: penalty and interest.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole
from .diagnostics import refuse

STATUSES = ("1", "2", "3", "4", "5")
RATES = ("0.015", "0.032", "0.043", "0.047", "0.049", "0.059")
FLOORS = {"1": (0, 5500, 16500, 33500, 66500, 210000), "2": (0, 8000, 25000, 50000, 100000, 315000),
          "3": (0, 4000, 12500, 25000, 50000, 157500), "4": (0, 8000, 25000, 50000, 100000, 315000)}
FLOORS["5"] = FLOORS["2"]
# over-$100,000 table: (tax at $100,000, top-rate floor, tax at that floor)
HIGH = {"1": (4356, 210000, 9746), "2": (4087, 315000, 14622), "3": (4492, 157500, 7310), "4": (4087, 315000, 14622)}
HIGH["5"] = HIGH["2"]
# line 14: (income limit, worksheet line 2, worksheet line 4)
EXEMPTION = {"1": (36667, 20000, "0.15"), "2": (55000, 30000, "0.10"), "3": (27500, 15000, "0.20"),
             "4": (55000, 30000, "0.10"), "5": (55000, 30000, "0.10")}


def tax(filing_status, taxable_income):
    """Line 18 (tax rate table)."""
    require_state_package("NM")
    if filing_status not in STATUSES:
        raise refuse('State NM Pit1', 'n/a', "New Mexico PIT-1 filing status must be one of " + ", ".join(STATUSES) + ".", "New Mexico PIT-1 filing status must be one of " + ", ".join(STATUSES) + ".")
    t = amount("New Mexico PIT-1", "line 17", taxable_income)
    if t > 100000:
        base, floor, top = HIGH[filing_status]
        if t > floor:
            return whole(top + (t - floor) * Decimal("0.059"))
        return whole(base + (t - 100000) * Decimal("0.049"))
    if t == 0:
        return ZERO
    # a row is "More than / But not over"; rows are $100 wide except the first two (0-60, 60-100)
    if t <= 100:
        t = Decimal(30) if t <= 60 else Decimal(80)
    else:
        t = (t - 1) // 100 * 100 + 50
    floors = FLOORS[filing_status] + (None,)
    total = ZERO
    for low, high, rate in zip(floors, floors[1:], RATES):
        if t > low:
            total += ((t if high is None else min(t, high)) - low) * Decimal(rate)
    return whole(total)


def compute_pit1(*, filing_status, federal_agi, federal_deduction, exemptions, qualified_dependents=0,
                 salt_addback="0", additions="0", other_deductions="0", lump_sum_tax="0", other_state_credit="0",
                 business_credits="0", rebates="0", working_families_credit="0", refundable_business_credits="0",
                 withholding="0", oil_gas_withholding="0", entity_withholding="0", estimated_payments="0",
                 other_payments="0", estimated_penalty="0", penalty="0", interest="0", contributions="0",
                 carry_to_estimated="0", federal_earned_income_credit="0", claimed_as_dependent=False,
                 part_year_or_nonresident=False, pit_b_tax=None, lump_sum_tax_in_pit_b=False, reviewed=False):
    require_state_package("NM")
    apportioned = pit_b_tax not in (None, "")
    if part_year_or_nonresident and not apportioned:
        raise refuse('State NM Pit1', '14', "New Mexico PIT-1 part-year, first-year and nonresident returns need the PIT-B line 14 tax. Fill PIT-B first.", "New Mexico PIT-1 part-year, first-year and nonresident returns need the PIT-B line 14 tax. Fill PIT-B first.")
    check_common("New Mexico PIT-1", reviewed=reviewed, part_year_or_nonresident=False,
                 filing_status=filing_status, statuses=STATUSES)
    if claimed_as_dependent:
        raise refuse('State NM Pit1', 'n/a', "New Mexico PIT-1 returns of a person claimed as a dependent are not supported.", "New Mexico PIT-1 returns of a person claimed as a dependent are not supported.")
    n = count("New Mexico PIT-1", "exemptions", exemptions)
    d = count("New Mexico PIT-1", "qualified_dependents", qualified_dependents)
    a = lambda label, v: amount("New Mexico PIT-1", label, v)
    l = {"9": signed(federal_agi), "10": a("line 10", salt_addback), "11": a("line 11", additions),
         "12": a("line 12", federal_deduction), "15": a("line 15", other_deductions)}
    l["13"] = Decimal(4000 * max(0, d - 1)) if filing_status in ("2", "4") else ZERO
    limit, floor, rate = EXEMPTION[filing_status]
    l["14"] = ZERO
    if l["9"] <= limit:
        l["14"] = max(ZERO, 2500 - whole(max(ZERO, l["9"] - floor) * Decimal(rate))) * n
    l["17"] = max(ZERO, l["9"] + l["10"] + l["11"] - l["12"] - l["13"] - l["14"] - l["15"])
    l["18"] = a("line 18 from PIT-B", pit_b_tax) if apportioned else tax(filing_status, str(l["17"]))
    l["19"], l["20"], l["21"] = (a("line 19", lump_sum_tax), a("line 20", other_state_credit),
                                 a("line 21", business_credits))
    if lump_sum_tax_in_pit_b and not apportioned:
        raise refuse('State NM Pit1', '19', "New Mexico PIT-1 line 19 can be left out of line 22 only when line 18 comes from PIT-B.", "New Mexico PIT-1 line 19 can be left out of line 22 only when line 18 comes from PIT-B.")
    l["22"] = l["23"] = max(ZERO, l["18"] + (ZERO if lump_sum_tax_in_pit_b else l["19"]) - l["20"] - l["21"])
    l["25a"] = a("line 25a", federal_earned_income_credit)
    if l["25a"]:
        if a("line 25", working_families_credit):
            raise refuse('State NM Pit1', '25', "New Mexico PIT-1 line 25: enter the federal earned income credit or the working families credit, not both.", "New Mexico PIT-1 line 25: enter the federal earned income credit or the working families credit, not both.")
        working_families_credit = str(whole(l["25a"] * Decimal("0.25")))
    payments = {"24": rebates, "25": working_families_credit, "26": refundable_business_credits, "27": withholding,
                "28": oil_gas_withholding, "29": entity_withholding, "30": estimated_payments, "31": other_payments}
    for line, value in payments.items():
        l[line] = a("line " + line, value)
    l["32"] = sum((l[line] for line in payments), ZERO)
    l["33"] = max(ZERO, l["22"] - l["32"])
    l["34"], l["36"], l["37"] = a("line 34", estimated_penalty), a("line 36", penalty), a("line 37", interest)
    l["38"] = l["33"] + l["34"] + l["36"] + l["37"]
    l["39"] = max(ZERO, l["32"] - l["22"])
    l["40"], l["41"] = a("line 40", contributions), a("line 41", carry_to_estimated)
    if l["40"] + l["41"] > l["39"]:
        raise refuse('State NM Pit1', '40', "New Mexico PIT-1 lines 40 and 41 cannot exceed the line 39 overpayment.", "New Mexico PIT-1 lines 40 and 41 cannot exceed the line 39 overpayment.")
    l["42"] = l["39"] - l["40"] - l["41"]
    return l
