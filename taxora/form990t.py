"""Form 990-T (2025) and Schedule A (Form 990-T): unrelated business taxable income and tax.

Sources: f990t--2025.pdf (Parts I-III), f990tsa--2025.pdf (Schedule A Parts I-V),
i990t--2025.pdf:
- Part I line 1: the sum of the positive Schedule A Part II line 18 amounts; a loss on one
  Schedule A can't offset another (section 512(a)(6)).
- Line 6: the smaller of pre-2018 NOLs or line 1. Schedule A line 17: post-2017 NOL carryover
  of that trade, no more than line 16, limited to 80% of taxable income (section 172(a)(2)).
- Line 8: one $1,000 specific deduction; a diocese, province or convention gets one per local
  unit, each the smaller of $1,000 or that unit's gross unrelated business income.
- Line 11: line 7 less line 10, not below zero.
- Appendix B: a corporation's contributions are limited to 10% of UBTI figured without the
  contributions deduction, after any NOL deduction; the excess carries over 5 years. A trust's
  contributions to section 170(b)(1)(A) organizations are limited to 50% of UBTI figured without
  the deduction, and to other organizations to the smaller of 30% of that UBTI or 50% of it less
  the (b)(1)(A) amount allowed. For a trust the same base as a corporation's is used (Part I
  line 3 less the pre-2018 NOL on line 6); the appendix doesn't say how a trust's NOL enters
  the base, so that choice is noted in KNOWN_ISSUES. The section 170(b)(1)(G) cash limit is
  not built.
- Part II line 1: 21% for corporations; line 2: the 2025 Tax Rate Schedule for Trusts.
- Schedule A Part V line 6: average acquisition debt / average adjusted basis, at most 100%.
- Schedule A line 4c (capital loss deduction for trusts) is refused on a corporation's return.
Part II line 3 (proxy tax) is figured from Schedule C (Form 990) Part III-B when
``schedule_c_part3b`` is given (taxora.form990_schedule_c_part3b: 21% of Part III-B line 5).
A proxy tax may still be entered on Part II line 3 instead (reviewed); it is refused only when
Schedule C Part III-B is given too.
A trust's Part II line 2 tax at capital gain rates is figured with Schedule D (Form 1041) Part V
(taxora.form1041_schedule_d.part_v) when trust_schedule_d_tax is a dict of its line 18a/19 column (2)
gains and qualified dividends; a number is still taken as a reviewed entry.
Schedule A Parts VI-IX (``controlled``, ``investment``, ``exploited``, ``advertising``) fill Part I lines 8-11 and
Part II lines 12 and 13 when given (f990tsa--2025 and i990t 2025 Parts VI-IX); entered lines 8-11 are still taken
otherwise.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.form1041_chain import rate_tax
from taxora.money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
CORPORATE_RATE = Decimal("0.21")
SPECIFIC_DEDUCTION = Decimal("1000.00")
NOL_LIMIT = Decimal("0.80")
CONTRIBUTION_LIMIT = Decimal("0.10")
TRUST_LIMIT_50 = Decimal("0.50")
TRUST_LIMIT_30 = Decimal("0.30")
PART1_A_ONLY = ("4a", "4b", "4c", "5", "12")
PART1_AB = ("8", "9", "10", "11")
PART2 = ("1", "2", "3", "4", "5", "6", "7", "8a", "9", "10", "11", "12", "13", "14")
PART3_CREDITS = ("1a", "1b", "1c", "1d")
PART3_DUE = ("3a", "3b", "3c", "3d", "3e")
PAYMENTS = ("6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k")
TAX_OTHER = ("3", "4a", "4b", "5", "6")


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Form 990-T input: {label}.")
    v = money(str(value))
    if v < 0 and not signed:
        raise ValueError(f"Form 990-T {label} can't be negative.")
    return v


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _get(entries, key, label, *, signed=False):
    return _amt(label, (entries or {}).get(key, "0"), signed=signed)


def _known(entries, allowed, label):
    extra = set(entries or {}) - set(allowed)
    if extra:
        raise ValueError(f"Unknown {label} lines: {sorted(extra)}.")


def cost_of_goods_sold(entries):
    """Schedule A Part III lines 1-8."""
    _known(entries, ("1", "2", "3", "4", "5", "7"), "Schedule A Part III")
    v = {k: _get(entries, k, f"Part III line {k}") for k in ("1", "2", "3", "4", "5", "7")}
    v["6"] = v["1"] + v["2"] + v["3"] + v["4"] + v["5"]
    if v["7"] > v["6"]:
        raise ValueError("Ending inventory can't be more than Part III line 6.")
    v["8"] = v["6"] - v["7"]
    return v


def rent_income(properties):
    """Schedule A Part IV lines 2-5 (A-D)."""
    if len(properties) > 4:
        raise ValueError("Schedule A Part IV has columns A-D; attach another Schedule A.")
    rows = []
    for i, p in enumerate(properties):
        _known(p, ("2a", "2b", "4"), "Schedule A Part IV")
        r = {k: _get(p, k, f"Part IV property {i + 1} line {k}") for k in ("2a", "2b", "4")}
        r["2c"] = r["2a"] + r["2b"]
        rows.append(r)
    return {"rows": rows, "3": sum((r["2c"] for r in rows), ZERO),
            "5": sum((r["4"] for r in rows), ZERO)}


def debt_financed_income(properties):
    """Schedule A Part V lines 2-10 (A-D)."""
    if len(properties) > 4:
        raise ValueError("Schedule A Part V has columns A-D; attach another Schedule A.")
    rows = []
    for i, p in enumerate(properties):
        _known(p, ("2", "3a", "3b", "4", "5"), "Schedule A Part V")
        r = {k: _get(p, k, f"Part V property {i + 1} line {k}") for k in ("2", "3a", "3b", "4", "5")}
        if r["5"] <= 0:
            raise ValueError("Part V line 5 average adjusted basis must be more than zero.")
        r["3c"] = r["3a"] + r["3b"]
        r["6"] = min(r["4"] / r["5"], Decimal("1"))  # can't be more than 100%
        r["7"] = _round(r["2"] * r["6"])
        r["9"] = _round(r["3c"] * r["6"])
        rows.append(r)
    return {"rows": rows, "8": sum((r["7"] for r in rows), ZERO),
            "10": sum((r["9"] for r in rows), ZERO)}


def controlled_organizations(exempt=(), nonexempt=(), **unknown):
    """Schedule A Part VI (section 512(b)(13)): columns 5 and 10 (the part of the specified payments included in
    gross income, reviewed) total to Part I line 8 column (A); columns 6 and 11 to column (B)."""
    if unknown:
        raise ValueError("Schedule A Part VI takes exempt and nonexempt rows only.")
    rows, a, b = [], ZERO, ZERO
    for kind, entries, keys in (("exempt", exempt, ("3", "4", "5", "6")),
                                ("nonexempt", nonexempt, ("7", "8", "9", "10", "11"))):
        for i, e in enumerate(entries, 1):
            if type(e) is not dict or not str(e.get("name") or "").strip():
                raise ValueError(f"Schedule A Part VI {kind} row {i} needs a name.")
            _known(e, ("name", "ein") + keys, "Schedule A Part VI")
            r = {k: _get(e, k, f"Part VI {kind} row {i} column {k}", signed=k in ("3", "7", "8")) for k in keys}
            pay, incl, ded = (("4", "5", "6") if kind == "exempt" else ("9", "10", "11"))
            if r[incl] > r[pay]:
                raise ValueError(f"Schedule A Part VI {kind} row {i}: column {incl} is part of column {pay}.")
            a += r[incl]
            b += r[ded]
            rows.append({"kind": kind, "name": e["name"], **r})
    return {"rows": rows, "A": a, "B": b}


def investment_income(rows):
    """Schedule A Part VII (section 501(c)(7), (9) or (17)): column 5 = 3 + 4; totals of columns 2 and 5 go to
    Part I line 9 columns (A) and (B)."""
    out, a, b = [], ZERO, ZERO
    for i, e in enumerate(rows, 1):
        if type(e) is not dict:
            raise ValueError(f"Schedule A Part VII row {i} must be a dict.")
        _known(e, ("description", "2", "3", "4"), "Schedule A Part VII")
        r = {k: _get(e, k, f"Part VII row {i} column {k}") for k in ("2", "3", "4")}
        if r["4"] > max(r["2"] - r["3"], ZERO):
            # A set-aside takes income that would otherwise be taxable (section 512(a)(3)); it can't make a loss.
            raise ValueError(f"Schedule A Part VII row {i}: the set-aside is more than the net investment income.")
        r["5"] = r["3"] + r["4"]
        a += r["2"]
        b += r["5"]
        out.append({"description": e.get("description"), **r})
    return {"rows": out, "A": a, "B": b}


def exploited_activity(entries):
    """Schedule A Part VIII: 4 = 2 - 3; with a gain on line 4, 7 = line 6 less line 5, not below zero and not
    more than line 4 (to Part II line 12); with no gain, lines 5-7 stay blank."""
    _known(entries, ("description", "2", "3", "5", "6"), "Schedule A Part VIII")
    r = {k: _get(entries, k, f"Part VIII line {k}") for k in ("2", "3", "5", "6")}
    r["4"] = r["2"] - r["3"]
    if r["4"] > 0:
        r["7"] = min(max(r["6"] - r["5"], ZERO), r["4"])
    else:
        if r["5"] or r["6"]:
            raise ValueError("Schedule A Part VIII lines 5-7 are completed only when line 4 shows a gain.")
        r["7"] = ZERO
    return {**r, "description": entries.get("description"), "A": r["2"], "B": r["3"]}


def advertising_income(periodicals):
    """Schedule A Part IX, columns A-D: 4 = 2 - 3; for a gain on line 4, 7 = line 5 less line 6 (not below
    zero) and 8 = the lesser of lines 4 and 7; otherwise 8 = 0. Lines 2a and 3a go to Part I line 11 and the
    line 8 total to Part II line 13."""
    if not 1 <= len(periodicals) <= 4:
        raise ValueError("Schedule A Part IX has columns A-D; attach a statement for more periodicals.")
    cols = []
    for i, e in enumerate(periodicals):
        _known(e, ("name", "2", "3", "5", "6"), "Schedule A Part IX")
        r = {k: _get(e, k, f"Part IX column {'ABCD'[i]} line {k}") for k in ("2", "3", "5", "6")}
        r["4"] = r["2"] - r["3"]
        if r["4"] > 0:
            r["7"] = max(r["5"] - r["6"], ZERO)
            r["8"] = min(r["4"], r["7"])
        else:
            if r["5"] or r["6"]:
                raise ValueError("Schedule A Part IX lines 5-7 are completed only for a column with a gain on line 4.")
            r["7"] = r["8"] = ZERO
        cols.append({"name": e.get("name"), **r})
    return {"columns": cols, "2a": sum((c["2"] for c in cols), ZERO), "3a": sum((c["3"] for c in cols), ZERO),
            "8_total": sum((c["8"] for c in cols), ZERO)}


def schedule_a(*, part1=None, cogs=None, rents=None, debt_financed=None, part2=None,
               nol_carryover="0.00", controlled=None, investment=None, exploited=None, advertising=None,
               officers=None):
    """One Schedule A (Form 990-T), Parts I-V.

    part1: 1a, 1b; 4a-4c, 5, 12 (column (A)); 8-11 as {"A": ..., "B": ...}.
    cogs: Part III entries; rents: Part IV properties; debt_financed: Part V properties.
    part2: deductions 1-14 (7 depreciation, 8a depreciation claimed elsewhere).
    nol_carryover: post-2017 NOL carryover attributable to this trade or business.
    """
    p1 = dict(part1 or {})
    _known(p1, ("1a", "1b") + PART1_A_ONLY + PART1_AB, "Schedule A Part I")
    out = {"1a": _get(p1, "1a", "line 1a"), "1b": _get(p1, "1b", "line 1b")}
    out["1c"] = out["1a"] - out["1b"]
    cg = cost_of_goods_sold(cogs) if cogs is not None else None
    out["2"] = cg["8"] if cg else ZERO
    out["3"] = out["1c"] - out["2"]
    lines = {"3": {"A": out["3"], "B": ZERO}}
    for k in PART1_A_ONLY:
        lines[k] = {"A": _get(p1, k, f"line {k}", signed=k != "4c"), "B": ZERO}
    lines["4c"]["A"] = -lines["4c"]["A"]  # the trust capital loss deduction reduces income
    rent = rent_income(rents) if rents else None
    lines["6"] = {"A": rent["3"] if rent else ZERO, "B": rent["5"] if rent else ZERO}
    debt = debt_financed_income(debt_financed) if debt_financed else None
    lines["7"] = {"A": debt["8"] if debt else ZERO, "B": debt["10"] if debt else ZERO}
    if investment is not None and debt_financed:
        # i990t Part VII: a 501(c)(7), (9) or (17) organization reports all debt-financed income there, not on Part V.
        raise ValueError("Schedule A: debt-financed income of a 501(c)(7), (9) or (17) organization goes on Part VII, "
                         "not Part V.")
    if controlled is not None and type(controlled) is not dict:
        raise ValueError("Schedule A Part VI takes a dict of exempt and nonexempt rows.")
    figured = {"8": controlled_organizations(**controlled) if controlled is not None else None,
               "9": investment_income(investment) if investment is not None else None,
               "10": exploited_activity(exploited) if exploited is not None else None,
               "11": advertising_income(advertising) if advertising is not None else None}
    for k in PART1_AB:
        if figured[k] is not None:
            if k in p1:
                raise ValueError(f"Schedule A Part I line {k} comes from its Part; don't enter it too.")
            f = figured[k]
            lines[k] = {"A": f["2a"] if k == "11" else f["A"], "B": f["3a"] if k == "11" else f["B"]}
            continue
        e = p1.get(k) or {}
        lines[k] = {"A": _amt(f"line {k} (A)", e.get("A", "0"), signed=True),
                    "B": _amt(f"line {k} (B)", e.get("B", "0"))}
    for k, v in lines.items():
        v["C"] = v["A"] - v["B"]
    out["part1"] = lines
    out["13"] = {c: sum((v[c] for v in lines.values()), ZERO) for c in ("A", "B", "C")}

    p2 = dict(part2 or {})
    _known(p2, PART2, "Schedule A Part II")
    d = {k: _get(p2, k, f"Part II line {k}") for k in PART2}
    part10 = None
    if officers is not None:
        # Part X: column 4 total goes to Part II line 1 (f990tsa--2025 Part X "Total. Enter here and on Part II, line 1").
        if "1" in p2:
            raise ValueError("Schedule A Part II line 1 comes from Part X; don't enter it too.")
        if type(officers) is not list:
            raise ValueError("Schedule A Part X takes a list of officers, directors and trustees.")
        rows = []
        for i, o in enumerate(officers, 1):
            if type(o) is not dict or not str(o.get("name") or "").strip():
                raise ValueError(f"Schedule A Part X row {i} needs a name.")
            _known(o, ("name", "title", "percent", "4"), "Schedule A Part X")
            try:
                pct = Decimal(str(o.get("percent", "0")))
            except Exception:
                pct = Decimal("NaN")
            if not pct.is_finite() or not ZERO <= pct <= 100:
                raise ValueError(f"Schedule A Part X row {i}: percentage of time is 0 through 100.")
            rows.append({"name": o["name"], "title": o.get("title"), "3": pct,
                         "4": _get(o, "4", f"Part X row {i} column 4")})
        part10 = {"rows": rows, "total": sum((r["4"] for r in rows), ZERO)}
        d["1"] = part10["total"]
    for line, part, key in (("12", "10", "7"), ("13", "11", "8_total")):
        if figured[part] is not None:
            if line in p2:
                raise ValueError(f"Schedule A Part II line {line} comes from Part {'VIII' if part == '10' else 'IX'}; "
                                 "don't enter it too.")
            d[line] = figured[part][key]
    if d["8a"] > d["7"]:
        raise ValueError("Part II line 8a can't be more than line 7 depreciation.")
    d["8b"] = d["7"] - d["8a"]
    d["15"] = sum((d[k] for k in PART2 if k not in ("7", "8a")), ZERO) + d["8b"]
    out["part2"] = d
    out["16"] = out["13"]["C"] - d["15"]
    carry = _amt("NOL carryover", nol_carryover)
    limit = max(_round(out["16"] * NOL_LIMIT), ZERO)
    out["17"] = min(carry, limit)
    out["18"] = out["16"] - out["17"]
    out["nol_carryover_left"] = carry - out["17"]
    out["cogs"], out["rents"], out["debt_financed"] = cg, rent, debt
    out["part6"], out["part7"], out["part8"], out["part9"] = (figured[k] for k in ("8", "9", "10", "11"))
    out["part10"] = part10
    return out


def specific_deduction(local_unit_gross_income=None):
    """Part I line 8: $1,000, or one per local unit of a diocese, province or convention."""
    if local_unit_gross_income is None:
        return SPECIFIC_DEDUCTION
    total = ZERO
    for i, g in enumerate(local_unit_gross_income):
        total += min(SPECIFIC_DEDUCTION, _amt(f"local unit {i + 1} gross income", g))
    return total


def form990t(*, entity, schedules, contributions="0.00", pre2018_nol="0.00",
             trust_contributions_50="0.00", trust_contributions_other="0.00",
             local_unit_gross_income=None, section199a="0.00", part2=None, part3=None,
             payments=None, penalty="0.00", line5a="0.00", line5b="0.00",
             credited_to_next_year="0.00", trust_schedule_d_tax=None, form_2220=None,
             schedule_c_part3b=None):
    """Form 990-T Parts I-III from Schedule A results.

    entity: "corporation" or "trust". part2: lines 3, 4a, 4b, 5, 6. part3: 1a-1d, 3a-3e.
    payments: 6a-6k. contributions (corporations) and trust_contributions_50 /
    trust_contributions_other (trusts) include carryovers from earlier years.
    form_2220: Form 2220 inputs (taxora.form2220.compute) without filer and line_1_total_tax;
    line 8 is then the Form 2220 penalty (i990t 2025 line 8), with Form 2220 line 1 the total tax
    on Part III line 4 less the proxy tax on Part II line 3 ("Don't include the proxy tax when
    computing your estimated tax liability", i990t 2025 Estimated Tax Payments).
    """
    if entity not in ("corporation", "trust"):
        raise ValueError("Form 990-T entity must be 'corporation' or 'trust'.")
    if not schedules:
        raise ValueError("Form 990-T needs at least one Schedule A.")
    out = {"J": len(schedules)}
    out["1"] = sum((max(s["18"], ZERO) for s in schedules), ZERO)
    out["3"] = out["1"]
    out["6"] = min(_amt("pre-2018 NOL", pre2018_nol), out["1"])
    gifts = _amt("contributions", contributions)
    t50 = _amt("trust contributions to 170(b)(1)(A) organizations", trust_contributions_50)
    tother = _amt("trust contributions to other organizations", trust_contributions_other)
    base = max(out["3"] - out["6"], ZERO)
    if entity == "trust":
        if gifts:
            raise ValueError("A trust enters contributions by kind of organization "
                             "(trust_contributions_50 / trust_contributions_other).")
        allowed_50 = min(t50, _round(base * TRUST_LIMIT_50))
        allowed_other = min(tother, _round(base * TRUST_LIMIT_30),
                            max(_round(base * TRUST_LIMIT_50) - allowed_50, ZERO))
        out["4"] = allowed_50 + allowed_other
        out["contributions_carryover"] = (t50 - allowed_50) + (tother - allowed_other)
        out["trust_contributions"] = {"50_allowed": allowed_50, "other_allowed": allowed_other}
    else:
        if t50 or tother:
            raise ValueError("Trust contribution inputs are for trusts only.")
        if any(s["part1"]["4c"]["A"] for s in schedules):
            raise ValueError("Schedule A line 4c (capital loss deduction) is for trusts only.")
        out["4"] = min(gifts, _round(base * CONTRIBUTION_LIMIT))
        out["contributions_carryover"] = gifts - out["4"]
    out["5"] = out["3"] - out["4"]
    out["7"] = out["5"] - out["6"]
    out["8"] = specific_deduction(local_unit_gross_income)
    q = _amt("section 199A deduction", section199a)
    if entity == "corporation" and q:
        raise ValueError("Line 9 (section 199A) is for trusts only.")
    if q > max(out["7"] - out["8"], ZERO):
        raise ValueError("Line 9 can't be more than line 7 less line 8 (taxable income "
                         "before the section 199A deduction).")
    out["9"] = q
    out["10"] = out["8"] + out["9"]
    out["11"] = max(out["7"] - out["10"], ZERO)

    p2 = dict(part2 or {})
    _known(p2, TAX_OTHER, "Part II")
    tax = {}
    if entity == "corporation":
        if trust_schedule_d_tax is not None:
            raise ValueError("Schedule D (Form 1041) tax is for trusts only.")
        tax["1"] = _round(out["11"] * CORPORATE_RATE)
        tax["2"] = ZERO
    else:
        tax["1"] = ZERO
        if trust_schedule_d_tax is None:
            tax["2"] = _round(rate_tax(out["11"]))
            tax["2_method"] = "tax rate schedule"
        elif type(trust_schedule_d_tax) is dict:
            # i990t 2025 Part II line 2: a trust eligible for the capital gain and qualified dividend rates
            # completes Schedule D (Form 1041) and enters its tax; Part V line 21 is the UBTI on Part I
            # line 11, and line 22 holds only the net gain included in Part I (the instructions' Caution).
            from taxora.form1041_schedule_d import part_v, schedule_d_tax_worksheet
            keys = {"sd_18a_col2", "sd_18b_col2", "sd_18c_col2", "sd_19_col2", "qualified_dividends",
                    "form4952_4e", "form4952_4g"}
            need = keys - {"form4952_4e", "form4952_4g"}
            sdt = trust_schedule_d_tax
            if set(sdt) - keys or not need <= set(sdt):
                raise ValueError("Schedule D (Form 1041) for Form 990-T needs sd_18a_col2, sd_18b_col2, sd_18c_col2, "
                                 "sd_19_col2 and qualified_dividends (and may give form4952_4e and form4952_4g).")
            v = {k: _amt(k, sdt.get(k, "0"), signed=k in ("sd_18a_col2", "sd_19_col2")) for k in keys}
            ti = out["11"]
            # Same routing as Form 1041 Schedule G line 1a (taxora.form1041_schedule_d.tax_line_1a): the
            # Schedule D Tax Worksheet when line 18b or 18c column (2) is above zero or Form 4952 lines 4e and
            # 4g both are; Part V otherwise; the rate schedule with no net gain and no qualified dividends.
            net_gain = v["sd_18a_col2"] > 0 and v["sd_19_col2"] > 0
            if ti <= 0 or not (net_gain or v["qualified_dividends"] > 0):
                tax["2"] = _round(rate_tax(ti))
                tax["2_method"] = "tax rate schedule"
            elif v["sd_18b_col2"] > 0 or v["sd_18c_col2"] > 0 or (v["form4952_4e"] > 0 and v["form4952_4g"] > 0):
                if not net_gain:
                    raise ValueError("Schedule D Tax Worksheet conditions are met but line 18a or 19 column (2) is "
                                     "zero or less; refused, as for Form 1041.")
                tax["2"] = _round(schedule_d_tax_worksheet(
                    taxable_income=ti, qualified_dividends=v["qualified_dividends"], sd_18a_col2=v["sd_18a_col2"],
                    sd_18b_col2=v["sd_18b_col2"], sd_18c_col2=v["sd_18c_col2"], sd_19_col2=v["sd_19_col2"],
                    form4952_4e=v["form4952_4e"], form4952_4g=v["form4952_4g"]))
                tax["2_method"] = "Schedule D Tax Worksheet"
            else:
                sd = part_v(taxable_income=f"{ti:.2f}", sd_18a_col2=f"{v['sd_18a_col2']:.2f}",
                            sd_19_col2=f"{v['sd_19_col2']:.2f}", qualified_dividends=f"{v['qualified_dividends']:.2f}",
                            form4952_4g=f"{v['form4952_4g']:.2f}")
                tax["2"] = sd["45"]
                tax["2_method"] = "Schedule D (Form 1041)"
                tax["schedule_d_part_v"] = sd
        else:
            tax["2"] = _amt("tax from Schedule D (Form 1041)", trust_schedule_d_tax)
            tax["2_method"] = "Schedule D (Form 1041), reviewed entry"
    for k in TAX_OTHER:
        tax[k] = _get(p2, k, f"Part II line {k}")
    if schedule_c_part3b is not None:
        from taxora.form990_schedule_c_part3b import part3b
        if tax["3"] != ZERO:
            raise ValueError("Part II line 3 is figured from Schedule C (Form 990) Part III-B; don't enter it too.")
        keys = {"line1", "line2a", "line2b", "line3", "line4", "notices_sent"}
        if type(schedule_c_part3b) is not dict or set(schedule_c_part3b) != keys:
            raise ValueError("schedule_c_part3b takes exactly " + ", ".join(sorted(keys)) + " (no reviewed flag).")
        p3b = part3b(**schedule_c_part3b, reviewed=True)
        tax["3"] = p3b["proxy_tax"]
        out["schedule_c_part3b"] = p3b
    tax["7"] = tax["1"] + tax["2"] + sum((tax[k] for k in TAX_OTHER), ZERO)
    out["part2"] = tax

    p3 = dict(part3 or {})
    _known(p3, PART3_CREDITS + PART3_DUE, "Part III")
    t3 = {k: _get(p3, k, f"Part III line {k}") for k in PART3_CREDITS + PART3_DUE}
    t3["1e"] = sum((t3[k] for k in PART3_CREDITS), ZERO)
    if t3["1e"] > tax["7"]:
        raise ValueError("Part III credits can't be more than Part II line 7.")
    t3["2"] = tax["7"] - t3["1e"]
    t3["3f"] = sum((t3[k] for k in PART3_DUE), ZERO)
    t3["4"] = t3["2"] + t3["3f"]
    t3["5a"] = _amt("line 5a", line5a)
    t3["5b"] = _amt("line 5b", line5b)
    pay = dict(payments or {})
    _known(pay, PAYMENTS, "Part III payments")
    for k in PAYMENTS:
        t3[k] = _get(pay, k, f"Part III line {k}")
    t3["7"] = sum((t3[k] for k in PAYMENTS), ZERO)
    t3["8"] = _amt("estimated tax penalty", penalty)
    if form_2220 is not None:
        from taxora.form2220 import compute as form2220
        if t3["8"] != ZERO:
            raise ValueError("Line 8 is figured from Form 2220; don't enter the penalty too.")
        if type(form_2220) is not dict or {"filer", "line_1_total_tax"} & set(form_2220):
            raise ValueError("Form 2220 inputs for Form 990-T leave out filer and line_1_total_tax.")
        paid = sum((money(p["amount"] if isinstance(p.get("amount"), str) else str(p.get("amount")))
                    for p in form_2220.get("payments") or []), ZERO)
        if paid != t3["6a"] + t3["6b"]:
            raise ValueError("Form 2220 payments must add up to Part III lines 6a and 6b "
                             "(overpayment credited and estimated tax payments).")
        if money(str(form_2220.get("line_2c", "0"))) != t3["6i"]:
            raise ValueError("Form 2220 line 2c (fuels credit) must equal Part III line 6i (Form 4136).")
        f2220 = form2220({**form_2220, "filer": "990-T",
                          "line_1_total_tax": f"{max(t3['4'] - tax['3'], ZERO):.2f}"})
        t3["8"] = f2220["penalty"]
        out["form_2220"] = f2220
    owed = t3["4"] + t3["5a"] + t3["5b"] + t3["8"]
    t3["9"] = max(owed - t3["7"], ZERO)
    t3["10"] = max(t3["7"] - owed, ZERO)
    credited = _amt("credited to 2026", credited_to_next_year)
    if credited > t3["10"]:
        raise ValueError("Line 11 credited amount can't be more than line 10.")
    t3["11_credited"], t3["11_refunded"] = credited, t3["10"] - credited
    out["part3"] = t3
    return out
