"""Form 8962 (2025), Premium Tax Credit: Part I (lines 1-8b), Part II (annual line 11 or monthly lines 12-23, then lines
24-26) and Part III repayment (lines 27-29).

Sources (pinned): f8962--2025.pdf (data/irs-2025-pdf-sha256.json) and i8962 (Instructions for Form 8962 (2025),
data/irs-v1-sources-sha256.json): Tables 1-1, 1-2 and 1-3 (federal poverty line by family size and region), Worksheet 2
and line 5 rule, Table 2 (taxora/ptc_table_2025.py, generated from the instructions), Table 5 (repayment limitation).
  line 3 = 2a + 2b; line 4 = federal poverty line (48 states and DC: 15,060 for one person and 5,380 more per person;
    Alaska 18,810 and 6,730; Hawaii 17,310 and 6,190); line 5 = floor(100 x line 3 / line 4), or 401 when line 3 is more than
    4.0 x line 4; line 7 = Table 2 (0.0000 below 150, 0.0850 at 400 or more); line 8a = line 3 x line 7 rounded to a whole
    dollar; line 8b = line 8a / 12 rounded to a whole dollar (half up).
  Annual: (d) = (b) - (c), not below zero; (e) = smaller of (a) and (d). Monthly: the same each month with (c) = line 8b.
  Line 24 = total of (e); line 25 = total of (f); line 26 = line 24 - line 25 if line 24 is greater; otherwise line 27 =
    line 25 - line 24, line 28 = Table 5 (line 5 under 200: 375 single / 750 other; 200 to under 300: 975 / 1,950; 300 to
    under 400: 1,625 / 3,250; 400 or more: no limit), line 29 = smaller of 27 and 28.
Household income below 100% of the poverty line: the PTC needs the instructions' conditions (entered flag). If they aren't
met and advance payments were made, lines 7-8 are skipped, the PTC is zero and the advance payments are repaid subject to
Table 5.
Part IV (lines 30-34, i8962 2025): each Form 1095-A's columns A-C times the allocation percentages in columns (e)-(g)
for the allocated months, added to the other policies on lines 12-23; a blank column (f) takes the correct applicable
SLCSP premium for the coverage family (entered). Allocated amounts are rounded to the cent (my reading; the form also
takes whole dollars).
Part V (alternative calculation for year of marriage) by Pub. 974 (2025) Steps 1-8 and Worksheets I-V: entered are the
Table 4 answers, the marriage month, and each spouse's alternative family size and pre-marriage Form 1095-A amounts.
Refused (ValueError): married filing separately without the exception flag; negative household income; family size below 1; an individual not lawfully present or the
self-employed health insurance deduction on the repayment limit (Pub. 974 computations); annual calculation chosen without
the flag that allows it; an amount that isn't zero or more; an unreviewed input set.
Not built: Pub. 974 repayment special cases, Worksheets 1-1 and 1-2 (modified AGI is entered on lines 2a, 2b).
"""
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

from taxora.money import money
from taxora.ptc_table_2025 import APPLICABLE_FIGURE

ZERO = Decimal("0.00")
ONE = Decimal("1")
FPL = {"48": (Decimal(15060), Decimal(5380)), "AK": (Decimal(18810), Decimal(6730)),
       "HI": (Decimal(17310), Decimal(6190))}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
REPAY = ((200, Decimal(375), Decimal(750)), (300, Decimal(975), Decimal(1950)), (400, Decimal(1625), Decimal(3250)))


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8962 {label} cannot be negative.")
    return m


def poverty_line(family_size, region):
    if region not in FPL:
        raise ValueError("Form 8962 region must be '48' (48 states and DC), 'AK' or 'HI'.")
    if isinstance(family_size, bool) or not isinstance(family_size, int) or family_size < 1:
        raise ValueError("Form 8962 family size must be a whole number of at least 1.")
    base, extra = FPL[region]
    return base + extra * (family_size - 1)


def line5_percent(household_income, fpl):
    if household_income > fpl * 4:
        return 401
    return int((household_income * 100 / fpl).to_integral_value(rounding=ROUND_FLOOR))


