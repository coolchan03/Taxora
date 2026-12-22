"""Illinois 2025 Form IL-1040 (full-year resident): lines 1-41.

Sources (pinned in data/il-2025-sources-sha256.json): il-1040.pdf (IL-1040, R-12/25) and il-1040-instr.pdf (2025 instructions).
  4 = 1 + 2 + 3; 8 = 5 + 6 + 7; 9 = 4 - 8; 10 = 10a + 10b + 10c + 10d; 11 = 9 - 10, not below zero; 12 = 4.95% of line 11.
  Line 10a (instructions Line 10 chart): $2,850 per taxpayer ($5,700 joint). A taxpayer claimed as a dependent loses the $2,850 when base
  income exceeds $2,850 (on a joint return: one claimed, base above $2,850 leaves $2,850; both claimed, base above $5,700 leaves zero).
  10b, 10c: $1,000 per 65-or-older or legally blind box. Line 10 is zero when federal AGI exceeds $500,000 (joint) or $250,000 (others).
  14 = 12 + 13; 18 = 15 + 16 + 17, not above 14; 19 = 14 - 18; 23 = 19 + 20 + 21 + 22; 24 = 23; 31 = lines 25-30; 32/33 = the difference;
  36 = 34 + 35; 37 = 32 - 36 when positive; 40 = 37 - 38; 41 = amount owed.
  Rounding (instructions "Should I round?"): under 50 cents drops, 50 and over rounds up.
Refused (ValueError): part-year and nonresident (Schedule NR), a line 16 credit above the federal AGI limit, credits above line 14 are limited by
the form (line 18), negative amounts other than federal AGI, unknown filing status, line 38 above line 37, unreviewed input.
Entered, not computed: Schedule M lines 3 and 7, Schedule IL-E/EITC lines 10d, 29 and 30, Schedules CR, ICR, 1299-C, 4255, use tax (line 21),
payments, penalty (line 34), donations.
Not built: those schedules, the UT worksheet, Schedule NR.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal(0)
RATE = Decimal("0.0495")
EXEMPTION = Decimal(2850)
BOX = Decimal(1000)
STATUSES = ("single", "mfj", "mfs", "widowed", "hoh")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise ValueError(f"Illinois IL-1040 {label} cannot be negative.")
    return m


def exemption_allowance(*, filing_status, federal_agi, base_income, claimed_as_dependent=0, age_65_boxes=0,
                        blind_boxes=0, dependents_amount="0"):
    require_state_package("IL")
    if filing_status not in STATUSES:
        raise ValueError("Illinois IL-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    people = 2 if filing_status == "mfj" else 1
    for n, label in ((claimed_as_dependent, "line C boxes"), (age_65_boxes, "line 10b boxes"), (blind_boxes, "line 10c boxes")):
        if type(n) is not int or not 0 <= n <= people:
            raise ValueError(f"Illinois IL-1040 {label} must be 0 to {people}.")
    agi, base = _w(money(federal_agi)), _w(money(base_income))
    dep = _a("line 10d", dependents_amount)
    a = EXEMPTION * people
    if claimed_as_dependent and base > EXEMPTION * claimed_as_dependent:
        a -= EXEMPTION * claimed_as_dependent
    out = {"10a": a, "10b": BOX * age_65_boxes, "10c": BOX * blind_boxes, "10d": dep}
    if agi > (500000 if filing_status == "mfj" else 250000):
        out = dict.fromkeys(out, ZERO)
    out["10"] = sum(out.values(), ZERO)
    return out


def compute_il1040(*, filing_status, federal_agi, tax_exempt_interest="0", additions="0", retirement_social_security="0",
                   il_refund="0", other_subtractions="0", claimed_as_dependent=0, age_65_boxes=0, blind_boxes=0,
                   dependents_amount="0", recapture="0", other_state_credit="0", icr_credit="0", credit_1299c="0",
                   household_employment_tax="0", use_tax=None, surcharges="0", withholding="0", estimated_payments="0",
                   pass_through_withholding="0", pte_credit="0", eitc="0", child_tax_credit="0", penalty="0",
                   donations="0", refund_requested=None, part_year_or_nonresident=False, reviewed=False):
    require_state_package("IL")
    if not reviewed:
        raise ValueError("Illinois IL-1040 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Illinois IL-1040 part-year and nonresident returns (Schedule NR) are not supported.")
    if use_tax is None:
        raise ValueError("Illinois IL-1040 line 21 use tax must be entered (enter 0 when none is owed).")
    if filing_status not in STATUSES:
        raise ValueError("Illinois IL-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    l = {"1": _w(money(federal_agi)), "2": _a("line 2", tax_exempt_interest), "3": _a("line 3", additions)}
    l["4"] = l["1"] + l["2"] + l["3"]
    l["5"], l["6"] = _a("line 5", retirement_social_security), _a("line 6", il_refund)
    l["7"] = _a("line 7", other_subtractions)
    l["8"] = l["5"] + l["6"] + l["7"]
    l["9"] = l["4"] - l["8"]
    ex = exemption_allowance(filing_status=filing_status, federal_agi=federal_agi, base_income=str(l["9"]),
                             claimed_as_dependent=claimed_as_dependent, age_65_boxes=age_65_boxes,
                             blind_boxes=blind_boxes, dependents_amount=dependents_amount)
    l.update(ex)
    l["11"] = max(ZERO, l["9"] - l["10"])
    l["12"] = _w(l["11"] * RATE)
    l["13"] = _a("line 13", recapture)
    l["14"] = l["12"] + l["13"]
    l["15"], l["16"] = _a("line 15", other_state_credit), _a("line 16", icr_credit)
    l["17"] = _a("line 17", credit_1299c)
    if l["16"] and l["1"] > (500000 if filing_status == "mfj" else 250000):
        raise ValueError("Illinois IL-1040 line 16 Schedule ICR credit is not allowed above the federal AGI limit.")
    l["18"] = min(l["14"], l["15"] + l["16"] + l["17"])
    l["19"] = l["14"] - l["18"]
    l["20"], l["21"], l["22"] = _a("line 20", household_employment_tax), _a("line 21", use_tax), _a("line 22", surcharges)
    l["23"] = l["19"] + l["20"] + l["21"] + l["22"]
    l["24"] = l["23"]
    for line, value in (("25", withholding), ("26", estimated_payments), ("27", pass_through_withholding),
                        ("28", pte_credit), ("29", eitc), ("30", child_tax_credit)):
        l[line] = _a(f"line {line}", value)
    l["31"] = sum((l[str(n)] for n in range(25, 31)), ZERO)
    l["32"], l["33"] = max(ZERO, l["31"] - l["24"]), max(ZERO, l["24"] - l["31"])
    l["34"], l["35"] = _a("line 34", penalty), _a("line 35", donations)
    l["36"] = l["34"] + l["35"]
    l["37"] = max(ZERO, l["32"] - l["36"])
    l["38"] = l["37"] if refund_requested is None else _a("line 38", refund_requested)
    if l["38"] > l["37"]:
        raise ValueError("Illinois IL-1040 line 38 refund cannot exceed the line 37 overpayment.")
    l["40"] = l["37"] - l["38"]
    l["41"] = l["33"] + l["36"] if l["33"] else max(ZERO, l["36"] - l["32"])
    return l
