"""Utah 2025 TC-40A, TC-40B and TC-40S: additions, subtractions, credits, nonresident share.

Official pinned sources (references/state-local/US-UT/2025/, SHA-256 in data/ut-2025-sources-sha256.json;
files.tax.utah.gov): tc-40a.pdf, tc-40b.pdf, tc-40s.pdf and tc-40inst.pdf (2025 Utah TC-40 instructions, pages 16-28).
  Credits figured: 18 retirement ($450 each less 2.5% over $25,000 / $32,000 / $16,000), 20 my529 (entered), 23 health plan (4.5%, cap $300 / $600 / $900),
  04 and 26 capital gain and coin (4.5%), AH social security (4.5% less 2.5% over $54,000 / $90,000 / $45,000), AJ military retirement (4.5%),
  AM earned income (20% of federal, not over Utah W-2 wages), AT child ($1,000 under 6 less 10% over $43,000 / $54,000 / $27,000),
  01 at-home parent ($100, federal AGI to $50,000, at-home parent's W-2 wages plus federal Schedule C line 7 gross income $3,000 or less), 02 sheltered workshop (50%, cap $200), 17 other state (TC-40S), 47 farm fuel ($.385 a gallon).
  TC-40B: 39 = Utah column / total column of line 38, 4 decimals, 0 to 1; 41 = line 40 x 39.
Other codes are entered as amounts. Refused: code 18 with AH or AJ, unknown codes, line 38 column B other than TC-40 line 9, TC-40S off a full-year return.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, count, signed, whole
from .diagnostics import refuse

ADDITIONS = {"51": "lump sum distribution", "53": "medical savings account addback", "54": "my529 addback", "56": "child's income excluded from the return", "57": "municipal bond interest",
             "60": "untaxed income of a resident trust", "61": "untaxed income of a nonresident trust", "67": "tax paid by a pass-through entity", "68": "forgiven PPP loan", "69": "equitable adjustments"}
SUBTRACTIONS = {"71": "Utah municipal and U.S. interest", "77": "Native American income", "78": "railroad retirement", "79": "equitable adjustments", "82": "nonresident military pay",
                "85": "state refund from a trust", "88": "nonresident military spouse income", "89": "FDIC premiums", "90": "previously taxed retirement income"}
APPORTIONABLE = {"20": "my529 (TC-675H box 1A or 1B)", "AS": "nonrefundable adoption expenses", "AW": "employer childcare construction", "AX": "employer childcare expenses"}
OTHER_CREDITS = {"06": "historic preservation", "12": "research activities", "19": "live organ donation", "21": "residential energy systems", "25": "combat related death", "27": "veteran employment",
                 "28": "employing homeless persons", "63": "ABLE program", "AA": "military survivor benefits", "AG": "Carson Smith scholarship", "AP": "pass-through entity taxpayer",
                 "17": "other state tax, part-year resident (blank when TC-40S is used)"}
REFUNDABLE = {"39": "commercial energy systems", "48": "farm hand tools", "ME": "refundable adoption expenses (apportioned)"}
SHARE_INCOME = dict(enumerate(("wages", "taxable interest", "ordinary dividends", "IRAs and pensions", "social security benefits", "state tax refunds", "alimony received", "business income",
                               "capital gain", "other gains", "rents, partnerships, trusts", "farm income", "unemployment", "other income", "additions (TC-40A Part 1)"), 1))
SHARE_LESS = {19: "educator expenses", 20: "business expenses of reservists and others", 21: "health savings account", 22: "moving expenses", 23: "self-employment tax", 24: "SEP, SIMPLE and plans",
              25: "self-employed health insurance", 26: "early withdrawal penalty", 27: "alimony paid", 28: "IRA deduction", 29: "student loan interest", 32: "state tax refund",
              33: "subtractions (TC-40A Part 2)", 36: "other (see instructions)"}
_codes = lambda *tables: grid(tuple((k, f"Code {k}: {v}") for t in tables for k, v in t.items()), ("amount", "Amount"))
ENTRY_TABLES = {
    "income_changes": _codes(ADDITIONS, SUBTRACTIONS), "credit_amounts": _codes(APPORTIONABLE, OTHER_CREDITS, REFUNDABLE),
    "credit_facts": record(("retirement_people", "Code 18: people born before 1953", "count"), ("exempt_interest", "Tax-exempt interest (1040 line 2a)"), ("health_premiums", "Code 23: health plan cost after exclusions"),
                           ("capital_gain", "Code 04: gain put into a Utah small business"), ("coin_gain", "Code 26: net gold and silver coin gain"), ("social_security", "Code AH: taxable social security"),
                           ("military_retirement", "Code AJ: taxable military retirement pay"), ("federal_eitc", "Code AM: federal earned income credit"), ("utah_wages", "Code AM: Utah W-2 wages (box 16)"),
                           ("children_under_6", "Code AT: children age 5 or younger", "count"), ("infants", "Code 01: children age 12 months or younger (at-home parent)", "count"),
                           ("at_home_wages", "Code 01: at-home parent's W-2 wages and tips"), ("at_home_gross", "Code 01: at-home parent's federal Schedule C line 7 gross income"),
                           ("workshop_gifts", "Code 02: cash gifts to a sheltered workshop"), ("farm_gallons", "Code 47: farm fuel gallons", "count")),
    "other_states": rows(Box("state", "State", "text", True), Box("income", "Line 1: income taxed by both", "text", True), Box("tax", "Line 6: tax paid to that state", "text", True), limit=3),
    "tc40b": grid(tuple((str(k), f"Line {k}: {v}") for k, v in {**SHARE_INCOME, **SHARE_LESS}.items()), ("utah", "A: Utah"), ("total", "B: total"))}
ENTRY_CAPTIONS = {"income_changes": "TC-40A Parts 1 and 2: additions and subtractions", "credit_amounts": "TC-40A Parts 3 to 6: credits entered as amounts",
                  "credit_facts": "TC-40A credits figured from these facts", "other_states": "TC-40S: tax paid to another state", "tc40b": "TC-40B: nonresident and part-year schedule"}


def picked(table, allowed, form):
    """{code: amount} of a code grid, zero rows left out."""
    require_state_package("UT")
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State UT Schedules', 'n/a', f"Utah {form} has no code {unknown[0]}.", f"Utah {form} has no code {unknown[0]}.")
    out = {k: amount("Utah", "code " + k, v.get("amount") or "0") for k, v in (table or {}).items()}
    return {k: v for k, v in out.items() if v}


def _over(income, limit, rate):
    return whole(max(ZERO, income - limit) * Decimal(rate))


def figured_credits(facts, *, filing_status, federal_agi, total_income, utah_income, municipal, dependents):
    """(Part 3 credits, Part 4 credits, Part 5 credits) from the instruction worksheets."""
    require_state_package("UT")
    e = facts or {}
    n, c = (lambda k: amount("Utah", k.replace("_", " "), e.get(k) or "0")), (lambda k, top: count("Utah", k.replace("_", " "), e.get(k) or 0, top))
    pick = lambda single, joint, separate, head: Decimal({"single": single, "mfs": separate, "hoh": head}.get(filing_status, joint))
    base, rate = total_income - municipal + n("exempt_interest"), Decimal("0.045")
    old = c("retirement_people", 2 if filing_status == "mfj" else 1)
    if old and (n("social_security") or n("military_retirement")):
        raise refuse('State UT Schedules', 'n/a', "Utah code 18 cannot be claimed with code AH or AJ.", "Utah code 18 cannot be claimed with code AH or AJ.")
    infants = c("infants", 9)
    if infants:
        if federal_agi > 50000:
            raise refuse('State UT Schedules', 'n/a', "Utah at-home parent credit needs federal adjusted gross income of $50,000 or less.", "Utah at-home parent credit needs federal adjusted gross income of $50,000 or less.")
        if "at_home_wages" not in e or "at_home_gross" not in e:
            raise refuse('State UT Schedules', 'n/a', "Utah at-home parent credit needs the at-home parent's W-2 wages and federal Schedule C gross income.", "Enter at_home_wages and at_home_gross in credit_facts; the credit needs their sum to be $3,000 or less.")
        if n("at_home_wages") + n("at_home_gross") > 3000:
            raise refuse('State UT Schedules', 'n/a', "Utah at-home parent credit needs the at-home parent's W-2 wages plus federal Schedule C line 7 gross income of $3,000 or less.", "Remove code 01 or correct at-home parent wages and Schedule C gross income.")
    part3 = {"04": whole(n("capital_gain") * rate), "18": max(ZERO, 450 * old - _over(base, pick(25000, 32000, 16000, 32000), "0.025")) if old else ZERO,
             "23": min(whole(n("health_premiums") * rate), Decimal(900 if dependents else 600 if filing_status == "mfj" else 300)), "26": whole(n("coin_gain") * rate),
             "AH": max(ZERO, whole(n("social_security") * rate) - _over(utah_income - municipal + n("exempt_interest"), pick(54000, 90000, 45000, 90000), "0.025")),
             "AJ": whole(n("military_retirement") * rate), "AM": min(whole(n("federal_eitc") / 5), n("utah_wages")),
             "AT": max(ZERO, 1000 * c("children_under_6", 20) - _over(base, pick(43000, 54000, 27000, 43000), "0.1"))}
    part4 = {"01": Decimal(100 * infants), "02": min(Decimal(200), whole(n("workshop_gifts") / 2))}
    part5 = {"47": whole(c("farm_gallons", 9999999) * Decimal("0.385"))}
    return tuple({k: v for k, v in part.items() if v} for part in (part3, part4, part5))


def tc40s(states, *, federal_agi, tax):
    """TC-40S: one column a state; line 7 is the smaller of the limit and the tax paid."""
    require_state_package("UT")
    if len(states) > 3 or federal_agi <= 0:
        raise refuse('State UT Schedules', 'n/a', "Utah TC-40S holds three states and needs positive federal income.", "Utah TC-40S holds three states and needs positive federal income.")
    l, total = {}, ZERO
    for i, row in enumerate(states, 1):
        income, paid = amount("Utah", "TC-40S line 1", row["income"]), amount("Utah", "TC-40S line 6", row["tax"])
        share = min(Decimal(1), (income / federal_agi).quantize(Decimal("0.0001"), ROUND_HALF_UP))
        l.update({f"{i}_1": income, f"{i}_2": federal_agi, f"{i}_3": share, f"{i}_4": tax, f"{i}_5": whole(tax * share), f"{i}_6": paid})
        l[f"{i}_7"] = min(l[f"{i}_5"], paid)
        total += l[f"{i}_7"]
    return l, total


def tc40b(entered, *, utah_income, tax_after_credits):
    """TC-40B lines 1-41."""
    require_state_package("UT")
    allowed = {str(k) for k in (*SHARE_INCOME, *SHARE_LESS)}
    unknown = sorted(set(entered or {}) - allowed)
    if unknown:
        raise refuse('State UT Schedules', 'see message', f"Utah TC-40B has no entry line {unknown[0]}.", f"Utah TC-40B has no entry line {unknown[0]}.")
    l = {}
    for c, name in (("a", "utah"), ("b", "total")):
        for k in (*SHARE_INCOME, *SHARE_LESS):
            text = (entered or {}).get(str(k), {}).get(name) or "0"
            l[f"{k}{c}"] = signed(text) if k in (8, 9, 10, 11, 12, 14) else amount("Utah", f"TC-40B line {k}", text)
        l["18" + c], l["37" + c] = sum((l[f"{k}{c}"] for k in SHARE_INCOME), ZERO), sum((l[f"{k}{c}"] for k in SHARE_LESS), ZERO)
        l["38" + c] = l["18" + c] - l["37" + c]
    if l["38b"] != utah_income:
        raise refuse('State UT Schedules', '38', f"Utah TC-40B line 38 column B ({l['38b']}) must equal TC-40 line 9 ({utah_income}).", f"Utah TC-40B line 38 column B ({l['38b']}) must equal TC-40 line 9 ({utah_income}).")
    l["39"] = ZERO if l["38a"] <= 0 or l["38b"] <= 0 else min(Decimal(1), (l["38a"] / l["38b"]).quantize(Decimal("0.0001"), ROUND_HALF_UP))
    l["40"] = tax_after_credits
    l["41"] = whole(l["40"] * l["39"])
    return l
