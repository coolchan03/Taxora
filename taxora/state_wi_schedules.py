"""Wisconsin 2025 schedules used by Form 1 and Form 1NPR.

Sources (pinned in data/wi-2025-sources-sha256.json): Schedules AD, SB, M, OS, WI-2441 and H with their instructions.
  AD 26 = 1-25, 33 = 27 + 28c + 29c + 30c + 31c + 32d. SB 29 = 1-28, 44 = 30-41 + 42d + 43d, 50 = 45 + 46d + 47d + 48d + 49d.
  M 27 = 1-26, 34 = 28 + 29c + 30c + 31c + 32c + 33c; 63 = 35-62, 78 = 64-74 + 75c + 76c + 77c, 84 = 79 + 80c + 81c + 82c + 83c.
  OS 18 = 11 - 17, 21 = 19 / 20, 23 = 21 x 22, 32 = 30 / 31, 34 = 32 x 33, 38 = the smaller of 34 and 37 (Minnesota, Iowa,
  Illinois and Michigan: 37). Ratios have four places and are at most 1.0000.
  WI-2441 6 = up to $10,000 ($20,000 for two or more persons), 9 = the smallest of 6, 7 and 8, 11 = .35 less .01 for each $2,000 of
  AGI over $15,000 (not below .20), 12 = 9 x 11.
  School property tax credit: the printed renter tables are 2.4% (heat included) or 3% of the middle of each $100 of rent, the
  homeowner table 12% of the middle of each $25 of tax; every printed row was checked. Together at most $300 ($150 separate).
  Schedule H 12c = 12a - $500 a dependent, 15 = 13 + 20% and 25% of rent, 16 = up to $1,460, 17 = Table A, 19 = Table B; the
  tables are 1,460 / 16,620 of the middle of each $115 row over $8,060 and 80% of the middle of each $10 row (all rows checked).
Refused: Schedule OS Part III (tax paid by an entity), more than two states, Schedule H claims that fail questions 1-4.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, detail, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import Box, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RECIPROCAL = ("MN", "IA", "IL", "MI")
ONE = Decimal("1.0000")
_BASE = "8 Expenses paid to related entities; 9 Moving business out of state; 10 Basis differences; "
_CREDITS = ("12 Marital property differences; 13 Farmland preservation credit; 15 Enterprise zone jobs credit; "
            "20 Community rehabilitation credit; 21 Research credits; 22 Manufacturing and agriculture credit; "
            "23 Business development credit; 24 Electronics manufacturing zone credit; 25 Employee college savings credit; ")
AD = form_lines("1 State and municipal interest; 2 Capital gain or loss addition; 3 Nonqualified college savings distributions; "
                "4 Nonqualified ABLE distributions; 5 Federal net operating loss deduction; 6 Lump-sum distributions (Form 4972); "
                "7 Passive foreign investment company excess; " + _BASE + _CREDITS +
                "28a S corporation adjustment; 28b S corporation adjustment; 29a S corporation entity-level tax; "
                "29b S corporation entity-level tax; 30a Partnership or trust adjustment; 30b Partnership or trust adjustment; "
                "31a Partnership entity-level tax; 31b Partnership entity-level tax; 32a Other addition; 32b Other addition; "
                "32c Other addition")
_COMMON = ("{} Medical care insurance; {} Long-term care insurance; {} Tuition and fees; {} Private school tuition; "
           "{} College savings contributions; {} College savings earnings; {} Military retirement; {} Local and state retirement; "
           "{} Federal retirement; {} Railroad retirement; {} Retirement income (credits restricted); "
           "{} $5,000 retirement income (income restricted); {} Active duty pay; {} Combat zone related death; {} Adoption expenses; "
           "{} ABLE account contributions; {} Disability income exclusion; {} Net operating loss; {} Farm loss carryover; "
           "{} Native American income; {} Sale to a related person; {} Federal itemized deduction recoveries; "
           "{} Repayment of income; ")
SB = form_lines("1 State income tax refund; 2 U.S. government interest; 3 Unemployment compensation; 4 Social security; "
                "5 Capital gain or loss subtraction; " + _COMMON.format(*range(6, 29)) +
                "31 Human organ donation; 32 Expenses paid to related entities; 33 Income from a related entity; "
                "34 Legislator's per diem; 35 Sales of certain insurance policies; 36 Physician or psychiatrist grant; "
                "37 Olympic medals and prize money; 38 AmeriCorps education awards; 39 Basis differences; "
                "41 Marital property differences; 42a S corporation charitable gifts; 42b S corporation charitable gifts; "
                "42c S corporation charitable gifts; 43a S corporation adjustment; 43b S corporation adjustment; "
                "43c S corporation adjustment; 46a S corporation entity-level tax; 46b S corporation entity-level tax; "
                "46c S corporation entity-level tax; 47a Partnership or trust adjustment; 47b Partnership or trust adjustment; "
                "47c Partnership or trust adjustment; 48a Partnership entity-level tax; 48b Partnership entity-level tax; "
                "48c Partnership entity-level tax; 49a Other subtraction; 49b Other subtraction; 49c Other subtraction")
M_ADD = form_lines("1 State and municipal interest; 3 Nonqualified college savings distributions; 4 Nonqualified ABLE distributions; "
                   "6 Lump-sum distributions (Form 4972); 7 Passive foreign investment company excess; " + _BASE + _CREDITS +
                   "26 Other income; 29a S corporation adjustment; 29b S corporation adjustment; 30a S corporation entity-level tax; "
                   "30b S corporation entity-level tax; 31a Partnership or trust adjustment; 31b Partnership or trust adjustment; "
                   "32a Partnership entity-level tax; 32b Partnership entity-level tax; 33a Other addition; 33b Other addition")
M_SUB = form_lines("36 U.S. government interest; 37 Unemployment compensation; " + _COMMON.format(*range(40, 63)) +
                   "65 Human organ donation; 66 Expenses paid to related entities; 67 Income from a related entity; "
                   "68 Sales of certain insurance policies; 69 Physician or psychiatrist grant; 70 Olympic medals and prize money; "
                   "71 AmeriCorps education awards; 72 Basis differences; 74 Marital property differences; 75a Other adjustment; "
                   "75b Other adjustment; 76a S corporation charitable gifts; 76b S corporation charitable gifts; "
                   "77a S corporation adjustment; 77b S corporation adjustment; 80a S corporation entity-level tax; "
                   "80b S corporation entity-level tax; 81a Partnership or trust adjustment; 81b Partnership or trust adjustment; "
                   "82a Partnership entity-level tax; 82b Partnership entity-level tax; 83a Other subtraction; 83b Other subtraction")
# table, then (total line, first line, last line, further total lines) in form order; "27" repeats "26" at the top of page 2
_PLANS = {
    "AD": (AD, (("26", 1, 25), ("27", "26"), ("28c", 28, 28), ("29c", 29, 29), ("30c", 30, 30), ("31c", 31, 31), ("32d", 32, 32),
                ("33", "27", "28c", "29c", "30c", "31c", "32d"))),
    "SB": (SB, (("29", 1, 28), ("30", "29"), ("42d", 42, 42), ("43d", 43, 43), ("44p", 31, 41), ("44", "30", "44p", "42d", "43d"),
                ("45", "44"), ("46d", 46, 46), ("47d", 47, 47), ("48d", 48, 48), ("49d", 49, 49),
                ("50", "45", "46d", "47d", "48d", "49d"))),
    "M-ADD": (M_ADD, (("27", 1, 26), ("28", "27"), ("29c", 29, 29), ("30c", 30, 30), ("31c", 31, 31), ("32c", 32, 32),
                      ("33c", 33, 33), ("34", "28", "29c", "30c", "31c", "32c", "33c"))),
    "M-SUB": (M_SUB, (("63", 35, 62), ("64", "63"), ("75c", 75, 75), ("76c", 76, 76), ("77c", 77, 77), ("78p", 65, 74),
                      ("78", "64", "78p", "75c", "76c", "77c"), ("79", "78"), ("80c", 80, 80), ("81c", 81, 81), ("82c", 82, 82),
                      ("83c", 83, 83), ("84", "79", "80c", "81c", "82c", "83c"))),
}
_OS = (("wages", "1: wages"), ("business", "2: business"), ("capital_gain", "3: capital gain"), ("other_gain", "4: other gains"),
       ("pensions", "5: IRAs and pensions"), ("rents", "6: rents, partnerships, S corporations"), ("farm", "7: farm"),
       ("unemployment", "8: unemployment"), ("social_security", "9: social security"), ("other", "10: other income"),
       ("se_tax", "12: half of self-employment tax"), ("se_plans", "13: self-employed plans"),
       ("se_health", "14: self-employed health insurance"), ("ira", "15: IRA deduction"), ("other_adjustments", "16: other adjustments"))
OTHER_STATES = rows(Box("state", "Other state", "text", True), Box("tax", "Line 22: net tax after credits", "text", True),
                    *((k, "Line " + c) for k, c in _OS), ("taxable_to_both", "Line 19, if not line 18"), limit=2)
CHILD_CARE = record(("expenses", "Line 3: 2025 expenses paid"), ("persons", "Qualifying persons"),
                    ("dependent_care_benefits", "Line 4: dependent care benefits"), ("earned_income", "Line 7: your earned income"),
                    ("spouse_earned_income", "Line 8: spouse earned income"), ("federal_agi", "Line 10: Form 1040 line 11"),
                    ("prior_year_credit", "Line 13: Worksheet A"))
SCHOOL = record(("rent_heat_included", "Rent with heat included"), ("rent_heat_not_included", "Rent without heat"),
                ("property_tax", "Property taxes paid on home"))
EIC = record(("children", "Qualifying children"), ("federal_credit", "Federal credit"))
SPOUSES = record(("wages", "Line 1: your wages"), ("business", "Line 2: your self-employment"), ("adjustments", "Line 4: your adjustments"),
                 ("spouse_wages", "Line 1: spouse wages"), ("spouse_business", "Line 2: spouse self-employment"),
                 ("spouse_adjustments", "Line 4: spouse adjustments"))
ITEMIZED = record(("medical", "Line 1: medical and dental"), ("interest", "Line 2: interest paid"), ("charity", "Line 3: gifts to charity"),
                  ("casualty", "Line 4: casualty losses"))
_INCOME = ("8a", "8b", "9a", "9b", "9c", "9d", "9e", "9f", "9g", "9h", "9i", "9j", "11b", "11c", "11d", "11e", "11f", "11g", "11h",
           "11i", "11j")
ENTRY_TABLES = {"household_income": form_lines(
    "8a Wages, interest and dividends, if no return; 8b Other taxable income, if no return; 9a Unemployment; "
    "9b Social security and SSI; 9c Railroad retirement; 9d Pensions, annuities and IRAs; 9e Deferred compensation contributions; "
    "9f IRA and self-employed plan contributions; 9g U.S. and municipal interest; 9h Scholarships, grants, military; "
    "9i Child support and maintenance; 9j Cash public assistance; 11b Workers' compensation and sick pay; "
    "11c Excluded gain on home; 11d Other nontaxable capital gains; 11e Loss carryforwards; 11f Nonresident spouse and other income; "
    "11g Share of entity depreciation; 11h Car depreciation; 11i Other depreciation; 11j Disqualified losses")}
ENTRY_CAPTIONS = {"wisconsin_income": "Line 7: Form 1 line 7 or Form 1NPR line 30", "household_income": "Household income, lines 8a-11j",
                  "insurance_subtraction": "Line 8c: insurance subtraction, if no return", "dependents": "Line 12b: qualifying dependents",
                  "property_taxes": "Line 13: net 2025 property taxes", "rent_heat_included": "Line 14a: rent with heat included",
                  "rent_heat_not_included": "Line 14c: rent without heat", "reduced_amount": "Line 15 from Schedule 3, if used",
                  "age": "Line 1a: your age on December 31, 2025", "spouse_age": "Line 1b: spouse age",
                  "disabled": "Line 1c: you or spouse disabled", "earned_income": "Line 1d: positive earned income",
                  "full_year_resident": "Line 2: resident all year", "claimed_as_dependent": "Line 3: claimed as a dependent",
                  "nursing_home_medicaid": "Line 4: nursing home with medical assistance"}


def ratio(top, bottom):
    require_state_package("WI")
    return ONE if bottom <= 0 or top >= bottom else (max(ZERO, top) / bottom).quantize(ONE)


def income_schedule(prefix, which, value, out):
    """Schedule AD, SB or M lines into `out`; `value` is a typed total or {line: amount}. Returns the total."""
    require_state_package("WI")
    table, plan = _PLANS[which]
    if not isinstance(value, dict):
        return nonneg(prefix, f"Schedule {which} total", value)
    allowed, given = tuple(b.name for b in table.boxes), {}
    detail(prefix, f"Schedule {which}", value, allowed, given)
    out.update(given)
    for line, first, *rest in plan:
        if isinstance(first, int):
            out[line] = sum((v for k, v in given.items() if first <= int(k.rstrip("abc")) <= rest[0]), ZERO)
        else:
            out[line] = sum((out[k] for k in (first, *rest)), ZERO)
    total = out[plan[-1][0]]
    out.pop("44p", None), out.pop("78p", None)
    return total


def school_property(prefix, separate, *, rent_heat_included="0", rent_heat_not_included="0", property_tax="0"):
    """(renter credit, homeowner credit, the two together within the $300 or $150 limit)."""
    require_state_package("WI")
    cap = Decimal(150 if separate else 300)
    mid = lambda v, step: v // step * step + Decimal(step) / 2 if v >= 1 else ZERO
    heat, no_heat = (nonneg(prefix, "rent paid", v) for v in (rent_heat_included, rent_heat_not_included))
    renter = min(cap, sum((min(cap, whole(mid(v, 100) * Decimal(r))) for v, r in ((heat, "0.024"), (no_heat, "0.03"))), ZERO))
    owner = min(cap, whole(mid(nonneg(prefix, "property taxes paid", property_tax), 25) * Decimal("0.12")))
    return renter, owner, min(cap, renter + owner)


def child_care(prefix, joint, *, expenses, persons=1, dependent_care_benefits="0", earned_income="0", spouse_earned_income="0",
               federal_agi="0", prior_year_credit="0"):
    """Schedule WI-2441 lines 3-14; line 14 is the credit."""
    require_state_package("WI")
    n = lambda label, v: nonneg(prefix, "WI-2441 " + label, v)
    people = count(prefix, "WI-2441 qualifying persons", persons)
    if not people:
        raise refuse('State WI Schedules', 'n/a', f"{prefix} WI-2441 needs at least one qualifying person.", f"{prefix} WI-2441 needs at least one qualifying person.")
    l = {"3": n("line 3", expenses), "4": n("line 4", dependent_care_benefits), "13": n("line 13", prior_year_credit)}
    l["5"] = max(ZERO, l["3"] - l["4"])
    l["6"] = min(l["5"], Decimal(10000 if people == 1 else 20000))
    l["7"] = n("line 7", earned_income)
    l["8"] = n("line 8", spouse_earned_income) if joint else l["7"]
    l["9"] = min(l["6"], l["7"], l["8"])
    l["10"] = signed(federal_agi)
    steps = (l["10"] - 15000 + 1999) // 2000 if l["10"] > 15000 else 0
    l["11"] = max(Decimal("0.20"), Decimal("0.35") - Decimal(steps) / 100)
    l["12"] = whole(l["9"] * l["11"])
    l["14"] = l["12"] + l["13"]
    return l


def other_state_tax(prefix, claims, wisconsin_income, wisconsin_tax):
    """Schedule OS lines 1-41; keys end in a or b for the two state columns, and line 41 is the credit."""
    require_state_package("WI")
    if len(claims) > 2:
        raise refuse('State WI Schedules', 'n/a', f"{prefix} Schedule OS takes two states; more need another schedule.", f"{prefix} Schedule OS takes two states; more need another schedule.")
    l, seen = {}, set()
    for c, claim in zip("ab", claims):
        state = str(claim.get("state", "")).strip().upper()
        if len(state) != 2 or not state.isalpha() or state in ("WI", "PR") or state in seen:
            raise refuse('State WI Schedules', 'n/a', f"{prefix} Schedule OS needs a different two-letter state other than Wisconsin for each column.", f"{prefix} Schedule OS needs a different two-letter state other than Wisconsin for each column.")
        seen.add(state)
        given = {i: signed(claim.get(k) or "0") for (k, _), i in zip(_OS, (*range(1, 11), *range(12, 17)))}
        l.update({f"{i}{c}": v for i, v in given.items()})
        l["11" + c] = sum((given[i] for i in range(1, 11)), ZERO)
        l["17" + c] = sum((given[i] for i in range(12, 17)), ZERO)
        l["18" + c] = l["20" + c] = l["11" + c] - l["17" + c]
        both = claim.get("taxable_to_both")
        l["19" + c] = l["30" + c] = l["18" + c] if both in (None, "") else nonneg(prefix, "Schedule OS line 19", both)
        if l["20" + c] <= 0:
            raise refuse('State WI Schedules', 'n/a', f"{prefix} Schedule OS needs the income taxed by {state}.", f"{prefix} Schedule OS needs the income taxed by {state}.")
        l["21" + c] = ratio(l["19" + c], l["20" + c])
        l["21" + c + "-digits"] = l["21" + c] * 10000        # one digit a box; the point is printed
        l["22" + c] = nonneg(prefix, "Schedule OS line 22", claim.get("tax", "0"))
        l["23" + c] = l["35" + c] = l["37" + c] = l["38" + c] = whole(l["21" + c] * l["22" + c])
        if state not in RECIPROCAL:
            l["31" + c], l["33" + c] = wisconsin_income, max(ZERO, wisconsin_tax)
            l["32" + c] = ratio(l["30" + c], wisconsin_income) if wisconsin_income > 0 else ZERO
            l["32" + c + "-digits"] = l["32" + c] * 10000
            l["34" + c] = whole(l["32" + c] * l["33" + c])
            l["38" + c] = min(l["34" + c], l["37" + c])
    l["39"] = l["41"] = sum((l["38" + c] for c in "ab" if "38" + c in l), ZERO)
    return l


def earned_income_credit(prefix, *, children, federal_credit):
    require_state_package("WI")
    kids = count(prefix, "earned income credit qualifying children", children)
    if not kids:
        raise refuse('State WI Schedules', 'n/a', f"{prefix} the Wisconsin earned income credit needs a qualifying child.", f"{prefix} the Wisconsin earned income credit needs a qualifying child.")
    rate = {1: 4, 2: 11}.get(kids, 34)
    return Decimal(rate), whole(nonneg(prefix, "federal earned income credit", federal_credit) * rate / 100)


def typed(l, blind, school, penalty, blind_expenses, school_inputs, retirement):
    """The amounts printed beside the blind worker, school property and retirement penalty lines."""
    require_state_package("WI")
    l[blind + "-expenses"], l[penalty + "-penalty"] = nonneg("Wisconsin", "expenses", blind_expenses), nonneg("Wisconsin", "penalty", retirement)
    for key, name in (("heat", "rent_heat_included"), ("noheat", "rent_heat_not_included"), ("tax", "property_tax")):
        l[f"{school}-{key}"] = nonneg("Wisconsin", name, (school_inputs or {}).get(name) or "0")


def settle(prefix, l, tax_line, paid_line, lines, applied, interest):
    """Overpaid, refund, applied, underpaid, interest and amount owed; interest first reduces an overpayment."""
    require_state_package("WI")
    over, refund, apply, under, charge, owe = lines
    difference = l[paid_line] - l[tax_line]
    l[apply], l[charge] = nonneg(prefix, "line " + apply, applied), nonneg(prefix, "line " + charge, interest)
    l[over], l[under] = max(ZERO, difference - l[charge]), max(ZERO, -difference)
    if l[apply] > l[over]:
        raise refuse('State WI Schedules', 'see message', f"{prefix} line {apply} cannot be more than line {over}.", f"{prefix} line {apply} cannot be more than line {over}.")
    l[refund], l[owe] = l[over] - l[apply], max(ZERO, l[charge] - difference)


def compute_schedule_h(*, wisconsin_income=None, household_income="0", insurance_subtraction="0", dependents=0, property_taxes="0",
                       rent_heat_included="0", rent_heat_not_included="0", reduced_amount=None, age, spouse_age=None, disabled=False,
                       earned_income=False, full_year_resident=False, claimed_as_dependent=False, nursing_home_medicaid=False,
                       reviewed=False):
    """Schedule H (homestead credit). Line 19 goes to Form 1 line 33 or Form 1NPR line 63."""
    require_state_package("WI")
    p = "Wisconsin Schedule H"
    if not reviewed:
        raise refuse('State WI Schedules', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    mine = count(p, "age", age, 130)
    older = max(mine, 0 if spouse_age in (None, "") else count(p, "spouse age", spouse_age, 130))
    for fails, why in ((mine < 18, "the claimant must be at least 18"), (not full_year_resident, "a full-year legal resident only"),
                       (older < 62 and not disabled and not earned_income, "under 62 needs a disability or positive earned income"),
                       (claimed_as_dependent and mine < 62, "a dependent under 62 does not qualify"),
                       (nursing_home_medicaid, "a nursing home resident on medical assistance does not qualify")):
        if fails:
            raise refuse('State WI Schedules', 'n/a', f"{p} homestead credit: {why}.", f"{p} homestead credit: {why}.")
    n = lambda label, v: nonneg(p, "line " + label, v)
    l = {}
    if wisconsin_income is not None:
        l["7"] = signed(wisconsin_income)
        if n("8c", insurance_subtraction) or isinstance(household_income, dict) and {"8a", "8b"} & set(household_income):
            raise refuse('State WI Schedules', '8a', f"{p} lines 8a-8c are only for a household that files no Wisconsin return.", f"{p} lines 8a-8c are only for a household that files no Wisconsin return.")
    others = detail(p, "household income", household_income, _INCOME, l, negative=("8b",))
    if n("8c", insurance_subtraction):
        l["8c"] = -n("8c", insurance_subtraction)
    first = l.get("7", ZERO) + l.get("8c", ZERO)
    l["10"] = first + sum((v for k, v in l.items() if k in _INCOME and int(k.rstrip("abcdefghij")) < 10), ZERO)
    l["11a"] = l["10"]
    l["12a"] = max(ZERO, first + others)
    l["12b"] = Decimal(500 * count(p, "dependents", dependents))
    l["12c"] = max(ZERO, l["12a"] - l["12b"])
    l["13"], l["14a"], l["14c"] = n("13", property_taxes), n("14a", rent_heat_included), n("14c", rent_heat_not_included)
    l["14b"], l["14d"] = whole(l["14a"] * Decimal("0.20")), whole(l["14c"] * Decimal("0.25"))
    l["15"] = l["13"] + l["14b"] + l["14d"] if reduced_amount is None else n("15", reduced_amount)
    l["16"] = min(l["15"], Decimal(1460))
    l["17"] = Decimal(1460)
    if l["12c"] < 24680:
        low = (l["12c"] - 8060) // 115 * 115 if l["12c"] >= 8060 else None
        high = min(low + 115, Decimal(16620)) if low is not None else ZERO
        l["17"] = whole((low + high) / 2 * 1460 / 16620) if low is not None else ZERO
    l["18"] = max(ZERO, l["16"] - l["17"])
    l["19"] = ZERO if not l["18"] else Decimal(10) if l["18"] < 10 else min(Decimal(1168), whole((l["18"] // 10 * 10 + 5) * Decimal("0.8")))
    return l
