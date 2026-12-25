"""Iowa 2025 schedules used by the IA 1040: Schedule 1, IA 126, IA 130 and the school district surtax table.

Sources (pinned in data/ia-2025-sources-sha256.json): IA 1040 pages 5-6 (media/4400), expanded instructions (media/4435), IA 126 (media/4385),
IA 130 (media/4383), Iowa Surtax Rates 41-027 for 2025 (media/4382; all 738 printed rows are in data/ia-2025-surtax.json).
  Schedule 1: 12 = 1-11 in each column; 13 = 12A - 12B; 20 = -(14-19); 21 = 13 + 20.
  IA 126: 13 = 1-12; 15 = Schedule 1 line 13 less line 10; 16 = 14 + 15; 26 = 17-25; 27 = 13 - 26B; 28 = 16 - 26A;
  29 = 27 / 28 as a percent to four places, 0 to 100; 30 = 100 - 29; 33 = IA 1040 line 5 - line 11, or line 12 after the reduction worksheet;
  34 = 33 x 30. Iowa net income under $1,000 without lump-sum tax: exempt, line 30 is 100% (instructions, line 27).
  IA 130: 13 = 1-12; 16 = IA 1040 line 1a + 15, or IA 126 line 13 for a part-year resident; 17 = 13 / 16 (at most 100%); 19 = 17 x IA 1040 line 14;
  22 = 20 + 21; residents 23 = the smaller of 19 and 22; part-year 25 = 13 / 24, 26 = 22 x 25, 27 = the smaller of 19 and 26.
Refused: negative amounts on lines that take none, a district that the table does not list in that county.
Entered, not computed: which income is from Iowa, the other state's tax, IA 100, 124, 125 and 4562A amounts.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path

from taxora._state_lines import ZERO, detail, form_lines, nonneg, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

HUNDRED = Decimal(100)
_INCOME = ("1 Wages; 2 Taxable interest; 3 Ordinary dividends; 4 Alimony received; 5 Business income (loss); 6 Capital gain (loss); "
           "7 Other gains (losses); 8 Rents, partnerships, estates; 9 Farm income (loss); 10 Unemployment; 11 Gambling winnings; "
           "12 Other income, depreciation adjustment")
_LOSS = ("5", "6", "7", "8", "9", "12")
_INCOME_LINES = tuple(str(i) for i in range(1, 13))
_MODIFY = ("1 Interest; 2 Dividends; 3 Partnership, S corporation, fiduciary; 4 Military retirement; 5 Social Security; 6 Active duty pay; "
           "7 IRA, pension, railroad retirement; 8 Railroad unemployment; 9 Bonus depreciation, section 179; 10 Federal NOL before 2023 (IA 124); "
           "11 Other income")
_DEDUCT = ("14 College Savings Iowa, Advisor 529; 15 Health insurance; 16 Iowa capital gain (IA 100); 17 Iowa NOL before 2023 (IA 124); "
           "18 Farm tenancy (IA 125); 19 Other adjustments")
_ADJUST = ("17 IRA, Keogh, SEP; 18 Half of self-employment tax; 19 Health insurance; 20 Early withdrawal penalty; 21 Alimony paid; "
           "22 529 plans, if not from Schedule 1; 23 Capital gain deduction, if not from Schedule 1; 24 Farm tenancy, if not from Schedule 1; 25 Other")
ADDITIONS = form_lines("; ".join(m for m in _MODIFY.split("; ") if m.split()[0] in ("1", "2", "3", "9", "10", "11")))
SUBTRACTIONS = form_lines("; ".join(m for m in _MODIFY.split("; ") if m.split()[0] != "10"))
DEDUCTIONS = form_lines(_DEDUCT)
IOWA_INCOME, ADJUSTMENTS = form_lines(_INCOME), form_lines(_ADJUST)
OTHER_STATES = grid(tuple((b.name, b.caption) for b in form_lines(_INCOME + "; 20 Tax you paid; 21 Tax your pass-through entity or fund paid; "
                                                                         "24 All income it taxed (part-year)").boxes),
                    ("a", "First jurisdiction"), ("b", "Second"), ("c", "Third"))


def percent(top, bottom):
    require_state_package("IA")
    if top <= 0:
        return ZERO
    if bottom <= 0:
        return HUNDRED
    return min(HUNDRED, (top * 100 / bottom).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


@lru_cache(maxsize=1)
def _table():
    return json.loads((Path(__file__).resolve().parent.parent / "data" / "ia-2025-surtax.json").read_text())


def surtax_rate(prefix, county, district):
    """Percent for a county (name or number) and a school district (number or name)."""
    require_state_package("IA")
    table, county, district = _table(), str(county).strip().lower(), str(district).strip().lower()
    c = next((k for k, name in table["counties"].items() if county in (k, k.lstrip("0"), name.lower())), None)
    if c is None:
        raise refuse('State IA Schedules', '19', f"{prefix} line 19: {county or 'blank'} is not an Iowa county name or number.", f"{prefix} line 19: {county or 'blank'} is not an Iowa county name or number.")
    d = next((k for k in table["rates"][c] if district in (k, k.lstrip("0"), table["districts"][k].lower())), None)
    if d is None:
        choices = ", ".join(f"{k} {table['districts'][k]}" for k in table["rates"][c])
        raise refuse('State IA Schedules', '19', f"{prefix} line 19: the surtax table for {table['counties'][c]} County lists {choices}.", f"{prefix} line 19: the surtax table for {table['counties'][c]} County lists {choices}.")
    return Decimal(table["rates"][c][d])


def schedule_1(prefix, additions, subtractions, deductions):
    require_state_package("IA")
    s = {}
    for c, v, table in (("a", additions, ADDITIONS), ("b", subtractions, SUBTRACTIONS)):
        s["12" + c] = detail(prefix, "Schedule 1 column " + c.upper(), v or {}, tuple(b.name for b in table.boxes), s, c)
    s["13"] = s["12a"] - s["12b"]
    s["20"] = -detail(prefix, "Schedule 1 deductions", deductions or {}, tuple(str(i) for i in range(14, 20)), s)
    s["21"] = s["13"] + s["20"]
    return s


def _income(prefix, form, amounts, s):
    if not isinstance(amounts, dict):
        raise refuse('State IA Schedules', 'n/a', f"{prefix}: enter the {form} income by line.", f"{prefix}: enter the {form} income by line.")
    return detail(prefix, form, amounts, _INCOME_LINES, s, "", _LOSS)


def ia126(prefix, *, iowa_income, all_adjustments, iowa_adjustments, one, total_income, tax_after_credits, credits, tax, lump_sum, spouse_iowa="0"):
    require_state_package("IA")
    s = {}
    s["13"] = _income(prefix, "IA 126", iowa_income or {}, s)
    s["14"], s["15"] = total_income, one["13"] - one.get("10a", ZERO)
    s["16"] = s["14"] + s["15"]
    lines = tuple(str(i) for i in range(17, 26))
    for c, given in (("a", all_adjustments), ("b", iowa_adjustments)):
        detail(prefix, "IA 126 adjustments", given or {}, lines, s, c)
        for line, source in (("22", "14"), ("23", "16"), ("24", "18")):
            if source in one:
                s.setdefault(line + c, one[source])
        s["26" + c] = sum((s.get(line + c, ZERO) for line in lines), ZERO)
    s["27"], s["28"] = s["13"] - s["26b"], s["16"] - s["26a"]
    s["29"] = percent(s["27"], s["28"])
    below = s["27"] + whole(Decimal(str(spouse_iowa or "0"))) < 1000 and not lump_sum
    s["30"] = HUNDRED if below else HUNDRED - s["29"]
    s["31"], s["32"] = tax, credits
    s["33"] = tax_after_credits
    s["34"] = whole(s["33"] * s["30"] / 100)
    return s


def ia130(prefix, amounts, *, part_year, total_income, balance, resident_lines=None):
    """One jurisdiction: {line: amount} for lines 1-12, 20, 21 and 24. `total_income` is line 16 and `balance` IA 1040 line 14."""
    require_state_package("IA")
    n = lambda line: nonneg(prefix, "IA 130 line " + line, amounts.get(line) or "0")
    s = {}
    s["13"] = _income(prefix, "IA 130", {k: v for k, v in amounts.items() if k not in ("20", "21", "24")}, s)
    s.update(resident_lines or {})                      # lines 14 and 15 of a full-year resident
    s["16"] = total_income
    s["17"] = percent(s["13"], s["16"])
    s["18"] = balance
    s["19"] = whole(balance * s["17"] / 100)
    s["20"], s["21"] = n("20"), n("21")
    s["22"] = s["20"] + s["21"]
    if not part_year:
        s["23"] = min(s["19"], s["22"])
        return s, s["23"]
    s["24"] = n("24") or max(ZERO, s["13"])
    s["25"] = percent(s["13"], s["24"])
    s["26"] = whole(s["22"] * s["25"] / 100)
    s["27"] = min(s["19"], s["26"])
    return s, s["27"]
