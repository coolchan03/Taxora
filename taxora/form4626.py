"""Form 4626 (2025), Alternative Minimum Tax - Corporations (CAMT), from reviewed entries.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f4626--2025.pdf; i4626--2025.pdf (line 7 and
line 15: average over the years the corporation existed, short years annualized by 12 / months;
Part II line 5: the financial statement net operating loss is the lesser of the carryovers or 80% of
AFSI before it).

Built: Part I (the $1 billion test and the $100 million FPMG test), Part II lines 1-13, Part III,
Part IV Section I, Part VI Section II. Every AFSI amount and adjustment is a reviewed entry, entered
with its sign (a reduction is negative). Not built: the safe harbor worksheet, Part IV Sections II and
III, Part V, the Part VI Section I CFC list and Schedule A. Reserved lines are refused.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 4626"
SOURCES = {
    "f4626--2025.pdf": "dd9f8eef57d8cf19cf9e7d5ee33875b671d54134d7e8a3a11c6134eeb9e15668",
    "i4626--2025.pdf": "e71ad5f7fdbba13181b72a9dd9346abc6cb168fe0cfd6d41b930b0e1d1b031cf",
}
CENT = Decimal("0.01")
BASE = ("1a", "1b", "1c", "1d")
ADJ_I = tuple("2" + c for c in "abcdefghijklmnoz")
ADJ_II = tuple("2" + c for c in "acdefghijklmnopqrz")
PART_III = ("1", "2", "3", "4", "5", "6z")


def _cent(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _months(row):
    months = row.get("months", 12)
    if type(months) is not int or not 1 <= months <= 12:
        raise refuse(FORM, "7", "Months in a preceding year must be a whole number from 1 to 12.",
                     "Enter the months in that tax year.")
    return months


def _average(values, months):
    total = sum((v if m == 12 else v * 12 / m for v, m in zip(values, months)), ZERO)
    return _cent(total / len(values))


def applicable_corporation(*, years, fpmg):
    """Part I. years: one to three preceding years (only years the corporation existed), first preceding
    first, each {"amounts": {line: value}, "months": 12}. FPMG years also carry lines 10b, 11a, 11b."""
    if type(years) not in (list, tuple) or not 1 <= len(years) <= 3 or any(type(y) is not dict for y in years):
        raise refuse(FORM, "1", "Part I needs one to three preceding years.",
                     "Enter each preceding year in which the corporation existed.")
    extra = ("10b", "11a", "11b") if fpmg else ()
    cols = []
    for y in years:
        e = lines(FORM, y.get("amounts"), BASE + ADJ_I + extra, signed=BASE + ADJ_I + ("10b", "11a"))
        if e["2c"] < ZERO:
            raise refuse(FORM, "2c", "Line 2c is zero or more.", "Enter -0- for a net CFC loss.")
        col = dict(e)
        col["1f"] = sum((e[k] for k in BASE), ZERO)
        col["4"] = sum((e[k] for k in ADJ_I), ZERO)
        col["5"] = col["1f"] + col["4"]
        if fpmg:
            col["10a"] = col["5"]
            col["10c"] = col["10a"] + e["10b"]
            col["12"] = e["11a"] + e["11b"]
            col["13"] = col["10c"] + col["12"]
        cols.append(col)
    months = [_months(y) for y in years]
    out = {"columns": cols, "6": sum((c["5"] for c in cols), ZERO),
           "7": _average([c["5"] for c in cols], months)}
    out["8"] = out["7"] > Decimal("1000000000")
    applicable = out["8"]
    if applicable and fpmg:
        out["14"] = sum((c["13"] for c in cols), ZERO)
        out["15"] = _average([c["13"] for c in cols], months)
        out["16"] = applicable = out["15"] >= Decimal("100000000")
    out["applicable"] = applicable
    return out


def camt(*, afs, regular_tax, base_erosion_tax="0", fsnol_carryover="0", certain_taxes=None,
         cfc_adjustment=None, domestic_foreign_taxes=None, cfc_foreign_taxes=None):
    """Part II with Parts III, IV Section I and VI Section II."""
    e = lines(FORM, afs, BASE + ADJ_II, signed=BASE + ADJ_II)
    out = dict(e)
    if certain_taxes is not None:
        if (afs or {}).get("2g") is not None:
            raise refuse(FORM, "2g", "Line 2g comes from Part III.", "Remove the line 2g entry.")
        part3 = lines(FORM, certain_taxes, PART_III, signed=PART_III)
        part3["7"] = sum(part3.values(), ZERO)
        out["part_iii"], out["2g"] = part3, part3["7"]
    part6 = None
    if cfc_adjustment is not None:
        if (afs or {}).get("2e") is not None:
            raise refuse(FORM, "2e", "Line 2e comes from Part VI.", "Remove the line 2e entry.")
        part6 = lines(FORM, cfc_adjustment, ("1", "2"), signed=("1", "2"))
        if part6["2"] > ZERO:
            raise refuse(FORM, "2", "The prior negative adjustment (Part VI) is zero or negative.",
                         "Enter the carried negative adjustment as a negative number.")
        part6["3"] = max(part6["1"] + part6["2"], ZERO)
        part6["4"] = min(part6["1"] + part6["2"], ZERO)
        out["part_vi"], out["2e"] = part6, part6["3"]
    with localcontext(arithmetic_context()):
        out["1f"] = sum((out[k] for k in BASE), ZERO)
        out["3"] = sum((out[k] for k in ADJ_II), ZERO)
        out["4"] = out["1f"] + out["3"]
        carry = amount(FORM, "5", "financial statement NOL carryovers", fsnol_carryover)
        out["5"] = min(carry, _cent(max(out["4"], ZERO) * Decimal("0.80")))
        out["6"] = max(out["4"] - out["5"], ZERO)
        out["7"] = _cent(out["6"] * Decimal("0.15"))
        domestic = lines(FORM, domestic_foreign_taxes, tuple("1" + c for c in "abcdefg"),
                         signed=tuple("1" + c for c in "bcdefg"))
        ftc = {**domestic, "2": sum(domestic.values(), ZERO)}
        ftc["3h"] = ZERO
        if cfc_foreign_taxes is not None:
            c = lines(FORM, cfc_foreign_taxes, ("3a", "3b", "3c"), signed=("3b",))
            if part6 is None:
                raise refuse(FORM, "3f", "Part IV line 3f comes from Part VI.", "Complete Part VI first.")
            ftc.update(c)
            ftc["3d"] = c["3a"] + c["3b"] + c["3c"]
            ftc["3f"] = part6["3"]
            ftc["3g"] = _cent(part6["3"] * Decimal("0.15"))
            ftc["3h"] = max(min(ftc["3d"], ftc["3g"]), ZERO)
        ftc["6"] = ftc["2"] + ftc["3h"]
        if ftc["6"] < ZERO:
            raise refuse(FORM, "8", "The CAMT foreign tax credit cannot be negative.", "Check Part IV.")
        out["part_iv"], out["8"] = ftc, ftc["6"]
        out["9"] = max(out["7"] - out["8"], ZERO)
        out["10"] = amount(FORM, "10", "regular tax liability", regular_tax)
        out["11"] = amount(FORM, "11", "base erosion minimum tax", base_erosion_tax)
        out["12"] = out["10"] + out["11"]
        out["13"] = max(out["9"] - out["12"], ZERO)
    return out


def corporate_amt(*, determined_previously, fpmg, years=None, part_ii=None, reviewed):
    require_reviewed(FORM, "1", reviewed)
    if type(determined_previously) is not bool or type(fpmg) is not bool:
        raise refuse(FORM, "C", "Answer questions B and C yes or no.", "Set both answers.")
    part_i = None
    if not determined_previously:
        part_i = applicable_corporation(years=years, fpmg=fpmg)
        if not part_i["applicable"]:
            if part_ii is not None:
                raise refuse(FORM, "8", "Part I shows this is not an applicable corporation.",
                             "Remove the Part II entries.")
            return {"applicable": False, "part_i": part_i, "part_ii": None, "sources": dict(SOURCES)}
    elif years is not None:
        raise refuse(FORM, "C", "Part I is skipped for a corporation already determined applicable.",
                     "Remove the Part I years.")
    if type(part_ii) is not dict:
        raise refuse(FORM, "1a", "Part II entries are required.", "Enter the Part II amounts.")
    return {"applicable": True, "part_i": part_i, "part_ii": camt(**part_ii), "sources": dict(SOURCES)}
