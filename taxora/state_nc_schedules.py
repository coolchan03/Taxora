"""North Carolina 2025 schedules behind Form D-400: Schedule S, Schedule PN with PN-1, and Form D-400TC.

Sources (pinned in data/nc-2025-sources-sha256.json): the 2025 web fill-in forms and the D-401 instruction booklet.
  Schedule S: 16 = 1-14 (D-400 line 7); 23f and 24f add the 20% installments a-e; 38c = 38a + 38b;
  41 = 17-22, 23f, 24f, 25-37, 38c, 39 (D-400 line 9). Lines 15 and 40 are reserved.
  Schedule PN: column A adjustments come from Schedule S; 16 = 1-15; 18 = 17a-17e; 20 = 19a-19h; 21 = 16 + 18 - 20;
  24 = 22 / 23, four places. 17e and 19h come from Schedule PN-1.
  D-400TC: line 3 = 2 / 1 (four places), 5 = 4 x 3, 7a = smaller of 5 and 6, one worksheet per state;
  16 = 7a + 8 + 9 + 10b + 11b + 12 + 13 + 14; 18 = smaller of 16 and 17; 20 = 18 + 19, not above D-400 line 15.
Refused: a North Carolina part above column A on a line that cannot be negative, a column A amount typed on an adjustment line,
a credit above the tax, a nonresident's Part 1 credit. Entered: every Schedule S amount (the 85% add-backs and 20% installments
are not computed), Form NC-Rehab and NC-478 amounts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ADDITIONS = {"1": "interest from other states' obligations", "2": "deferred gains, opportunity fund", "3": "bonus depreciation (85%)",
             "4": "section 179 expense (85%)", "5": "S corporation built-in gains tax", "6": "federal basis over State basis",
             "7": "federal net operating loss", "8": "income tax deducted by an entity", "9": "529 plan withdrawal",
             "10": "principal residence debt discharge", "11": "education loan payments by employer",
             "12": "expenses of exempt income", "13": "student loan discharge", "14": "taxed pass-through entity loss"}
_YEARS = dict(zip("abcde", range(2020, 2025)))
DEDUCTIONS = {"17": "state or local income tax refund", "18": "U.S. obligation interest", "19": "Social Security and railroad retirement",
              "20": "Bailey settlement retirement", "21": "Uniformed Services retirement", "22": "bonus asset basis",
              **{f"23{c}": f"bonus depreciation, {y}" for c, y in _YEARS.items()},
              **{f"24{c}": f"section 179 expense, {y}" for c, y in _YEARS.items()},
              "25": "section 1400Z-2 gain", "26": "exempt N.C. obligations before July 1, 1995", "27": "exempt income, federally recognized tribe",
              "28": "State basis over federal basis", "29": "expense reduced by a federal credit", "30": "education savings account",
              "31": "disaster relief payments", "32": "economic incentive payments", "33": "N.C. grant payments", "34": "NOL carryback",
              "35": "excess NOL carryforward", "36": "excess business loss", "37": "business interest limitation",
              "38a": "taxed pass-through income, N.C. sourced", "38b": "taxed pass-through income, not N.C. sourced", "39": "N.C. net operating loss"}
SCHEDULE_S = grid(tuple((k, f"Line {k}: {v}") for k, v in {**ADDITIONS, **DEDUCTIONS}.items()), ("amount", "Amount"))
INCOME = ("wages", "taxable interest", "taxable dividends", "state tax refunds", "alimony received", "business income or loss",
          "capital gain or loss", "other gains or losses", "IRA distributions", "pensions and annuities",
          "rents, partnerships, S corporations, estates, trusts", "farm income or loss", "unemployment compensation",
          "Social Security and railroad retirement", "other income")
_LOSS = ("6", "7", "8", "11", "12", "15")
_PN = {"17a": "1", "17b": "2", "17c": "3", "17d": "4", "19a": "17", "19b": "18", "19c": "19", "19d": "20", "19e": "22", "19f": "23f", "19g": "24f"}
_PN1 = {**{str(n - 4): str(n) for n in range(5, 15)}, "13": "21", **{str(n - 11): str(n) for n in range(25, 38)},
        "27a": "38a", "27b": "38b", "28": "39"}
_ADJUST = {**{v: k for k, v in _PN.items()}, **{v: "PN-1 " + k for k, v in _PN1.items()}}
_ALL = {**ADDITIONS, **DEDUCTIONS, "23f": "bonus depreciation", "24f": "section 179 expense"}
SCHEDULE_PN = grid((*((str(n), f"Line {n}: {v}") for n, v in enumerate(INCOME, 1)),
                    *(("S" + k, f"Schedule S line {k}: {_ALL[k]} (column B only)") for k in _ADJUST)),
                   ("A", "A: all sources"), ("B", "B: North Carolina"))
CREDITS = {"8": "income-producing historic structure (3D)", "9": "nonincome-producing historic structure (3D)",
           "10a": "income-producing mill expenditures (3H)", "10b": "income-producing mill credit", "11a": "nonincome mill expenses (3H)",
           "11b": "nonincome mill credit", "12": "income-producing structure (3L, NC-Rehab)", "13": "nonincome structure (3L, NC-Rehab)",
           "14": "credits carried over", "19": "Form NC-478 credits"}
D400TC = record(Box("states", "Part 1: tax paid to other states or countries",
                    rows(("total_income", "Line 1: total income while a resident"), ("taxed_income", "Line 2: part taxed by the other state"),
                         ("net_tax_paid", "Line 6: net tax paid to it"))),
                *((f"line_{k}", f"Line {k}: {v}") for k, v in CREDITS.items()))


def schedule_s(*, amounts):
    """Schedule S lines from {line: {"amount": value}}; 16 goes to D-400 line 7 and 41 to line 9."""
    require_state_package("NC")
    name = "North Carolina Schedule S"
    for k in amounts:
        if k not in ADDITIONS and k not in DEDUCTIONS:
            raise refuse('State NC Schedules', 'see message', f"{name} has no entry line {k}.", f"{name} has no entry line {k}.")
    l = {k: nonneg(name, "line " + k, (amounts.get(k) or {}).get("amount", "0")) for k in (*ADDITIONS, *DEDUCTIONS)}
    l["16"] = sum((l[k] for k in ADDITIONS), ZERO)
    l["23f"], l["24f"] = (sum((l[n + c] for c in "abcde"), ZERO) for n in ("23", "24"))
    l["38c"] = l["38a"] + l["38b"]
    l["41"] = sum((l[k] for k in DEDUCTIONS), ZERO)
    return l


def schedule_pn(*, columns, schedule_s_lines=None):
    """(Schedule PN lines, Schedule PN-1 lines). PN line 24 goes to D-400 line 13."""
    require_state_package("NC")
    name, s = "North Carolina Schedule PN", schedule_s_lines or {}
    income = [str(n) for n in range(1, 16)]
    for k in columns:
        if k not in income and k.removeprefix("S") not in _ADJUST:
            raise refuse('State NC Schedules', 'see message', f"{name} has no entry line {k}.", f"{name} has no entry line {k}.")
    l, m = {}, {}
    for k in income:
        for c in "AB":
            v = (columns.get(k) or {}).get(c, "0")
            l[f"{k}_{c}"] = signed(v) if k in _LOSS else nonneg(name, f"line {k} column {c}", v)
    for table, out in ((_PN, l), (_PN1, m)):
        for line, source in table.items():
            cell = columns.get("S" + source) or {}
            out[line + "_A"] = Decimal(s.get(source, ZERO))
            if "A" in cell and signed(cell["A"]) != out[line + "_A"]:
                raise refuse('State NC Schedules', 'see message', f"{name} column A of Schedule S line {source} comes from Schedule S.", f"{name} column A of Schedule S line {source} comes from Schedule S.")
            out[line + "_B"] = nonneg(name, f"line {line} column B", cell.get("B", "0"))
    for out, keys in ((l, [k for k in (*income, *_PN) if k not in _LOSS]), (m, _PN1)):
        for k in keys:
            if out[k + "_B"] > out[k + "_A"]:
                raise refuse('State NC Schedules', 'see message', f"{name} line {k}: the North Carolina part cannot exceed column A.", f"{name} line {k}: the North Carolina part cannot exceed column A.")
    for c in "AB":
        add = lambda out, keys: sum((out[f"{k}_{c}"] for k in keys), ZERO)
        m["12_" + c] = l["17e_" + c] = add(m, [str(n) for n in range(1, 11)])
        m["30_" + c] = l["19h_" + c] = add(m, [k for k in _PN1 if int(k[:2]) > 12])
        l["16_" + c] = add(l, income)
        l["18_" + c] = add(l, ["17" + x for x in "abcde"])
        l["20_" + c] = add(l, ["19" + x for x in "abcdefgh"])
        l["21_" + c] = l["16_" + c] + l["18_" + c] - l["20_" + c]
    l["22"], l["23"] = l["21_B"], l["21_A"]
    if l["23"] <= 0:
        raise refuse('State NC Schedules', '23', f"{name} line 23 must be more than zero.", f"{name} line 23 must be more than zero.")
    l["24"] = max(Decimal("0.0000"), (l["22"] / l["23"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
    return l, m


def d400tc(*, tax_line_15, states=(), nonresident=False, **amounts):
    """Form D-400TC; line 20 goes to D-400 line 16."""
    require_state_package("NC")
    name = "North Carolina Form D-400TC"
    unknown = sorted(set(amounts) - {"line_" + k for k in CREDITS})
    if unknown:
        raise refuse('State NC Schedules', 'n/a', f"{name} has no entry {unknown[0]}.", f"{name} has no entry {unknown[0]}.")
    l = {k: nonneg(name, "line " + k, amounts.get("line_" + k, "0")) for k in CREDITS}
    tax = signed(str(tax_line_15))
    l["7a"], l["7b"] = ZERO, Decimal(len(states))
    if states and nonresident:
        raise refuse('State NC Schedules', 'n/a', f"{name} the credit for tax paid to another state is for North Carolina residents only.", f"{name} the credit for tax paid to another state is for North Carolina residents only.")
    for state in states:
        total, other = signed(state.get("total_income", "0")), nonneg(name, "line 2", state.get("taxed_income", "0"))
        paid = nonneg(name, "line 6", state.get("net_tax_paid", "0"))
        if total <= 0 or other > total:
            raise refuse('State NC Schedules', '1', f"{name} line 1 must be above zero and at least line 2.", f"{name} line 1 must be above zero and at least line 2.")
        ratio = (other / total).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        credit = whole(tax * ratio)
        if len(states) == 1:                               # with several states the form leaves lines 1-6 blank
            l.update({"1": total, "2": other, "3": ratio, "4": tax, "5": credit, "6": paid})
        l["7a"] += min(credit, paid)
    l["16"] = sum((l[k] for k in ("7a", "8", "9", "10b", "11b", "12", "13", "14")), ZERO)
    l["17"] = tax
    l["18"] = min(l["16"], l["17"])
    l["20"] = l["18"] + l["19"]
    if l["20"] > tax:
        raise refuse('State NC Schedules', '20', f"{name} line 20 cannot exceed the tax on D-400 line 15.", f"{name} line 20 cannot exceed the tax on D-400 line 15.")
    return l
