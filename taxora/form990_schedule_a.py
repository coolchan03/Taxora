"""Schedule A (Form 990) 2025: public support tests, Part II and Part III.

Sources: f990sa--2025.pdf (Part II lines 1-18, Part III lines 1-20) and i990sa--2025.pdf:
- Part II line 5 (column (f) only): for each donor other than a governmental unit or a
  publicly supported organization, the part of the donor's 2021-2025 contributions on line 1
  that exceeds 2% of line 11, column (f). Related donors (section 4946(a)(1)(C)-(G)) count
  as one person; the caller groups them before entry.
- Line 14 = line 6 (f) / line 11 (f), reported rounded to the nearest hundredth of a percent.
- Lines 16a/16b: 33 1/3% or more for 2025 or 2024; 17a/17b: 10% or more with the
  facts-and-circumstances test met (a reviewed attestation); otherwise line 18.
- Part III line 7b: for each payer other than a disqualified person, the amount on lines 2
  and 3 for a year that exceeds the greater of $5,000 or 1% of line 13 for that year.
- Line 15 = line 8 (f) / line 13 (f), rounded to hundredths; line 17 = line 10c (f) / line 13
  (f), rounded to a whole percent. Line 19a: line 15 more than 33 1/3% and line 17 not more
  than 33 1/3% (19b the same with the 2024 figures); otherwise line 20.
The tests compare the unrounded ratios with one-third and 10%; the rounded percentages are
what prints. First-five-years organizations (Part II line 13, Part III line 14) stop there.
Unusual grants are left off line 1 by the caller. Parts I and IV-VI are not built.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

FORM = "Schedule A (Form 990)"
ZERO = Decimal("0.00")
YEARS = ("2021", "2022", "2023", "2024", "2025")
COLS = ("a", "b", "c", "d", "e")
ONE_THIRD = Decimal(1) / Decimal(3)
TEN_PCT = Decimal("0.10")
TWO_PCT = Decimal("0.02")
ONE_PCT = Decimal("0.01")
FIVE_THOUSAND = Decimal("5000.00")
CENT = Decimal("0.01")


def _amt(label, value):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing {FORM} {label}; enter 0 if none.", f"Missing {FORM} {label}; enter 0 if none.")
    v = money(str(value))
    if v < 0:
        raise refuse(FORM, 'n/a', f"{FORM} {label} can't be negative.", f"{FORM} {label} can't be negative.")
    return v


def _signed(label, value):
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing {FORM} {label}; enter 0 if none.", f"Missing {FORM} {label}; enter 0 if none.")
    return money(str(value))


def _row(entries, line, part, *, signed=False):
    vals = list((entries or {}).get(line, ["0"] * 5))
    if len(vals) != 5:
        raise refuse(FORM, 'see message', f"{FORM} {part} line {line} needs five years, 2021 through 2025.", f"{FORM} {part} line {line} needs five years, 2021 through 2025.")
    conv = _signed if signed else _amt
    row = {c: conv(f"{part} line {line} ({c})", v) for c, v in zip(COLS, vals)}
    row["f"] = sum((row[c] for c in COLS), ZERO)
    return row


def _add(*rows):
    out = {c: sum((r[c] for r in rows), ZERO) for c in COLS}
    out["f"] = sum((out[c] for c in COLS), ZERO)
    return out


def _pct(numerator, denominator, places):
    if denominator <= 0:
        raise refuse(FORM, 'n/a', f"{FORM}: total support must be more than zero.", f"{FORM}: total support must be more than zero.")
    ratio = numerator / denominator
    return ratio, (ratio * 100).quantize(places, rounding=ROUND_HALF_UP)


def _prior_pct(label, value):
    if value is None:
        return None
    v = Decimal(str(value))
    if v < 0 or v > 100:
        raise refuse(FORM, 'n/a', f"{FORM} {label} must be a percentage from 0 to 100.", f"{FORM} {label} must be a percentage from 0 to 100.")
    return v


def part2(entries, *, donors=(), first_five_years=False, prior_year_pct=None,
          facts_and_circumstances=False):
    """Part II. entries: lines 1, 2, 3, 8, 9, 10 as five amounts (2021-2025) and line 12 as
    one amount. donors: [{"name", "amounts": five amounts, "excluded": bool}], where excluded
    marks a governmental unit or publicly supported organization (no 2% limit)."""
    e = dict(entries or {})
    extra = set(e) - {"1", "2", "3", "8", "9", "10", "12"}
    if extra:
        raise refuse(FORM, 'n/a', f"Unknown {FORM} Part II lines: {sorted(extra)}.", f"Unknown {FORM} Part II lines: {sorted(extra)}.")
    out = {k: _row(e, k, "Part II") for k in ("1", "2", "3", "8", "10")}
    out["9"] = _row(e, "9", "Part II", signed=True)
    out["4"] = _add(out["1"], out["2"], out["3"])
    out["7"] = out["4"]
    out["11"] = _add(out["7"], out["8"], out["9"], out["10"])
    out["12"] = _amt("Part II line 12", e.get("12", "0"))
    limit = (out["11"]["f"] * TWO_PCT).quantize(CENT, rounding=ROUND_HALF_UP)
    out["2pct_limit"] = limit
    excess_rows, donor_total = [], ZERO
    for i, d in enumerate(donors):
        amounts = list(d.get("amounts") or [])
        if len(amounts) != 5:
            raise refuse(FORM, 'n/a', f"{FORM} donor {i + 1} needs five years of contributions.", f"{FORM} donor {i + 1} needs five years of contributions.")
        total = sum((_amt(f"donor {i + 1} contribution", a) for a in amounts), ZERO)
        donor_total += total
        excess = ZERO if d.get("excluded") else max(total - limit, ZERO)
        excess_rows.append({"name": d.get("name"), "total": total, "excess": excess})
    if donor_total > out["1"]["f"]:
        raise refuse(FORM, '1', f"{FORM} Part II: donor contributions {donor_total} are more than "
                         f"line 1, column (f) {out['1']['f']}.", f"{FORM} Part II: donor contributions {donor_total} are more than "
                         f"line 1, column (f) {out['1']['f']}.")
    out["donors"] = excess_rows
    out["5"] = sum((r["excess"] for r in excess_rows), ZERO)
    out["6"] = out["4"]["f"] - out["5"]
    out["13"] = bool(first_five_years)
    if out["13"]:
        out["result"] = "13"
        return out
    ratio, out["14"] = _pct(out["6"], out["11"]["f"], CENT)
    out["15"] = _prior_pct("Part II line 15", prior_year_pct)
    prior = None if out["15"] is None else out["15"] / 100
    if ratio >= ONE_THIRD:
        out["result"] = "16a"
    elif prior is not None and prior >= ONE_THIRD:
        out["result"] = "16b"
    elif facts_and_circumstances and ratio >= TEN_PCT:
        out["result"] = "17a"
    elif facts_and_circumstances and prior is not None and prior >= TEN_PCT:
        out["result"] = "17b"
    else:
        out["result"] = "18"
    return out


def part3(entries, *, payers=(), first_five_years=False, prior_year_pct=None,
          prior_year_investment_pct=None):
    """Part III. entries: lines 1-5, 7a, 10a, 10b, 11, 12 as five amounts (2021-2025).
    payers: [{"name", "amounts": five amounts on lines 2 and 3}] for payers other than
    disqualified persons."""
    e = dict(entries or {})
    lines = ("1", "2", "3", "4", "5", "7a", "10a", "10b", "11", "12")
    extra = set(e) - set(lines)
    if extra:
        raise refuse(FORM, 'n/a', f"Unknown {FORM} Part III lines: {sorted(extra)}.", f"Unknown {FORM} Part III lines: {sorted(extra)}.")
    out = {k: _row(e, k, "Part III") for k in lines if k not in ("10b", "11")}
    out["10b"] = _row(e, "10b", "Part III", signed=True)
    out["11"] = _row(e, "11", "Part III", signed=True)
    out["6"] = _add(*(out[k] for k in ("1", "2", "3", "4", "5")))
    out["9"] = out["6"]
    out["10c"] = _add(out["10a"], out["10b"])
    out["13"] = _add(out["9"], out["10c"], out["11"], out["12"])
    floor = {c: max(FIVE_THOUSAND, (out["13"][c] * ONE_PCT).quantize(CENT,
                                                                       rounding=ROUND_HALF_UP))
             for c in COLS}
    out["7b_floor"] = floor
    excess = {c: ZERO for c in COLS}
    rows = []
    receipts = {c: out["2"][c] + out["3"][c] for c in COLS}
    for i, p in enumerate(payers):
        amounts = list(p.get("amounts") or [])
        if len(amounts) != 5:
            raise refuse(FORM, 'n/a', f"{FORM} payer {i + 1} needs five years of receipts.", f"{FORM} payer {i + 1} needs five years of receipts.")
        vals = {c: _amt(f"payer {i + 1} receipts ({c})", a) for c, a in zip(COLS, amounts)}
        row = {c: max(vals[c] - floor[c], ZERO) for c in COLS}
        for c in COLS:
            excess[c] += row[c]
            receipts[c] -= vals[c]
        rows.append({"name": p.get("name"), "excess": row})
    if any(receipts[c] < 0 for c in COLS):
        raise refuse(FORM, '2', f"{FORM} Part III: payer receipts are more than lines 2 and 3.", f"{FORM} Part III: payer receipts are more than lines 2 and 3.")
    out["payers"] = rows
    excess["f"] = sum((excess[c] for c in COLS), ZERO)
    out["7b"] = excess
    out["7c"] = _add(out["7a"], out["7b"])
    out["8"] = {c: out["6"][c] - out["7c"][c] for c in COLS + ("f",)}
    out["14"] = bool(first_five_years)
    if out["14"]:
        out["result"] = "14"
        return out
    support, out["15"] = _pct(out["8"]["f"], out["13"]["f"], CENT)
    investment, out["17"] = _pct(out["10c"]["f"], out["13"]["f"], Decimal("1"))
    out["16"] = _prior_pct("Part III line 16", prior_year_pct)
    out["18"] = _prior_pct("Part III line 18", prior_year_investment_pct)
    if support > ONE_THIRD and investment <= ONE_THIRD:
        out["result"] = "19a"
    elif (out["16"] is not None and out["18"] is not None
          and out["16"] / 100 > ONE_THIRD and out["18"] / 100 <= ONE_THIRD):
        out["result"] = "19b"
    else:
        out["result"] = "20"
    return out