def applicable_figure(line5):
    if line5 < 150:
        return Decimal("0.0000")
    if line5 >= 400:
        return Decimal("0.0850")
    return Decimal(APPLICABLE_FIGURE[line5])


def repayment_limit(line5, single):
    if line5 >= 400:
        return None
    for upper, s, o in REPAY:
        if line5 < upper:
            return s if single else o
    return None


def _rnd(x):
    return x.quantize(ONE, rounding=ROUND_HALF_UP)


CENT = Decimal("0.01")


def _pct(label, v):
    if v is None:
        return None
    d = Decimal(str(v))
    if d != d.quantize(CENT) or not ZERO <= d <= ONE:
        raise ValueError(f"Form 8962 Part IV {label}: enter the allocation percentage as a decimal rounded to two "
                         "places, from 0.00 to 1.00 (for 40%, 0.40).")
    return d


def part_iv(policies):
    """Form 8962 Part IV (i8962 2025, lines 30-34) applied to lines 12-23. Each policy is one Form 1095-A:
    {"a", "b", "c"} (12 monthly amounts each, Part III columns A-C) and "allocations", a list of
    {"start", "stop" (months 1-12), "e", "f", "g" (allocation percentages for columns A, B and C, as two-place
    decimals; None leaves the column blank)}. In an allocated month, column A, B or C times its percentage goes to
    lines 12-23 columns (a), (b) and (f); a blank (e) or (g) leaves that 1095-A column unallocated. A blank (f)
    (Allocation Situations 2 and 3) needs "b_correct", the correct applicable SLCSP premium for your coverage
    family for that month (12 amounts, used in the allocated months). Months outside an allocation use the
    1095-A amounts as they are. Returns (12 rows of {"a", "b", "f"}, the lines 30-33 rows, line 34)."""
    if not isinstance(policies, (list, tuple)) or not policies:
        raise ValueError("Form 8962 Part IV needs a list of Forms 1095-A (policies).")
    rows = [{"a": ZERO, "b": ZERO, "f": ZERO} for _ in range(12)]
    lines = []
    for n, pol in enumerate(policies, 1):
        if not isinstance(pol, dict) or not set(pol) <= {"a", "b", "c", "allocations", "b_correct", "policy"}:
            raise ValueError(f"Form 8962 Part IV policy {n}: give a, b, c, allocations and, when needed, b_correct.")
        cols = {}
        for k in ("a", "b", "c"):
            vals = pol.get(k)
            if not isinstance(vals, (list, tuple)) or len(vals) != 12:
                raise ValueError(f"Form 8962 Part IV policy {n}: column {k.upper()} needs 12 monthly amounts.")
            cols[k] = [_a(f"Form 1095-A column {k.upper()}", v) for v in vals]
        b_correct = pol.get("b_correct")
        if b_correct is not None:
            if not isinstance(b_correct, (list, tuple)) or len(b_correct) != 12:
                raise ValueError(f"Form 8962 Part IV policy {n}: b_correct needs 12 monthly amounts.")
            b_correct = [_a("correct SLCSP premium", v) for v in b_correct]
        share = [None] * 12
        allocations = pol.get("allocations")
        if not isinstance(allocations, (list, tuple)) or not allocations:
            raise ValueError(f"Form 8962 Part IV policy {n}: list at least one allocation.")
        for al in allocations:
            if not isinstance(al, dict) or not set(al) <= {"start", "stop", "e", "f", "g"}:
                raise ValueError(f"Form 8962 Part IV policy {n}: an allocation has start, stop, e, f and g.")
            start, stop = al.get("start"), al.get("stop")
            if not all(isinstance(m, int) and not isinstance(m, bool) and 1 <= m <= 12 for m in (start, stop)) \
                    or start > stop:
                raise ValueError(f"Form 8962 Part IV policy {n}: start and stop are months 1-12, start first.")
            e, f, g = _pct("column (e)", al.get("e")), _pct("column (f)", al.get("f")), _pct("column (g)", al.get("g"))
            if e is None and f is None and g is None:
                raise ValueError(f"Form 8962 Part IV policy {n}: an allocation needs at least one of (e), (f), (g).")
            if f is None and b_correct is None:
                raise ValueError(f"Form 8962 Part IV policy {n}: column (f) is blank, so give b_correct, the correct "
                                 "applicable SLCSP premium for your coverage family (i8962, column (f)).")
            for m in range(start - 1, stop):
                if share[m] is not None:
                    raise ValueError(f"Form 8962 Part IV policy {n}: two allocations cover month {m + 1}.")
                share[m] = (e, f, g)
            lines.append({"policy": pol.get("policy", str(n)), "c": f"{start:02d}", "d": f"{stop:02d}",
                          "e": e, "f": f, "g": g})
        for m in range(12):
            a, b, c = cols["a"][m], cols["b"][m], cols["c"][m]
            if share[m] is not None:
                e, f, g = share[m]
                a = a if e is None else (a * e).quantize(CENT, rounding=ROUND_HALF_UP)
                b = b_correct[m] if f is None else (b * f).quantize(CENT, rounding=ROUND_HALF_UP)
                c = c if g is None else (c * g).quantize(CENT, rounding=ROUND_HALF_UP)
            rows[m]["a"] += a
            rows[m]["b"] += b
            rows[m]["f"] += c
    return rows, lines, len(lines) <= 4


