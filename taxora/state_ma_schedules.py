"""Massachusetts 2025 schedules behind Form 1 and Form 1-NR/PY: B, D, X, Y, CB, NTS-L-NR/PY, 4% Surtax, the other-state
credit worksheet (Schedule OJC) and the health care penalty worksheet.

Sources (pinned in data/ma-2025-sources-sha256.json): the 2025 schedules, the Form 1 and Form 1-NR/PY instructions and the
Schedule HC instructions.
  Schedules B and D are worked together: a short-term loss first uses up to $2,000 of interest and dividends (B 20), then
  long-term gain (B 22 = D 14); a long-term loss first uses short-term gain (B 25 = D 14), then interest and dividends up to
  $2,000 (B 32 = D 16). B 27 = half of collectible gain less losses above other short-term gain. Exemptions left over from
  5.0% income reduce B 35, then D 19 (B 36, D 20), not for married filing separately. 12% income = smaller of B 39 and B 27
  less B 36; the rest is 8.5% income.
  Other-state credit = smaller of the tax paid and the Massachusetts tax on that kind of income (less the Limited Income Credit) x its share.
  Schedule CB: 10% of qualifying income is the threshold, up to $2,820; limits $75,000 single, $94,000 HOH, $112,000 joint;
  home value up to $1,298,000. Tuition deduction = tuition less 25% of Massachusetts AGI.
  Health care penalty: monthly amount of Tables 5 and 6 x (uninsured months - 3 per gap).
Entered: loss carryovers as positive amounts; deductions of Schedules C-2 and Y; affordability answers of Schedule HC.
Refused: Schedule D-IS and Schedule R/NR cases, other-state credit when the 4% surtax applies (online worksheet).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SURTAX_THRESHOLD = Decimal(1083150)
B_LINES = {"1": "interest income", "2": "ordinary dividends", "3": "other interest and dividends", "5": "Massachusetts bank interest",
           "6a": "excluded interest and dividends", "6b": "part-year/nonresident exclusion", "8": "trade or business deductions (C-2)",
           "10": "short-term capital gains", "12": "short-term Form 4797 gain", "13b": "part-year/nonresident gains excluded",
           "14": "trade or business deductions (C-2)", "16": "short-term losses (positive)", "17": "short-term Form 4797 loss (positive)",
           "18": "prior short-term losses (positive)", "19b": "part-year/nonresident losses excluded (positive)"}
D_LINES = {"1": "U.S. Schedule D lines 8a and 8b", "2": "U.S. Schedule D line 9", "3": "U.S. Schedule D line 10", "4": "U.S. Schedule D line 11",
           "5": "U.S. Schedule D line 12", "6": "U.S. Schedule D line 13", "7": "Form 4797 Part II", "8": "prior losses (positive)",
           "10a": "Massachusetts adjustments", "10b": "part-year/nonresident adjustment", "12": "collectibles and pre-1996 installment gains",
           "18": "trade or business deductions (C-2)"}
X_LINES = {"1": "alimony received", "2": "IRA, Keogh and Roth conversion", "3": "other gambling winnings", "4": "fees and other 5.0% income",
           "5": "PFML taxable distributions", "6": "excess business loss adjustment"}
Y_LINES = {"2": "early savings withdrawal penalty", "3": "alimony paid", "4a": "injured firefighter or police pay", "4b": "treaty-exempt income",
           "5": "Armed Forces moving expenses", "6": "medical savings account", "7": "self-employed health insurance",
           "8": "health savings account", "9a": "certain U.S. deductions", "9b": "certain business expenses", "9c": "charitable contributions",
           "10": "student loan interest", "11": "tuition paid less aid (25% of AGI is taken off)", "12": "undergraduate loan interest",
           "13": "other state's contributory pension", "14": "claim of right", "15": "commuter deduction", "16": "organ donation",
           "17": "gambling losses", "18a": "prepaid tuition or college savings", "18b": "student loan repayment assistance"}
_table = lambda lines: grid(tuple((k, f"Line {k}: {v}") for k, v in lines.items()), ("amount", "Amount"))
SCHEDULE_B, SCHEDULE_D, SCHEDULE_X, SCHEDULE_Y = map(_table, (B_LINES, D_LINES, X_LINES, Y_LINES))
_AGI_Y = ("2", "3", "4a", "4b", "5", "6", "7", "8", "9a", "9b", "10")
RATIO_Y = ("3", "6", "8", "9c", "10", "12", "15", "18a", "18b")      # a nonresident multiplies these by 1-NR/PY line 14g
OTHER_STATE = rows(("state", "State or jurisdiction"), ("income_5", "5.0% income taxed there"), ("tax_5", "Tax on it"),
                   ("income_b", "Interest, dividends, short-term gain taxed there"), ("tax_b", "Tax on it"),
                   ("income_d", "Long-term gain taxed there"), ("tax_d", "Tax on it"))
SCHEDULE_CB = record(("renter", "Renter (blank: homeowner)", "bool"), ("home_value", "Line 2: assessed value on January 1, 2025"),
                     ("social_security", "Line 4: Social Security"), ("untaxed_pensions", "Line 5: pensions and IRA not taxed here"),
                     ("other_income", "Line 6: other income"), ("unreported_income", "Line 3 worksheet, lines 5 and 19: income not on this return"),
                     ("real_estate_tax", "Line 10: real estate tax paid"), ("tax_adjustments", "Line 11: abatements, interest, betterments"),
                     ("water_sewer", "Line 13: water and sewer charges (all)"), ("rent", "Line 18: rent paid"))
HEALTH = record(("federal_agi", "Schedule HC line 2: federal AGI"), ("family_size", "Line 1c: family size", "count"),
                ("people", "One row per person subject to the penalty",
                 rows(("gaps", "Gaps of four or more months (0 when uninsured all year)", "count"),
                      ("months", "Uninsured months in those gaps", "count"), limit=2)))
_TOPS = ((22590, 8070, "0"), (30120, 10760, "25"), (37650, 13450, "49"), (45180, 16140, "73"), (60240, 21520, "113"), (75300, 26900, "132"))


def _lines(name, given, known, loss=()):
    unknown = sorted(set(given) - set(known))
    if unknown:
        raise refuse('State MA Schedules', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")
    return {k: signed(v) if k in loss else nonneg(name, "line " + k, v)
            for k, v in ((k, (given.get(k) or {}).get("amount", "0")) for k in known)}


def schedules_b_d(*, b=None, d=None, excess_exemptions="0", rate=Decimal("0.05"), resident=True):
    """(Schedule B lines, Schedule D lines, 8.5% income, 12% income)."""
    require_state_package("MA")
    s = _lines("Massachusetts Schedule B", b or {}, B_LINES)
    g = _lines("Massachusetts Schedule D", d or {}, D_LINES, ("1", "2", "3", "4", "5", "6", "7", "10a", "10b"))
    if resident and (s["6b"] or s["13b"] or s["19b"] or g["10b"]):
        raise refuse('State MA Schedules', 'n/a', "Massachusetts Schedules B and D: part-year and nonresident lines are only for Form 1-NR/PY.", "Massachusetts Schedules B and D: part-year and nonresident lines are only for Form 1-NR/PY.")
    excess = nonneg("Massachusetts Schedule B", "excess exemptions", excess_exemptions)
    g["8"] = -g["8"]
    g["9"] = sum((g[str(n)] for n in range(1, 9)), ZERO)
    g["10c"] = g["10a"] + g["10b"]
    g["11"] = g["9"] - g["10c"]
    g["13"] = g["11"] - g["12"]
    s["4"] = s["1"] + s["2"] + s["3"]
    s["7"] = max(ZERO, s["4"] - s["5"] - s["6a"] - s["6b"])
    s["9"] = max(ZERO, s["7"] - s["8"])
    s["11"] = g["12"]
    s["13a"] = s["10"] + s["11"] + s["12"]
    s["13c"] = max(ZERO, s["13a"] - s["13b"])
    s["15"] = max(ZERO, s["13c"] - s["14"])
    s["19a"] = s["15"] - s["16"] - s["17"] - s["18"]
    s["19c"] = s["19a"] + s["19b"]
    g["14"] = s["20"] = s["32"] = s["28"] = s["40"] = ZERO
    if s["19c"] < 0:
        s["20"] = min(s["9"], -s["19c"], Decimal(2000))
        s["21"] = s["19c"] + s["20"]
        s["22"] = g["14"] = min(-s["21"], max(ZERO, g["13"]))
        s["23"] = s["21"] + s["22"]
        s["40"] = -s["23"]
    else:
        s["24"] = s["19c"]
        s["25"] = g["14"] = min(s["24"], max(ZERO, -g["13"]))
        s["26"] = s["24"] - s["25"]
        over = max(ZERO, s["16"] + s["17"] + s["18"] + s["25"] - s["10"] - s["12"])
        s["27"] = min(s["26"], whole(max(ZERO, s["11"] - over) / 2))
        s["28"] = s["26"] - s["27"]
    g["15"] = g["13"] - g["14"] if g["13"] > 0 else g["13"] + g["14"]
    s["29"], s["30"] = s["9"], s["20"]
    s["31"] = s["29"] - s["30"]
    if g["15"] < 0 and s["19c"] >= 0:
        s["32"] = min(s["29"], Decimal(2000), -g["15"])
    g["16"] = s["32"]
    g["17"] = g["15"] + g["16"]
    g["19"] = max(ZERO, g["17"] - g["18"])
    s["33"], s["34"] = s["31"] - s["32"], s["28"]
    s["35"] = s["33"] + s["34"]
    s["36"] = min(s["35"], excess)
    s["37"] = s["35"] - s["36"]
    s["38"] = min(s["9"], s["37"])
    s["39"] = s["37"] - s["38"]
    g["20"] = min(g["19"], excess - s["36"])
    g["21"] = g["19"] - g["20"]
    g["22"] = whole(g["21"] * rate)
    g["23"] = max(ZERO, -g["17"])
    twelve = min(s["39"], max(ZERO, s.get("27", ZERO) - s["36"]))
    return s, g, s["39"] - twelve, twelve


def schedule_x(*, amounts):
    require_state_package("MA")
    l = _lines("Massachusetts Schedule X", amounts, X_LINES, ("6",))
    l["7"] = max(ZERO, sum(l.values(), ZERO))
    return l


def schedule_y(*, amounts, ratio=None):
    """Schedule Y before line 11 is limited; `agi` lines reduce Massachusetts AGI. `ratio` is 1-NR/PY line 14g."""
    require_state_package("MA")
    l = _lines("Massachusetts Schedule Y", amounts, Y_LINES)
    if ratio is not None:
        l.update({k: whole(l[k] * ratio) for k in RATIO_Y})
    return l, sum((l[k] for k in _AGI_Y), ZERO)


def finish_schedule_y(l, ma_agi, resident=True):
    require_state_package("MA")
    if not resident and (l["11"] or l["16"]):
        raise refuse('State MA Schedules', '11', "Massachusetts Schedule Y lines 11 and 16 are for full-year residents only.", "Massachusetts Schedule Y lines 11 and 16 are for full-year residents only.")
    l["11"] = max(ZERO, l["11"] - whole(max(ZERO, ma_agi) * Decimal("0.25")))
    l["19"] = sum((l[k] for k in Y_LINES), ZERO)
    return l


def surtax(income_after_exemptions, b_37, d_21):
    """Schedule 4% Surtax, or None when it does not apply."""
    require_state_package("MA")
    l = {"1": income_after_exemptions, "2": b_37, "3": d_21}
    l["4"] = sum(l.values(), ZERO)
    if l["4"] <= SURTAX_THRESHOLD:
        return None
    l["6"] = l["4"] - SURTAX_THRESHOLD
    l["7"] = whole(l["6"] * Decimal("0.04"))
    return l


def other_state_credit(*, states, five=(0, 0), short=(0, 0), long=(0, 0), limited_credit=ZERO):
    """Form 1 line 30. Each pair is (Massachusetts gross income of that kind, Massachusetts tax on it)."""
    require_state_package("MA")
    out = {"total": ZERO}
    for n, s in enumerate(states, 1):
        out[f"{n}_income"] = out[f"{n}_tax"] = ZERO
        for kind, (income, tax) in (("5", five), ("b", short), ("d", long)):
            part = nonneg("Massachusetts Schedule OJC", "income", s.get("income_" + kind, "0"))
            paid = nonneg("Massachusetts Schedule OJC", "tax", s.get("tax_" + kind, "0"))
            if paid and not part:
                raise refuse('State MA Schedules', 'n/a', "Massachusetts Schedule OJC: enter the income the other jurisdiction taxed.", "Massachusetts Schedule OJC: enter the income the other jurisdiction taxed.")
            if part:
                share = min(Decimal(1), (part / income).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if income > 0 else ZERO
                out["total"] += min(paid, whole(max(ZERO, tax - limited_credit) * share))
            out[f"{n}_income"] += part
            out[f"{n}_tax"] += paid
    return out


def schedule_cb(*, filing_status, five_percent_income, agi_adjustments, b, d, line_20, exemptions, renter=False, home_value="0",
                social_security="0", untaxed_pensions="0", other_income="0", unreported_income="0", real_estate_tax="0",
                tax_adjustments="0", water_sewer="0", rent="0"):
    """Schedule CB; the credit is line 17 or 21."""
    require_state_package("MA")
    name = "Massachusetts Schedule CB"
    limits = {"single": 75000, "hoh": 94000, "mfj": 112000}
    if filing_status not in limits:
        raise refuse('State MA Schedules', 'n/a', f"{name} is not for married filing separately.", f"{name} is not for married filing separately.")
    n = lambda label, v: nonneg(name, label, v)
    l = {"2": n("line 2", home_value)}
    if not renter and l["2"] > 1298000:
        raise refuse('State MA Schedules', 'n/a', f"{name} a home assessed above $1,298,000 does not qualify.", f"{name} a home assessed above $1,298,000 does not qualify.")
    gains = sum((max(ZERO, d[str(k)]) for k in range(1, 7)), ZERO) if d else ZERO
    l["3"] = (max(ZERO, max(ZERO, five_percent_income) - agi_adjustments) + n("line 3", unreported_income) + gains
              + (b["9"] + b["6a"] + b["6b"] + b["15"] if b else line_20))
    l["4"], l["5"], l["6"] = n("line 4", social_security), n("line 5", untaxed_pensions), n("line 6", other_income)
    l["7"] = l["3"] + l["4"] + l["5"] + l["6"]
    l["8"] = exemptions
    l["9"] = max(ZERO, l["7"] - l["8"])
    if l["9"] > limits[filing_status]:
        raise refuse('State MA Schedules', '9', f"{name} qualifying income on line 9 is above the limit.", f"{name} qualifying income on line 9 is above the limit.")
    threshold = whole(l["9"] * Decimal("0.10"))
    if renter:
        l["18a"] = n("line 18", rent)
        l["18"], l["19"] = whole(l["18a"] / 4), threshold
        l["20"] = max(ZERO, l["18"] - l["19"])
        l["21"] = l["credit"] = min(l["20"], Decimal(2820))
    else:
        l["10"], l["11"] = n("line 10", real_estate_tax), n("line 11", tax_adjustments)
        l["12"] = max(ZERO, l["10"] - l["11"])
        l["13"], l["15"] = whole(n("line 13", water_sewer) / 2), threshold
        l["14"] = l["12"] + l["13"]
        l["16"] = max(ZERO, l["14"] - l["15"])
        l["17"] = l["credit"] = min(l["16"], Decimal(2820))
    return l


def health_penalty(*, federal_agi="0", family_size=1, people=()):
    """Form 1 lines 35a and 35b."""
    require_state_package("MA")
    name = "Massachusetts Schedule HC"
    agi, size = signed(federal_agi), count(name, "family size", family_size, 30)
    if not size:
        raise refuse('State MA Schedules', 'n/a', f"{name} family size must be at least 1.", f"{name} family size must be at least 1.")
    monthly = next((Decimal(m) for top, step, m in _TOPS if agi <= top + step * (size - 1)), Decimal(187))
    out = []
    for p in people:
        gaps, months = count(name, "gaps", p.get("gaps", 0), 3), count(name, "months", p.get("months", 0), 12)
        if months < 4 * max(1, gaps):
            raise refuse('State MA Schedules', 'n/a', f"{name} each gap has four or more uninsured months.", f"{name} each gap has four or more uninsured months.")
        out.append(monthly * (months - 3 * gaps))
    return (*out, ZERO, ZERO)[:2]


def health_lines(*, federal_agi="0", family_size=1, people=()):
    """The two amounts of Schedule HC page 1."""
    require_state_package("MA")
    return {"1c": Decimal(family_size), "2": signed(federal_agi)}


def nts_nr(*, filing_status, dependents, line_12, adjustments, line_5, line_6, tax, other_income="0", other_adjustments="0"):
    """Schedule NTS-L-NR/PY; ("status", True) when No Tax Status applies, line 17 is the Limited Income Credit."""
    require_state_package("MA")
    limits = {"single": (8000, 0, 14000, 0), "hoh": (14400, 1000, 25200, 1750), "mfj": (16400, 1000, 28700, 1750)}
    l = {"1": max(ZERO, line_12), "2": adjustments}
    l["3"] = max(ZERO, l["1"] - l["2"])
    l["5"], l["6"], l["7"] = line_5, line_6, max(ZERO, signed(other_income))
    l["8"] = l["3"] + l["5"] + l["6"] + l["7"]
    l["9"] = nonneg("Massachusetts Schedule NTS-L-NR/PY", "line 9", other_adjustments)
    l["10"] = max(ZERO, l["8"] - l["9"])
    l["17"] = ZERO
    if filing_status == "mfs":
        return l, False
    base, per, top, per_top = limits[filing_status]
    floor, ceiling = Decimal(base + per * dependents), Decimal(top + per_top * dependents)
    if filing_status != "single":
        l["11"] = floor
    if l["10"] <= floor:
        return l, True
    if filing_status != "single":
        l["12"] = ceiling
    if l["10"] <= ceiling:
        l["13"], l["14"], l["15"] = floor, l["10"] - floor, tax
        l["16"] = whole(l["14"] * Decimal("0.10"))
        l["17"] = max(ZERO, l["15"] - l["16"])
    return l, False
