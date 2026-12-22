"""Form 5227 (2025), Split-Interest Trust Information Return: Parts I-VI and Schedule A Part I.

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f5227--2025.pdf; i5227--2025.pdf (Part II: a loss
in one category does not reduce another; Part VI: line 4b is always completed; short tax years multiply
the annuity or unitrust amount by days / 365).

Entered: the allocation of deductions to the categories (lines 24a-26a), the split of current income
between excluded and net investment income, and the distributions from each category. The character
ordering of distributions, netting of capital gain classes, the SNIIC election, Schedule A Parts II-V,
Parts VII-IX and the 5% payout and 10% remainder tests are not built.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 5227"
SOURCES = {
    "f5227--2025.pdf": "cd2dd96d323da88ea52cbeb8d3c6d50c74c8dcba5ca73b0867362b815428638d",
    "i5227--2025.pdf": "821f441e90f7309e205767f448bbe84f9109c0523936e9272cbe6a7197c21576",
}
KINDS = ("lead", "annuity", "unitrust", "pooled", "other")
INCOME = ("1", "2a", "2b", "3", "4", "5", "6", "7")
PART_I = INCOME + ("9", "10", "11", "12", "14", "15", "17", "18", "19", "20", "21", "23", "24a", "25a", "26a")
CATEGORIES = {"a": "24b", "b": "25b", "c": "26b"}
COLUMNS = tuple(f"{c}_{part}" for c in CATEGORIES for part in ("excluded", "nii"))
ASSETS = ("1", "2", "3a", "3b", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9a", "9b", "10", "11a", "11b", "12")
LESS = ("3b", "5b", "9b", "11b")
LIABILITIES = ("14", "15", "16", "17", "18")
NET_ASSETS = ("20", "21a", "21b", "21c")


def _cent(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _total(values, keys):
    return sum((values[k] for k in keys), ZERO)


def _balance_sheet(given):
    out = {}
    for column in ("beginning", "end"):
        keys = ASSETS + LIABILITIES + NET_ASSETS
        e = lines(FORM, given.get(column), keys, signed=NET_ASSETS)
        e["13"] = _total(e, ASSETS) - 2 * _total(e, LESS)
        e["19"] = _total(e, LIABILITIES)
        e["22"] = _total(e, NET_ASSETS)
        e["23"] = e["19"] + e["22"]
        if e["13"] != e["23"]:
            raise refuse(FORM, "23", f"The {column} balance sheet does not balance: line 13 {e['13']}, line 23 {e['23']}.",
                         "Correct the balance sheet entries.")
        out[column] = e
    return out


def split_interest_return(*, kind, income, distributable=None, principal=None, set_aside=None,
                          balance_sheet=None, annuity=None, unitrust=None, days=None, reviewed):
    require_reviewed(FORM, "1", reviewed)
    if kind not in KINDS:
        raise refuse(FORM, "C", "Select the type of entity.", "Enter lead, annuity, unitrust, pooled or other.")
    section_664 = kind in ("annuity", "unitrust")
    e = lines(FORM, income, PART_I, signed=("3", "4", "5", "6", "7", "9", "10"))
    factor = None
    if days is not None:
        if type(days) is not int or not 1 <= days <= 365:
            raise refuse(FORM, "1b", "Days in a short tax year are a whole number from 1 to 365.", "Enter the days.")
        factor = Decimal(days) / Decimal(365)
    with localcontext(arithmetic_context()):
        p = dict(e)
        if e["2b"] > e["2a"]:
            raise refuse(FORM, "2b", "Qualified dividends are more than ordinary dividends.", "Correct line 2b.")
        p["8"] = _total(e, ("1", "2a", "3", "4", "5", "6", "7"))
        p["13"] = e["9"] + e["10"]
        p["16"] = e["14"] + e["15"]
        p["22"] = _total(e, ("17", "18", "19", "20", "21"))
        allocated = _total(e, ("24a", "25a", "26a"))
        if not section_664 and allocated:
            raise refuse(FORM, "24a", "Lines 24a-26b are for section 664 trusts only.", "Remove them.")
        if allocated > p["22"]:
            raise refuse(FORM, "24a", "Allocated deductions are more than line 22.", "Correct lines 24a-26a.")
        p["24b"], p["25b"], p["26b"] = p["8"] - e["24a"], p["13"] - e["25a"], p["16"] - e["26a"]

        part_ii = schedule_a = None
        if section_664:
            if type(distributable) is not dict or set(distributable) - {"prior", "current", "distributions"}:
                raise refuse(FORM, "1", "A section 664 trust needs Part II: prior, current and distributions.",
                             "Enter the Part II columns.")
            prior = lines(FORM, distributable.get("prior"), COLUMNS, signed=COLUMNS)
            current = lines(FORM, distributable.get("current"), COLUMNS, signed=COLUMNS)
            paid = lines(FORM, distributable.get("distributions"), COLUMNS)
            for c, line in CATEGORIES.items():
                if current[f"{c}_excluded"] + current[f"{c}_nii"] != p[line]:
                    raise refuse(FORM, "2", f"Part II line 2 column ({c}) must add to Part I line {line} ({p[line]}).",
                                 "Split the amount between excluded income and net investment income.")
            total = {k: prior[k] + current[k] for k in COLUMNS}
            for k in COLUMNS:
                if paid[k] > max(total[k], ZERO):
                    raise refuse(FORM, "2b", f"Distributions from {k} are more than its distributable income.",
                                 "Correct Schedule A line 2b.")
            part_ii = {"1": prior, "2": current, "3": total}
            schedule_a = {"1": total, "2b": paid, "3": {k: total[k] - paid[k] for k in COLUMNS}}
        elif distributable is not None:
            raise refuse(FORM, "1", "Part II is for section 664 trusts only.", "Remove it.")

        a = lines(FORM, principal, ("1", "2", "3"))
        b = lines(FORM, set_aside, ("5a", "7", "8"))
        a["4"] = _total(a, ("1", "2", "3"))
        b["5b"] = e["23"]
        b["6"] = b["5a"] + b["5b"]
        b["9"] = b["7"] + b["8"]
        b["10"] = b["6"] - b["9"]

        sheet = _balance_sheet(balance_sheet) if balance_sheet is not None else None
        part_v = part_vi = None
        if kind == "annuity":
            if type(annuity) is not dict:
                raise refuse(FORM, "1a", "Part V is required for an annuity trust.", "Enter lines 1a and 1b.")
            part_v = lines(FORM, annuity, ("1a", "1b"))
            part_v["required"] = part_v["1b"] if factor is None else _cent(part_v["1b"] * factor)
        elif annuity is not None:
            raise refuse(FORM, "1a", "Part V is for annuity trusts only.", "Remove it.")
        if kind == "unitrust":
            part_vi = _unitrust(unitrust, factor)
        elif unitrust is not None:
            raise refuse(FORM, "4a", "Part VI is for unitrusts only.", "Remove it.")
    return {"part_i": p, "part_ii": part_ii, "part_iii": {"a": a, "b": b}, "part_iv": sheet, "part_v": part_v,
            "part_vi": part_vi, "schedule_a_part_i": schedule_a, "sources": dict(SOURCES)}


def _unitrust(given, factor):
    if type(given) is not dict or given.get("method") not in ("fixed", "nicrut", "nimcrut"):
        raise refuse(FORM, "1", "Part VI needs the payment method: fixed, nicrut or nimcrut.", "Set the method.")
    method = given["method"]
    keys = ["13c", "19c"] + (["5a"] if method != "fixed" else []) + (["6a"] if method == "nimcrut" else [])
    e = lines(FORM, {k: v for k, v in given.items() if k not in ("method", "4a")}, tuple(keys))
    try:
        pct = Decimal(str(given["4a"]))
    except (KeyError, ArithmeticError):
        pct = None
    if pct is None or not ZERO < pct <= Decimal("100"):
        raise refuse(FORM, "4a", "Enter the unitrust fixed percentage.", "Enter line 4a as a percentage.")
    out = {**e, "method": method, "4a": pct}
    out["4b"] = _cent(max(e["13c"] - e["19c"], ZERO) * pct / 100)
    if method == "fixed":
        out["7"] = out["4b"]
    elif method == "nicrut":
        out["5b"] = out["7"] = min(out["4b"], e["5a"])
    else:
        out["6b"] = out["4b"] + e["6a"]
        out["7"] = min(e["5a"], out["6b"])
        out["8"] = out["6b"] - out["7"]
    out["required"] = out["7"] if factor is None else _cent(out["7"] * factor)
    if factor is not None and method != "fixed":
        raise refuse(FORM, "7", "A short year with an income exception is not built.",
                     "Figure the unitrust amount outside Taxora.")
    return out
