"""Form 1120-FSC (Rev. December 2025): Schedules B, E, F and G arithmetic and the page 1 balance.

Source (pinned, data/irs-2025-pdf-sha256.json): f1120fsc--2025.pdf (both pricing columns, the Schedule E
exemption percentages, lines 9-18 and 16-20 of Schedule B, and lines 1-6 of page 1).

Pricing-rule results, cost of goods sold, Schedule F amounts and the Schedule J tax are reviewed entries.
Not built: the small FSC limitation (lines 6b-6h; a small FSC is refused), Schedule A, the balance sheet and
printing.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1120-FSC"
SOURCES = {
    "f1120fsc--2025.pdf": "4d626e0158ab3a5c8cfb82369d8a01171360971801b4503273d80b4524d9c4bf",
}
COLUMN = ("1", "2", "3a", "3b", "4", "5", "7", "F1", "F2", "F3", "F5", "G1a", "G1b", "G1c", "G1d", "G1e",
          "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11", "G12", "G13", "G14")
NONFOREIGN = tuple(str(n) for n in range(7, 17)) + ("18",)
PAYMENTS = ("2a", "2b", "2c", "2e", "2f", "2g", "3")


def exemption_percentages(c_corporation_share):
    share = Decimal(str(c_corporation_share))
    if not 0 <= share <= 1:
        raise refuse(FORM, "E-1", "The C corporation share is a decimal from 0 to 1.", "Refigure line 1.")
    places = Decimal("0.00001")
    return {"2d": (Decimal("0.32000") - share * Decimal("0.02000")).quantize(places, ROUND_HALF_UP),
            "3d": (Decimal("0.69565") - share * Decimal("0.04348")).quantize(places, ROUND_HALF_UP)}


def prepare(*, column_a, column_b, c_corporation_share, nonforeign, payments, total_tax, reviewed,
            small_fsc=False, nontaxable_b="0", nol="0", dividends_deduction="0"):
    require_reviewed(FORM, "B-1", reviewed)
    if small_fsc:
        raise refuse(FORM, "B-6b", "The small FSC limitation is not built.", "Prepare this return by hand.")
    percents = exemption_percentages(c_corporation_share)
    columns = {}
    for name, given, percent in (("a", column_a, percents["3d"]), ("b", column_b, percents["2d"])):
        v = lines(FORM, given, COLUMN)
        v["6a"] = sum((v[k] for k in ("1", "2", "3a", "3b", "4", "5")), ZERO)
        v["8"] = v["6a"] - v["7"]
        v["10"] = (v["8"] * percent).quantize(ZERO, ROUND_HALF_UP)
        v["11"] = v["8"] - v["10"]
        v["G1f"] = sum((v["G1" + k] for k in "abcde"), ZERO)
        v["G15"] = v["G1f"] + sum((v[f"G{n}"] for n in range(2, 15)), ZERO)
        v["G17"] = (v["G15"] * percent).quantize(ZERO, ROUND_HALF_UP)
        v["G18"] = v["12"] = v["G15"] - v["G17"]
        v["13"] = v["11"] - v["12"]
        v["F4"] = v["F1"] + v["F2"] + v["F3"]
        v["F6"] = v["14"] = v["F4"] - v["F5"]
        v["15"] = v["13"] + v["14"]
        columns[name] = v
    f = lines(FORM, nonforeign, NONFOREIGN)
    out = {"16": columns["a"]["15"] + columns["b"]["15"] - amount(FORM, "16", "nontaxable income", nontaxable_b)}
    f["17"] = sum((f[str(n)] for n in range(7, 17)), ZERO)
    out["17"] = f["19"] = f["17"] - f["18"]
    out["18"] = out["16"] + out["17"]
    out["19c"] = (amount(FORM, "19a", "NOL deduction", nol, signed=False)
                  + amount(FORM, "19b", "dividends-received deduction", dividends_deduction))
    out["20"] = out["18"] - out["19c"]
    p = lines(FORM, payments, PAYMENTS)
    p["1"] = amount(FORM, "1", "total tax", total_tax)
    p["2d"] = p["2a"] + p["2b"] - p["2c"]
    p["2h"] = p["2d"] + p["2e"] + p["2f"] + p["2g"]
    owed = p["1"] + p["3"] - p["2h"]
    p["4"], p["5"] = max(owed, ZERO), max(-owed, ZERO)
    return {"percentages": percents, "columns": columns, "schedule_f": f, "lines": out, "page1": p,
            "sources": dict(SOURCES)}
