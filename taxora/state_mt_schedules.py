"""Montana 2025 Form 2 Schedules I (adjustments and medical savings account), II (Montana source tax), III (credits), IV and 2EC.

Sources (pinned in data/mt-2025-sources-sha256.json): 2025 Form 2 (2025v3, 12/2025) pages 3-10 and the 2025 Form 2 instructions pages 23-41.
  I: part I line 3 = part II line 8 plus any first-time homebuyer amount; line 14 = part II line 4 (contributions up to $4,600 per taxpayer).
  II: 17 = 15 / 16 and 22 = 21 / 20, six places, 0 to 1; 19 = page 2 line 12 x 17; 24 = page 2 line 11 x 22; 25 = 19 + 24.
  III part II per state: 10 = least of 4, 4 x (1 / 2) and 5 x (1 / 3); 20 the same for long-term gains; 21 = 10 + 20.
  2EC: 22 = (18 - 12,600) x table rate; 28 = up to $1,150 of property tax plus 15% of rent less 22; 30 = 28 x table percentage by line 18.
Entered: credit amounts figured on their own forms (QEC, RCYL, TETC, IUFC, JGI, ADPT), penalties and interest.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import grid, rows
from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_P = "Montana Schedule"
I = {"1": "interest on other states' bonds", "2": "other recoveries", "3": "first-time homebuyer account distribution", "4": "state income tax deducted federally",
     "5": "expenses used for a Montana credit", "6": "other additions", "8": "state income tax refunds", "9": "federal bond interest",
     "10": "recoveries that did not reduce Montana tax", "11": "exempt tribal income (Form ETM)", "12": "active-duty military salary",
     "13": "military retirement (Form WMRE)", "15": "first-time homebuyer account", "16": "529 plan deposits", "17": "ABLE deposits",
     "18": "recycled material expenses (Form RCYL)", "19": "expenses not deducted because of a federal credit", "20": "cannabis business expenses",
     "21": "business sales and other", "22": "Tier I Railroad Retirement", "23": "Tier II Railroad Retirement"}
MSA = {"1": "beginning balance", "2": "contributions", "3": "earnings", "5": "ending balance", "6": "withdrawals", "7": "eligible withdrawals",
       "9": "nonqualified withdrawals not subject to penalty"}
II = {"1": "wages", "2": "interest", "3": "ordinary dividends", "4": "local tax refunds", "5": "alimony received", "6a": "business income", "6b": "additional business expenses",
      "7": "short-term capital gain or loss", "8": "other gains or losses", "9": "IRAs, pensions and annuities", "10a": "rents, partnerships, S corporations, trusts",
      "10b": "additional expenses for line 10a", "11a": "farm income", "11b": "additional farm expenses", "12": "social security benefits",
      "13": "other income and adjustments", "14": "Montana source additions", "16a": "federal Form 1040 line 9", "16b": "certain federal adjustments",
      "21": "Montana source net long-term gain"}
III = {"2": "qualified endowment (QEC)", "3": "recycle (RCYL)", "4": "apprenticeship", "5": "trades education and training (TETC)", "6": "innovative educational program",
       "7": "student scholarship organization", "8": "contractor's gross receipts tax", "9": "historic property preservation", "10": "infrastructure users fee (IUFC)",
       "11": "MEDIA", "12": "jobs growth incentive (JGI)", "13": "carryforward of an expired credit", "15": "adoption (ADPT), refundable",
       "16": "unlocking public lands, refundable"}
IV = {"1a": "Nongame Wildlife Program", "1b": "Child Abuse Prevention", "1c": "Agriculture Literacy", "1d": "Military Family Relief Fund", "2": "underpayment interest",
      "3": "late filing penalty", "4": "late payment penalty", "5": "interest", "6": "other penalties", "7": "lump-sum and recapture taxes"}
EC = {"1": "wages", "2": "interest", "3": "dividends", "4": "IRA distributions", "5": "pensions", "6": "social security", "7": "capital gain", "8": "refundable credits received",
      "9": "alimony", "10": "business income", "11": "other gains", "12": "rents, partnerships, trusts", "13": "farm income", "14": "unemployment", "15": "other income",
      "16": "government assistance", "17": "income of other household members", "23": "property tax billed", "24": "rent paid"}
_grid = lambda head, names: grid(tuple((k, f"{head} line {k}: {v}") for k, v in names.items()), ("amount", "Amount"))
ENTRY_TABLES = {
    "sch_i": grid(tuple((k, f"Part I line {k}: {v}") for k, v in I.items()) + tuple(("msa" + k, f"Part II line {k}: {v}") for k, v in MSA.items()), ("amount", "Amount")),
    "sch_ii": _grid("Schedule II", II), "sch_iii": _grid("Schedule III", III), "sch_iv": _grid("Schedule IV", IV), "sch_2ec": _grid("Schedule 2EC", EC),
    "other_states": rows(("state", "State"), ("income", "Line 1: income taxed by both"), ("state_income", "Line 2: all income taxed by the state"),
                         ("montana_income", "Line 3a: Form 1040 line 9 without long-term gains (residents)"), ("expenses", "Line 3b: related expenses (residents)"),
                         ("tax", "Line 4: tax paid to the state"), ("gain", "Line 11: long-term gain taxed by both"), ("state_gain_income", "Line 12: all income taxed by the state"),
                         ("gain_tax", "Line 14: tax paid on line 11 income"), limit=3)}
ENTRY_CAPTIONS = {"sch_i": "Schedule I adjustments", "sch_ii": "Schedule II Montana source income", "sch_iii": "Schedule III tax credits",
                  "other_states": "Schedule III Part II: tax paid to another state", "sch_iv": "Schedule IV contributions, penalties and interest",
                  "sch_2ec": "Schedule 2EC elderly homeowner/renter credit", "nonresident": "Full-year nonresident",
                  "part_year_or_nonresident": "Part-year, mixed residency or nonresident return (Schedule II)"}


def _read(name, table, allowed, losses=()):
    require_state_package("MT")
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State MT Schedules', 'see message', f"{_P} {name} has no entry line {unknown[0]}.", f"{_P} {name} has no entry line {unknown[0]}.")
    out = {}
    for k in allowed:
        text = (table or {}).get(k, {}).get("amount") or "0"
        out[k] = signed(text) if k in losses else nonneg(f"{_P} {name}", "line " + k, text)
    return out


def _ratio(part, all_):
    if part <= 0:
        return ZERO
    return Decimal(1) if all_ <= part else (part / all_).quantize(Decimal("0.000001"), ROUND_HALF_UP)


def schedule_i(table, taxpayers=1):
    require_state_package("MT")
    v = _read("I", table, tuple(I) + tuple("msa" + k for k in MSA))
    m = {k: v.pop("msa" + k) for k in MSA}
    if m["2"] > 4600 * taxpayers:
        raise refuse('State MT Schedules', '2', f"{_P} I part II line 2 is limited to $4,600 per taxpayer.", f"{_P} I part II line 2 is limited to $4,600 per taxpayer.")
    m["4"], m["8"] = m["2"] + m["3"], m["6"] - m["7"]
    m["10"] = m["8"] - m["9"]
    if m["8"] < 0 or m["10"] < 0:
        raise refuse('State MT Schedules', '7', f"{_P} I part II: lines 7 and 9 cannot exceed the withdrawals.", f"{_P} I part II: lines 7 and 9 cannot exceed the withdrawals.")
    l = dict(v)
    l["3"], l["14"] = l["3"] + m["8"], m["4"]
    l["7"] = sum((l[str(k)] for k in range(1, 7)), ZERO)
    l["24"] = sum((l[str(k)] for k in range(8, 24)), ZERO)
    return {**l, **{"msa" + k: x for k, x in m.items()}}


def schedule_ii(table, *, worksheet):
    """`worksheet`: the page 2 tax worksheet (lines 2, 11 and 12)."""
    require_state_package("MT")
    l = _read("II", table, II, ("6a", "7", "8", "10a", "11a", "13", "14", "16a"))
    for k in ("6", "10", "11"):
        l[k] = l[k + "a"] - l[k + "b"]
    l["15"] = sum((l[str(k)] for k in range(1, 15)), ZERO)
    l["16c"] = l["20"] = worksheet["2"]
    l["16"] = l["16a"] - l["16b"] - l["16c"]
    l["17"], l["18"] = _ratio(l["15"], l["16"]), worksheet["12"]
    l["19"] = whole(l["18"] * l["17"])
    if l["21"] and not l["20"]:
        raise refuse('State MT Schedules', '21', f"{_P} II line 21 needs a net long-term gain on page 2 line 2.", f"{_P} II line 21 needs a net long-term gain on page 2 line 2.")
    l["22"], l["23"] = _ratio(l["21"], l["20"]), worksheet["11"]
    l["24"] = whole(l["23"] * l["22"])
    l["25"] = l["19"] + l["24"]
    return l


def other_state(row, *, worksheet, two=None):
    require_state_package("MT")
    n = lambda k: nonneg(f"{_P} III part II", k.replace("_", " "), row.get(k) or "0")
    if not str(row.get("state") or "").strip():
        raise refuse('State MT Schedules', 'n/a', f"{_P} III part II needs the other state's name.", f"{_P} III part II needs the other state's name.")
    l = {"1": n("income"), "2": n("state_income"), "4": n("tax"), "11": n("gain"), "12": n("state_gain_income"), "14": n("gain_tax")}
    if two:
        if n("montana_income") or n("expenses"):
            raise refuse('State MT Schedules', '3', f"{_P} III part II line 3 comes from Schedule II line 16.", f"{_P} III part II line 3 comes from Schedule II line 16.")
        l["3"], l["5"], l["13"], l["15"] = two["16"], two["19"], two["21"], two["24"]
    else:
        l["3a"], l["3b"] = n("montana_income"), n("expenses")
        l["3"], l["5"], l["13"], l["15"] = l["3a"] - l["3b"], worksheet["12"], worksheet["2"], worksheet["11"]
    l["6"], l["8"] = _ratio(l["1"], l["2"]), _ratio(l["1"], l["3"])
    l["7"], l["9"] = whole(l["4"] * l["6"]), whole(l["5"] * l["8"])
    l["10"] = min(l["4"], l["7"], l["9"])
    l["16"], l["18"] = _ratio(l["11"], l["12"]), _ratio(l["11"], l["13"])
    l["17"], l["19"] = whole(l["14"] * l["16"]), whole(l["15"] * l["18"])
    l["20"] = min(l["14"], l["17"], l["19"])
    l["21"] = l["10"] + l["20"]
    return l


def schedule_iii(table, other_states, *, worksheet, two=None):
    require_state_package("MT")
    l = _read("III", table, III)
    if len(other_states or []) > 3:
        raise refuse('State MT Schedules', 'n/a', f"{_P} III takes at most three other states here.", f"{_P} III takes at most three other states here.")
    copies = [other_state(row, worksheet=worksheet, two=two) for row in other_states or []]
    l["1"] = sum((c["21"] for c in copies), ZERO)
    l["14"] = sum((l[str(k)] for k in range(1, 14)), ZERO)
    l["17"] = l["15"] + l["16"]
    return l, copies


def schedule_iv(table):
    require_state_package("MT")
    l = _read("IV", table, IV)
    l["1"] = l["1a"] + l["1b"] + l["1c"] + l["1d"]
    l["8"] = sum((l[str(k)] for k in range(1, 8)), ZERO)
    return l


_REDUCTION = ((2000, "0"), (3000, "0.006"), (4000, "0.016"), (5000, "0.024"), (6000, "0.028"), (7000, "0.032"), (8000, "0.035"), (9000, "0.039"),
              (10000, "0.042"), (11000, "0.045"), (12000, "0.048"))
_CREDIT = ((35000, "1"), (37501, "0.4"), (40001, "0.3"), (42501, "0.2"), (45000, "0.1"))


def schedule_2ec(table):
    require_state_package("MT")
    l = _read("2EC", table, EC)
    l["18"] = sum((l[str(k)] for k in range(1, 18)), ZERO)
    if l["18"] >= 45000:
        raise refuse('State MT Schedules', 'n/a', f"{_P} 2EC: gross household income must be less than $45,000.", f"{_P} 2EC: gross household income must be less than $45,000.")
    l["20"] = max(ZERO, l["18"] - 12600)
    l["21"] = Decimal(next((r for top, r in _REDUCTION if l["20"] < top), "0.05"))
    l["22"] = whole(l["20"] * l["21"])
    l["25"] = whole(l["24"] * Decimal("0.15"))
    l["26"] = l["23"] + l["25"]
    l["27"] = max(ZERO, l["26"] - l["22"])
    l["28"] = min(l["27"], Decimal(1150))
    l["29"] = Decimal(next(r for top, r in _CREDIT if l["18"] < top))
    l["30"] = whole(l["28"] * l["29"])
    return l