def ptc(*, filing_status, mfs_exception, family_size, region, modified_agi, dependents_modified_agi, calculation,
        annual=None, months=None, annual_allowed=None, below_100_conditions_met=None,
        part_iv_allocation=False, alternative_marriage=False, not_lawfully_present_aptc=False,
        self_employed_health_deduction=False, part_iv_policies=None, part_v=None, reviewed):
    """calculation: 'annual' with annual={"a","b","f"} (needs annual_allowed=True) or 'monthly' with months = 12 dicts
    {"a","b","f"} (premiums, SLCSP premium, advance payments). With part_iv_policies (see part_iv), the
    calculation is monthly (line 10 "No") and `months`, if given, holds only the policies not allocated."""
    if reviewed is not True:
        raise ValueError("Form 8962 requires an explicitly reviewed input set.")
    if alternative_marriage and part_v is None:
        raise ValueError("Form 8962 Part V (alternative calculation for year of marriage): give part_v with the "
                         "marriage month and your and your spouse's pre-marriage Form 1095-A amounts (Pub. 974).")
    if part_v is not None and not alternative_marriage:
        raise ValueError("Form 8962: part_v applies only with alternative_marriage=True.")
    if alternative_marriage:
        if filing_status != "mfj" or calculation != "monthly":
            raise ValueError("Form 8962 Part V needs a joint return (Table 4 question 3) and lines 12-23 "
                             "(calculation='monthly').")
        if part_v.get("table4_eligible") is not True:
            raise ValueError("Form 8962 Part V: answer Yes to all five Table 4 questions first (table4_eligible=True).")
    if part_iv_allocation and part_iv_policies is None:
        raise ValueError("Form 8962 Part IV: give part_iv_policies (each Form 1095-A with its allocations).")
    part4 = None
    if part_iv_policies is not None:
        if calculation != "monthly":
            raise ValueError("Form 8962: with Part IV, check No on line 10 and use lines 12-23 (calculation='monthly').")
        alloc_rows, part4_lines, line34 = part_iv(part_iv_policies)
        others = months if months is not None else [{"a": "0", "b": "0", "f": "0"}] * 12
        if len(others) != 12:
            raise ValueError("Form 8962 monthly calculation needs 12 months (lines 12-23).")
        months = [{k: alloc_rows[m][k] + _a("unallocated policy amount", others[m][k]) for k in ("a", "b", "f")}
                  for m in range(12)]
        part4 = {"lines_30_33": part4_lines, "line34_yes": line34}
    if not_lawfully_present_aptc or self_employed_health_deduction:
        raise ValueError("Form 8962 line 28 for an individual not lawfully present or with the self-employed health "
                         "insurance deduction needs the Pub. 974 computation, which isn't built.")
    if filing_status == "mfs" and mfs_exception is not True:
        raise ValueError("Form 8962: married filing separately can't take the PTC unless an exception applies "
                         "(box A).")
    line3 = _a("line 2a", modified_agi) + _a("line 2b", dependents_modified_agi)
    fpl = poverty_line(family_size, region)
    line5 = line5_percent(line3, fpl)
    if calculation == "annual":
        if annual_allowed is not True:
            raise ValueError("Form 8962 line 10: the annual calculation is allowed only when the instructions' "
                             "conditions are met (annual_allowed=True).")
        rows = [annual]
    elif calculation == "monthly":
        if not months or len(months) != 12:
            raise ValueError("Form 8962 monthly calculation needs 12 months (lines 12-23).")
        rows = months
    else:
        raise ValueError("Form 8962 calculation must be 'annual' or 'monthly'.")
    aptc_total = sum((_a("advance payment of PTC", r["f"]) for r in rows), ZERO)
    result = {"line3": line3, "line4": fpl, "line5": line5}
    if part4 is not None:
        result["part_iv"] = part4
    single = filing_status == "single"
    if line5 < 100:
        if alternative_marriage:
            raise ValueError("Form 8962 Part V with household income below 100% of the poverty line isn't built.")
        if below_100_conditions_met is not True:
            total_ptc = ZERO
            result.update(line24=total_ptc, line25=aptc_total, line26=ZERO)
            return _repay(result, total_ptc, aptc_total, line5, single)
    line7 = applicable_figure(line5)
    line8a = _rnd(line3 * line7)
    line8b = _rnd(line8a / 12)
    total_ptc = ZERO
    out_rows = []
    for r in rows:
        a, b, f = _a("enrollment premium", r["a"]), _a("SLCSP premium", r["b"]), _a("advance payment", r["f"])
        c = line8a if calculation == "annual" else line8b
        d = max(ZERO, b - c)
        e = min(a, d)
        out_rows.append({"c": c, "d": d, "e": e, "f": f})
        total_ptc += e
    result.update(line7=line7, line8a=line8a, line8b=line8b, rows=out_rows, line24=total_ptc, line25=aptc_total)
    if part4 is not None:
        result["part_iv"] = part4
    if alternative_marriage:
        alt = _part_v(part_v, line3, region, line8b, rows, out_rows, total_ptc, aptc_total)
        result["part_v"] = alt
        if alt["elected"]:
            result.update(rows=alt["rows"], line24=alt["line24"])
            # Pub. 974 Step 8: line 26 is zero with the alternative calculation; lines 27-29 if line 24 < line 25.
            if alt["line24"] < aptc_total:
                return _repay(result, alt["line24"], aptc_total, line5, single)
            result.update(line26=ZERO, line29=ZERO)
            return result
    return _repay(result, total_ptc, aptc_total, line5, single)


