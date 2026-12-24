"""Kansas 2025 Form K-41, fiduciary income tax return, Parts I to IV.

Sources (pinned in data/ks-2025-sources-sha256.json): k-4125.pdf (Form K-41 2025 with the tax computation schedule) and
k-41inst25.pdf (2025 instructions).
  Part I: 25f = 25a to 25e; 26h = 26a to 26g; 27 = 25f - 26h.
  Part II: the modification is shared by the percentages of column C (beneficiaries, charitable beneficiaries and the
  fiduciary, together 100%); column D = line 27 x column C. Line 2 is the fiduciary's line (j) share, or line 27 when
  there are no beneficiaries (residents only; nonresidents make no modification).
  1 = federal taxable income (residents) or Part III line 49 column D (nonresidents); 3 = 1 + 2.
  4 (tax computation schedule): 5.2% of line 3 up to $23,000; $1,196 plus 5.58% of the excess.
  5 = 13% of the federal Form 4972 tax on the ordinary income portion; 6 = Part IV column E total;
  7 = 4 + 5 + 6; 10 = 8 + 9; 11 = 7 - 10, not below zero; 19 = 12 to 17 - 18; 20 = 11 - 19 when 11 is greater;
  23 = 20 + 21 + 22; 24 = 19 - 11 when 19 is greater.
  Part III (nonresident): exemption in column D = the federal exemption x (line 44 column D / line 44 column B);
  49D = 44D - (45D + 46aD + 46bD + 47D). Part IV: column D = line 49 column C x the beneficiary's percentage;
  column E = 2.5% of column D. The withholding is paid with the K-41 when it is $5 or more (instructions).
Readings: amounts are rounded to whole dollars (the form shows no cents rule); a negative line 3 has no tax; the Part III
  exemption ratio is not rounded before it is applied and is limited to 0 to 1.
Refused: unreviewed input, a modification on a nonresident return, Part II percentages that don't add to 100, line 8
  on a nonresident return, unknown lines.
Entered, not computed: lines 8, 9 (credit schedules), 12-18, 21, 22, Part III columns B to D before line 47 and
  line 49 column C. Not built: Form K-18 printing, the line 8 credit worksheet, printing and a screen.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Kansas K-41"
RESIDENCY = ("resident", "nonresident")
ENTRY_CHOICES = {"residency": RESIDENCY}
WITHHOLDING_RATE = Decimal("0.025")


def tax(amount):
    """K-41 2025 tax computation schedule."""
    require_state_package("KS")
    a = max(Decimal(amount), ZERO)
    if a <= 23000:
        return whole(a * Decimal("0.052"))
    return whole(Decimal(1196) + (a - 23000) * Decimal("0.0558"))


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _lines(label, given, allowed, negative=()):
    given = dict(given or {})
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")
    return {k: _amt(f"{label} line {k}", given.get(k), k in negative) for k in allowed}


def compute_k41(*, residency="resident", federal_taxable_income="0", modifications=None, shares=None,
                part3=None, kansas_source_income="0", nonresident_beneficiaries=(), lump_sum_federal_tax="0",
                credits=None, payments=None, reviewed=False):
    """modifications: Part I lines 25a-25e and 26a-26g. shares: Part II percentages {"resident": [..], "nonresident":
    [..], "charitable": pct, "fiduciary": pct}. part3 (nonresident): {"44B", "44D", "45D", "46aD", "46bD",
    "federal_exemption"} (44B and 44D signed). kansas_source_income: Part III line 49 column C (resident with nonresident
    beneficiaries). nonresident_beneficiaries: Part IV column C percentages. credits: 8, 9. payments: 12-18, 21, 22.
    """
    require_state_package("KS")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if residency not in RESIDENCY:
        raise ValueError(f"{_P}: residency must be resident or nonresident.")
    resident = residency == "resident"
    out = {}
    m = _lines("Part I", modifications, ("25a", "25b", "25c", "25d", "25e", "26a", "26b", "26c", "26d", "26e", "26f", "26g"))
    if not resident and any(m.values()):
        raise ValueError(f"{_P}: no modification is made for a nonresident estate or trust.")
    out.update(m)
    out["25f"] = sum((m[k] for k in ("25a", "25b", "25c", "25d", "25e")), ZERO)
    out["26h"] = sum((m[k] for k in ("26a", "26b", "26c", "26d", "26e", "26f", "26g")), ZERO)
    out["27"] = out["25f"] - out["26h"]
    # Part II
    if shares:
        sh = dict(shares)
        if set(sh) - {"resident", "nonresident", "charitable", "fiduciary"}:
            raise ValueError(f"{_P} Part II takes resident, nonresident, charitable and fiduciary percentages.")
        res, non = list(sh.get("resident") or ()), list(sh.get("nonresident") or ())
        if len(res) > 4 or len(non) > 5:
            raise ValueError(f"{_P} Part II has lines (a)-(d) for residents and (e)-(i) for nonresidents.")
        pct = [Decimal(str(x)) for x in res + non] + [Decimal(str(sh.get("charitable") or 0)), Decimal(str(sh.get("fiduciary") or 0))]
        if any(p < 0 for p in pct) or sum(pct, ZERO) != 100:
            raise ValueError(f"{_P} Part II column C must total 100%.")
        for i, p in enumerate(pct[:-2]):
            key = "abcdefghi"[i] if i < len(res) else "efghi"[i - len(res)]
            out[f"II_{key}_C"], out[f"II_{key}_D"] = p, whole(out["27"] * p / 100)
        out["II_charitable_C"], out["II_charitable_D"] = pct[-2], whole(out["27"] * pct[-2] / 100)
        out["II_j_C"], out["II_j_D"] = pct[-1], whole(out["27"] * pct[-1] / 100)
        out["2"] = out["II_j_D"] if resident else ZERO
    else:
        out["2"] = out["27"] if resident else ZERO
    # Part III and line 1
    if resident:
        if part3:
            raise ValueError(f"{_P}: Part III column D is for nonresident estates and trusts.")
        out["1"] = _amt("line 1", federal_taxable_income, True)
    else:
        p3 = _lines("Part III", part3, ("44B", "44D", "45D", "46aD", "46bD", "federal_exemption"), negative=("44B", "44D"))
        out.update({"III_" + k: v for k, v in p3.items()})
        ratio = min(max(p3["44D"] / p3["44B"], ZERO), Decimal(1)) if p3["44B"] > 0 else ZERO
        out["III_47D"] = whole(p3["federal_exemption"] * ratio)
        out["III_49D"] = p3["44D"] - (p3["45D"] + p3["46aD"] + p3["46bD"] + out["III_47D"])
        out["1"] = out["III_49D"]
    out["3"] = out["1"] + out["2"]
    out["4"] = tax(out["3"])
    out["5"] = whole(_amt("federal Form 4972 tax", lump_sum_federal_tax) * Decimal("0.13"))
    # Part IV
    out["III_49C"] = _amt("Part III line 49 column C", kansas_source_income, True)
    benes = [Decimal(str(p)) for p in nonresident_beneficiaries if p not in (None, "")]
    if len(benes) > 4:
        raise ValueError(f"{_P} Part IV has lines (a) through (d).")
    out["III_50C"] = sum(benes, ZERO)
    out["III_51C"] = whole(out["III_49C"] * out["III_50C"] / 100)
    total_e = ZERO
    for i, p in enumerate(benes):
        d = whole(max(out["III_49C"], ZERO) * p / 100)
        e = whole(d * WITHHOLDING_RATE)
        out[f"IV_{'abcd'[i]}_C"], out[f"IV_{'abcd'[i]}_D"], out[f"IV_{'abcd'[i]}_E"] = p, d, e
        total_e += e
    out["IV_E_total"] = total_e
    out["6"] = total_e if total_e >= 5 else ZERO
    out["7"] = out["4"] + out["5"] + out["6"]
    c = _lines("credit", credits, ("8", "9"))
    if c["8"] and not resident:
        raise ValueError(f"{_P} line 8 is for resident estates and trusts only.")
    out.update(c)
    out["10"] = c["8"] + c["9"]
    out["11"] = max(out["7"] - out["10"], ZERO)
    pm = _lines("payment", payments, ("12", "13", "14", "15", "16", "17", "18", "21", "22"))
    out.update(pm)
    out["19"] = sum((pm[k] for k in ("12", "13", "14", "15", "16", "17")), ZERO) - pm["18"]
    out["20"] = max(out["11"] - out["19"], ZERO)
    out["23"] = out["20"] + pm["21"] + pm["22"] if out["20"] else ZERO
    out["24"] = max(out["19"] - out["11"], ZERO)
    return out
