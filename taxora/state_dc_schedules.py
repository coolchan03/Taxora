"""District of Columbia 2025 D-40 Schedules S (Calculations G-1 and J), I, U and H, and booklet Calculations F/D and K.

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet, pages 13-27, 51, 54-58, 60 and 64-66.
  G-1: $15,000 single, separate or dependent; $22,500 head of household; $30,000 joint, widow(er) or separate on the same return; plus
  $2,000 (single, head of household, unmarried dependent) or $1,600 (others) for each 65-or-older or blind box.
  F/D: federal itemized - state and local taxes + real estate taxes + other taxes; DC AGI over $200,000 ($100,000 separate) takes 5% of the
  excess from everything but medical, investment interest and casualty losses.
  K: the smaller of the tax paid to the other state and D-40 line 20 x its income / D-40 line 16.
  Schedule I: A9 = A1 through A8; B16 = B1 through B7a and B8 through B15. Limits: $4,000 a person college savings, $10,000 a person
  disability exclusion with household income under $100,000, $500 and $1,500 a person teacher expenses.
  Schedule U: 1a7 = 1a2 + 4 + 5 + 6 (4 = 3a + 3b + 3c); 1b3 = 1b1 + 1b2; II5 = II1 through II3.
  Schedule H: 20% of rent or the property tax bill, less 3% / 4% / 5% of federal AGI (up to $24,999 / $51,999 / $66,000; 3% up to $90,000 at
  age 70 or older), at most $1,425.
  Childless earned income credit: 7.65% of earned income, at most $649, less 8.48% of the larger of income and AGI over $23,288.
Refused: amounts over a limit, income over $30,941 for the childless credit, AGI over the Schedule H limit, rent and property tax together.
Entered, not computed: Schedules N, ELC and HSR, D-2440, D-2441, the alternative fuel form.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ADDITIONS = form_lines(
    "1 Part-year: adjustments while outside DC; 2 Income averaging distributions, Form 4972; 3 Bonus depreciation and extra section 179; "
    "4 Discrimination award averaged; 5 S corporation deductions; 6 DC unincorporated business losses; 7 Other; 8 Opportunity fund gains deferred")
SUBTRACTIONS = form_lines(
    "1 U.S. Treasury interest and dividends; 2 Disability income exclusion, D-2440; 3 Child's income from Form 8814; 4 Discrimination awards; "
    "5 Excess of DC depreciation; 6 DC college savings plan; 7a Disabled resident exclusion; 7b Annual household AGI; "
    "8 Teacher classroom materials; 9 Teacher tuition and fees; 10 Health professional loan awards; 11 Domestic partner health premiums; "
    "12 Poverty lawyer loan assistance; 13 Other; 14 Military Spouse Residency Relief; 15 DC opportunity fund gains")
ITEMIZED = record(("total", "Schedule A line 17: total itemized"), ("state_local", "Schedule A line 7: state and local taxes deducted"),
                  ("real_estate", "Schedule A line 5b: real estate taxes"), ("other_taxes", "Schedule A line 6: other taxes"),
                  ("not_limited", "Schedule A lines 4, 9 and 15"))
OTHER_STATES = rows(("state", "State", "text"), ("tax", "a. Tax paid to that state"), ("income", "b. Income it taxed, in DC AGI"), limit=4)
FUEL = record(("3a", "Line 3a: private charging, credit"), ("3b", "Line 3b: public charging, credit"), ("3c", "Line 3c: vehicle conversion, credit"))
CONTRIBUTIONS = record(("1", "DC Statehood Delegation Fund"), ("2", "Afterschool programs"), ("3", "Anacostia River cleanup"))
SEPARATE = grid((("a", "a. Federal AGI"), ("b", "b. Additions"), ("d", "d. Subtractions"), ("f", "f. Deduction")),
                ("you", "You"), ("spouse", "Spouse or partner"))
UNMARRIED = ("single", "hoh", "dependent")


def standard_deduction(status, boxes, *, married_dependent=False):
    """Calculation G-1 lines a, f, g and h."""
    require_state_package("DC")
    s = {"a": Decimal(30000 if status in ("mfj", "widowed", "mfs-same") else 22500 if status == "hoh" else 15000), "f": Decimal(boxes)}
    s["g"] = boxes * Decimal(2000 if status in UNMARRIED and not married_dependent else 1600)
    s["h"] = s["a"] + s["g"]
    return s


def itemized(prefix, *, dc_agi, separate, total="0", state_local="0", real_estate="0", other_taxes="0", not_limited="0"):
    """Calculation F, or Calculation D with the amounts of the DC residency period."""
    require_state_package("DC")
    a, b, d, e, g = (nonneg(prefix, "itemized deduction amount", v or "0") for v in (total, state_local, real_estate, other_taxes, not_limited))
    if b > a or g > a:
        raise refuse('State DC Schedules', 'n/a', f"{prefix} itemized deductions: a part cannot be more than the Schedule A total.", f"{prefix} itemized deductions: a part cannot be more than the Schedule A total.")
    f = a - b + d + e
    limit = Decimal(100000 if separate else 200000)
    if dc_agi <= limit:
        return f
    return g + max(ZERO, f - g - whole((dc_agi - limit) * Decimal("0.05")))


def calculation_j(prefix, grid_values, tax):
    """Two taxpayers filing separately on the same return: {row: {you, spouse}} and the tax function."""
    require_state_package("DC")
    s = {}
    for c, name in (("1", "you"), ("2", "spouse")):
        g = lambda row: (grid_values.get(row) or {}).get(name) or "0"
        s["a" + c] = signed(g("a"))
        s["b" + c], s["d" + c], s["f" + c] = (nonneg(prefix, f"Calculation J line {row}", g(row)) for row in "bdf")
        s["c" + c] = s["a" + c] + s["b" + c]
        s["e" + c] = s["c" + c] - s["d" + c]
        s["g" + c] = s["e" + c] - s["f" + c]
        s["h" + c] = tax(str(s["g" + c]))
    s["i"] = s["h1"] + s["h2"]
    return s


def _table(prefix, table, value, start, s):
    allowed = [b.name for b in table.boxes]
    for line, v in value.items():
        if line not in allowed:
            raise refuse('State DC Schedules', 'see message', f"{prefix} has no typed line {line}; use {', '.join(allowed)}.", f"{prefix} has no typed line {line}; use {', '.join(allowed)}.")
        s[start + line] = nonneg(prefix, "line " + line, v)


def schedule_i(prefix, additions, subtractions, *, joint=False):
    require_state_package("DC")
    prefix += " Schedule I"
    s = {}
    _table(prefix, ADDITIONS, additions, "a", s)
    _table(prefix, SUBTRACTIONS, subtractions, "b", s)
    people = 2 if joint else 1
    for line, limit in (("6", 4000), ("7a", 10000), ("8", 500), ("9", 1500)):
        if s.get("b" + line, ZERO) > limit * people:
            raise refuse('State DC Schedules', 'see message', f"{prefix} Calculation B line {line} is limited to ${limit:,} a person.", f"{prefix} Calculation B line {line} is limited to ${limit:,} a person.")
    if s.get("b7a") and not ("b7b" in s and s["b7b"] < 100000):
        raise refuse('State DC Schedules', '7a', f"{prefix} line 7a needs a household adjusted gross income (line 7b) of less than $100,000.", f"{prefix} line 7a needs a household adjusted gross income (line 7b) of less than $100,000.")
    s["a9"] = sum((s.get(f"a{i}", ZERO) for i in range(1, 9)), ZERO)
    s["b16"] = s.get("b7a", ZERO) + sum((s.get(f"b{i}", ZERO) for i in range(1, 16)), ZERO)
    return s


def out_of_state_credit(prefix, row, *, dc_agi, tax):
    """Calculation K for one state."""
    require_state_package("DC")
    paid, income = nonneg(prefix, "Calculation K line a", row.get("tax") or "0"), nonneg(prefix, "Calculation K line b", row.get("income") or "0")
    share = min(Decimal(1), income / dc_agi) if dc_agi > 0 else ZERO
    return min(paid, whole(tax * share))


def schedule_u(prefix, *, dc_agi, tax, other_states=(), fuel=None, housing="0", rental="0", noncustodial="0", child_care="0", contributions=None):
    require_state_package("DC")
    prefix += " Schedule U"
    n = lambda label, v: nonneg(prefix, "line " + label, v or "0")
    s = {}
    if len(other_states or ()) > 4:
        raise refuse('State DC Schedules', 'n/a', f"{prefix} holds four states.", f"{prefix} holds four states.")
    for letter, row in zip("abcd", other_states or ()):
        s["1" + letter] = out_of_state_credit(prefix, row, dc_agi=dc_agi, tax=tax)
    s["2"] = sum(s.values(), ZERO)
    for line in ("3a", "3b", "3c"):
        s[line] = n(line, (fuel or {}).get(line))
    s["4"] = s["3a"] + s["3b"] + s["3c"]
    s["5"], s["6"] = n("5", housing), n("6", rental)
    s["7"] = s["2"] + s["4"] + s["5"] + s["6"]
    s["r1"], s["r2"] = n("1b 1", noncustodial), n("1b 2", child_care)
    s["r3"] = s["r1"] + s["r2"]
    for line in ("1", "2", "3"):
        s["c" + line] = n("II " + line, (contributions or {}).get(line))
    s["c5"] = s["c1"] + s["c2"] + s["c3"]
    return s


def schedule_h(prefix, *, federal_agi, rent="0", property_tax="0", age_70=False):
    require_state_package("DC")
    prefix += " Schedule H"
    agi = max(ZERO, signed(federal_agi))
    paid, bill = nonneg(prefix, "line 2 rent", rent), nonneg(prefix, "line 6 property tax", property_tax)
    if paid and bill:
        raise refuse('State DC Schedules', 'n/a', f"{prefix}: complete Section A (rent) or Section B (property tax), not both.", f"{prefix}: complete Section A (rent) or Section B (property tax), not both.")
    if agi > (90000 if age_70 else 66000):
        raise refuse('State DC Schedules', 'n/a', f"{prefix}: federal AGI is over $66,000 ($90,000 at age 70 or older).", f"{prefix}: federal AGI is over $66,000 ($90,000 at age 70 or older).")
    rate = Decimal("0.03") if age_70 or agi < 25000 else Decimal("0.04") if agi < 52000 else Decimal("0.05")
    base = whole(paid * Decimal("0.20")) if paid else bill
    credit = min(Decimal(1425), max(ZERO, whole(base - agi * rate)))
    return {"1": agi, "2-rent": paid, "2": base, "3": credit} if paid else {"5": agi, "6": base, "7": credit}


def childless_credit(prefix, *, earned_income, federal_agi):
    """The booklet worksheet for filers without a qualifying child, before the part-year share."""
    require_state_package("DC")
    earned, agi = nonneg(prefix, "earned income", earned_income), signed(federal_agi)
    top = max(earned, agi)
    if top > 30941:
        raise refuse('State DC Schedules', 'n/a', f"{prefix}: the earned income credit without a qualifying child needs income of $30,941 or less.", f"{prefix}: the earned income credit without a qualifying child needs income of $30,941 or less.")
    credit = whole(earned * Decimal("0.0765")) if earned < 8484 else Decimal(649)
    return credit if top < 23288 else max(ZERO, whole(credit - (top - 23288) * Decimal("0.0848")))
