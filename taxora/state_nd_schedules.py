"""North Dakota 2025 Schedules ND-1NR, ND-1SA, ND-1CR and ND-1TC for Form ND-1.

Sources (pinned in data/nd-2025-sources-sha256.json): nd1nr.pdf (SFN 28724), sa.pdf (SFN 28710), cr.pdf (SFN 28721), tc.pdf (SFN 28742),
all 12-2025. Whole dollars; ratios to four decimals.
  ND-1NR 18 = 9B - 15B; 19 = 16 - 17; 20 = 18 / 19 (0 to 1); 23 = 22 x 20.
  ND-1SA 3 = 1 + 2 (Form ND-1 line 3); 11 = 4 to 8a, 9, 10 (line 16).
  ND-1CR 3 = 1c / 2; 5 = 4 x 3; full year: 7 = smaller of 5 and 6; part year: 9 = 1c / 1b, 10 = 6 x 9, 11 = smaller of 5 and 10.
  ND-1TC 26 = every credit line (counts, pay and dates are not added).
Entered: the amounts and the credits of the attached schedules. Refused: unknown lines, 1c above 1b, a full-year nonresident's ND-1CR,
more than three other states.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import grid, rows
from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

NR = {"1": "wages", "2": "taxable interest and dividends", "3": "business income or loss", "4": "gains and losses", "5": "IRAs, pensions, annuities",
      "6": "rents, partnerships, S corporations, trusts", "7": "farm income or loss", "8": "other income", "10": "student loan interest",
      "11": "Armed Forces moving expenses", "12": "self-employed deductions", "13": "IRA deduction", "14": "other adjustments"}
SA = {"1": "lump sum distribution (Form 4972)", "2": "loss from S corporation taxed as C corporation", "4": "renaissance zone income exemption",
      "5": "new or expanding business exemption", "6": "organ donor expenses", "7": "workforce recruitment exclusion", "8a": "stillborn child deduction",
      "9": "employer reimbursement of college expenses", "10": "income from S corporation taxed as C corporation"}
TC = {"1": "family member care (Schedule ND-1FC)", "2": "renaissance zone (Schedule RZ)", "3": "agricultural processing facility investment",
      "4": "seed capital investment", "5": "planned gift (Schedule ND-1PG)", "6": "biodiesel fuel blending", "7": "biodiesel sales equipment",
      "8a": "employer internship program", "9a": "research expense", "9b": "research expense credit purchased", "10": "employer child care contribution",
      "11a": "workforce recruitment", "12b": "geothermal carryover", "13": "mobilized employee wages (Schedule ME)", "14": "long-term care partnership plan",
      "15a": "endowment fund (Schedule ND-1QEC line 8)", "15b": "endowment fund from Schedule K-1", "16": "housing incentive fund carryover",
      "17a": "automation", "17b": "automation carryover", "18": "private primary school (ND-1PSC)", "19": "private high school (ND-1PSC)",
      "20": "private college (ND-1PSC)", "21": "angel investor", "22": "developmentally disabled or mentally ill employee", "23": "adoption (ND-1AC)",
      "24": "maternity home (Schedule MCP)", "25a": "apprentice"}
_amounts = lambda names, head: grid(tuple((k, f"{head} line {k}: {v}") for k, v in names.items()), ("amount", "Amount"))
ENTRY_TABLES = {
    "schedule_nr": grid(tuple((k, f"ND-1NR line {k}: {v}") for k, v in NR.items()), ("a", "A: federal"), ("b", "B: North Dakota")),
    "schedule_sa": _amounts(SA, "ND-1SA"), "schedule_tc": _amounts(TC, "ND-1TC"),
    "schedule_cr": rows(("other_state_income", "Line 1b: AGI from the other state"), ("while_resident", "Line 1c: part earned while a resident"),
                        ("tax_paid", "Line 6: tax paid to the other state"), limit=3)}


def _known(name, table, allowed):
    require_state_package("ND")
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State ND Schedules', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")


def _ratio(top, bottom):
    return Decimal(1) if top >= bottom else (max(ZERO, top) / bottom).quantize(Decimal("0.0001"), ROUND_HALF_UP)


def nd1nr(table, *, exempt_interest, taxable_income, tax):
    """`exempt_interest` is Form ND-1 lines 5 + 10; `tax` is the table tax on line 19."""
    require_state_package("ND")
    name = "Schedule ND-1NR"
    _known(name, table, NR)
    l = {}
    for c in "ab":
        for k in NR:
            text = table.get(k, {}).get(c) or "0"
            l[f"{k}{c}"] = signed(text) if int(k) < 10 else nonneg(name, f"line {k}", text)
        l["9" + c] = sum((l[str(k) + c] for k in range(1, 9)), ZERO)
        l["15" + c] = sum((l[str(k) + c] for k in range(10, 15)), ZERO)
    l["16"] = l["9a"] - l["15a"]
    l["17"] = exempt_interest
    l["18"] = max(ZERO, l["9b"] - l["15b"])
    l["19"] = max(ZERO, l["16"] - l["17"])
    l["20"] = ZERO if not l["18"] else _ratio(l["18"], l["19"])
    l["21"], l["22"] = taxable_income, tax
    l["23"] = whole(tax * l["20"])
    return l


def nd1sa(table):
    require_state_package("ND")
    name = "Schedule ND-1SA"
    _known(name, table, SA)
    l = {k: nonneg(name, "line " + k, (table or {}).get(k, {}).get("amount") or "0") for k in SA}
    l["3"] = l["1"] + l["2"]
    l["11"] = sum((l[k] for k in ("4", "5", "6", "7", "8a", "9", "10")), ZERO)
    return l


def nd1cr(row, *, federal_agi, resident_base, tax, part_year):
    """`resident_base` is line 2: Form ND-1 line 1a less line 5, or Schedule ND-1NR line 18 for a part-year resident."""
    require_state_package("ND")
    name = "Schedule ND-1CR"
    _known(name, row, ("other_state_income", "while_resident", "tax_paid"))
    n = lambda k, label: nonneg(name, label, row.get(k) or "0")
    l = {"1a": federal_agi, "1b": n("other_state_income", "line 1b"), "1c": n("while_resident", "line 1c"), "2": resident_base, "4": tax,
         "6": n("tax_paid", "line 6")}
    if l["1c"] > l["1b"]:
        raise refuse('State ND Schedules', '1c', f"{name} line 1c cannot exceed line 1b.", f"{name} line 1c cannot exceed line 1b.")
    l["3"] = _ratio(l["1c"], l["2"]) if l["1c"] else ZERO
    l["5"] = whole(l["4"] * l["3"])
    if part_year:
        l["8"] = l["1b"]
        l["9"] = _ratio(l["1c"], l["8"]) if l["1c"] else ZERO
        l["10"] = whole(l["6"] * l["9"])
        l["11"] = min(l["5"], l["10"])
    else:
        l["7"] = min(l["5"], l["6"])
    return l


def nd1tc(table):
    require_state_package("ND")
    name = "Schedule ND-1TC"
    _known(name, table, TC)
    l = {k: nonneg(name, "line " + k, (table or {}).get(k, {}).get("amount") or "0") for k in TC}
    l["26"] = sum(l.values(), ZERO)
    return l