def _alt_amount(size, line3, region):
    """Pub. 974 (2025) Worksheet I or III lines 1-7: one-half of household income, the alternative poverty line,
    percentage, applicable figure and monthly contribution."""
    l2 = _rnd(line3 / 2)
    l3 = poverty_line(size, region)
    l4 = line5_percent(l2, l3)
    l5 = applicable_figure(l4)
    l6 = _rnd(l2 * l5)
    return {"1": size, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": _rnd(l6 / 12)}


def _part_v(pv, line3, region, line8b, rows, regular, total_ptc, aptc_total):
    """Form 8962 Part V by Pub. 974 (2025) Steps 1-8 and Worksheets I-V. pv: marriage_month (1-12, the month you
    married), table4_eligible, and "you" and/or "spouse", each {"family_size": the alternative family size,
    "a", "b": 12 monthly Form 1095-A column A and B amounts for the individuals in that alternative family size}.
    The start month is the first month with a column A amount; the stop month is the last such month or the
    marriage month, whichever is earlier."""
    if not isinstance(pv, dict) or not set(pv) <= {"marriage_month", "table4_eligible", "you", "spouse"}:
        raise ValueError("Form 8962 part_v takes marriage_month, table4_eligible, you and spouse.")
    mm = pv.get("marriage_month")
    if not isinstance(mm, int) or isinstance(mm, bool) or not 1 <= mm <= 12:
        raise ValueError("Form 8962 part_v marriage_month must be the month (1-12) you got married.")
    # Worksheet 3 line 14: eligible only if excess APTC was paid on the regular calculation.
    if not total_ptc < aptc_total:
        return {"elected": False, "reason": "Worksheet 3 line 14: no excess APTC was paid, so Part V is left blank."}
    people = {k: pv[k] for k in ("you", "spouse") if pv.get(k) is not None}
    if not people:
        raise ValueError("Form 8962 part_v needs you and/or spouse pre-marriage amounts (Table A).")
    sheets, col_c, col_e = {}, [None] * 12, [None] * 12
    for who, d in people.items():
        if not isinstance(d, dict) or set(d) != {"family_size", "a", "b"}:
            raise ValueError(f"Form 8962 part_v {who}: give family_size, a and b.")
        a = [_a("Form 1095-A column A", v) for v in d["a"]] if len(d["a"]) == 12 else None
        b = [_a("Form 1095-A column B", v) for v in d["b"]] if len(d["b"]) == 12 else None
        if a is None or b is None:
            raise ValueError(f"Form 8962 part_v {who}: a and b need 12 monthly amounts.")
        covered = [m for m in range(12) if a[m] > 0]
        if not covered or covered[0] + 1 > mm:
            raise ValueError(f"Form 8962 part_v {who}: no qualified health plan coverage before the first full "
                             "month of marriage (Table A).")
        ws = _alt_amount(d["family_size"], line3, region)
        start, stop = covered[0] + 1, min(covered[-1] + 1, mm)
        ws.update({"8": f"{start:02d}", "9": f"{stop:02d}"})
        monthly = []
        for m in range(start - 1, stop):
            c = ws["7"]
            dd = max(ZERO, b[m] - c)
            e = min(a[m], dd)
            monthly.append({"month": m + 1, "a": a[m], "b": b[m], "c": c, "d": dd, "e": e})
            col_c[m] = (col_c[m] or ZERO) + c
            col_e[m] = (col_e[m] or ZERO) + e
        sheets[who] = {"worksheet": ws, "monthly": monthly}
    total_a = sum((x for x in col_e if x is not None), ZERO)
    total_b = sum((regular[m]["e"] for m in range(12) if col_e[m] is not None), ZERO)
    out = {"sheets": sheets, "worksheet_v": {"13a": total_a, "13b": total_b}, "marriage_month": mm}
    if not total_a > total_b:
        out.update(elected=False, reason="Worksheet V line 14: the alternative calculation doesn't reduce excess APTC.")
        return out
    new_rows, total = [], ZERO
    for m in range(12):
        a, b, f = _a("premium", rows[m]["a"]), _a("SLCSP premium", rows[m]["b"]), _a("APTC", rows[m]["f"])
        if m + 1 <= mm:
            if col_e[m] is None:
                if a:
                    raise ValueError(f"Form 8962 Part V: month {m + 1} is a pre-marriage month with a premium but no "
                                     "Worksheet II or IV entry; check the alternative family sizes.")
                c, e = ZERO, ZERO
            else:
                c, e = col_c[m], col_e[m]
        else:
            c = line8b
            e = min(a, max(ZERO, b - c))
        new_rows.append({"c": c, "d": max(ZERO, b - c), "e": e, "f": f})
        total += e
    lines35_36 = {who: {"a": sh["worksheet"]["1"], "b": sh["worksheet"]["7"], "c": sh["worksheet"]["8"],
                        "d": sh["worksheet"]["9"]} for who, sh in sheets.items()}
    out.update(elected=True, rows=new_rows, line24=total,
               line35=lines35_36.get("you"), line36=lines35_36.get("spouse"))
    return out


def _repay(result, total_ptc, aptc_total, line5, single):
    if total_ptc > aptc_total:
        result["line26"] = total_ptc - aptc_total
        result["line29"] = ZERO
    elif total_ptc == aptc_total:
        result["line26"] = ZERO
        result["line29"] = ZERO
    else:
        result["line26"] = ZERO
        l27 = aptc_total - total_ptc
        limit = repayment_limit(line5, single)
        result["line27"] = l27
        result["line28"] = limit
        result["line29"] = l27 if limit is None else min(l27, limit)
    return result
