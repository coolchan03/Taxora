"""Form 8990 Schedule A (partner items, lines 43-44), Schedule B (S shareholder items, lines 45-46) and
Part III (S corporation pass-through items, lines 38-42), tax year 2025.

Source: `references/federal/irs/2025/f8990--2025.pdf`, Rev. 12-2025, SHA-256
60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5; instructions
`references/federal/irs/2025/i8990--122025.pdf`, SHA-256
001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3:
  Schedule A columns: (c) current-year excess business interest expense; (d) prior-year carryforward;
    (e) = (c) + (d); (f) current-year excess taxable income; (g) current-year excess business interest income;
    (h) excess business interest expense treated as paid or accrued (Section I line 3); (i) carryforward.
    Column (h) is computed as min(e, f+g), plus reviewed amounts allowed for transition/exempt-entity cases.
    Column (i) is e - h less a reviewed basis-reduction adjustment, floored at zero because a carryforward
    cannot be a negative amount. Exceptional eligibility and basis adjustments remain reviewed inputs.
    Column (i) is computed separately for each partnership, so one partnership's excess cannot reduce
    another's carryforward. When identity fields are provided, names and EINs must be present and unique.
  Schedule B columns: (c) current-year excess taxable income; (d) current-year excess business interest income.
    Line 46 = total of each column.
  Part III lines 38-42: 38 = max(0, line 5 - (line 4 + line 25)); 39 = max(0, line 26 - line 38);
    40 = line 39 / line 26 (0 when line 26 is 0); 41 = line 40 x line 22; 42 = max(0, line 25 - (1 + 2 + 3)).
Caller supplies per-partnership and per-S-corporation rows; no entity data is inferred.
"""
from decimal import Decimal, localcontext

from taxora.money import money, arithmetic_context
from taxora.source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _schedule_a(rows) -> dict:
    out_rows = []
    totals = {k: ZERO for k in ("c", "d", "e", "f", "g", "h", "i")}
    seen = set()
    identity_fields = ("name", "ein")
    for r in rows:
        if type(r) is not dict or not {"c", "d", "f", "g"}.issubset(r) or set(r) - {
            "c", "d", "f", "g", "h_additional", "basis_reduction", "name", "ein"
        }:
            raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule A row requires only c, d, f, g and optional reviewed exception adjustments.", "Schedule A row requires only c, d, f, g and optional reviewed exception adjustments.")
        c = money(str(r["c"]))
        d = money(str(r["d"]))
        f = money(str(r["f"]))
        g = money(str(r["g"]))
        h_additional = money(str(r.get("h_additional", "0.00")))
        basis_reduction = money(str(r.get("basis_reduction", "0.00")))
        if min(c, d, f, g, h_additional, basis_reduction) < ZERO:
            raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule A amounts cannot be negative.", "Schedule A amounts cannot be negative.")
        if any(k in r for k in identity_fields):
            if any(not isinstance(r.get(k), str) or not r[k].strip() for k in identity_fields):
                raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule A partnership name and EIN must both be provided when identifying a row.", "Schedule A partnership name and EIN must both be provided when identifying a row.")
            identity = (r["name"].strip().casefold(), r["ein"].strip())
            if identity in seen:
                raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule A partnership rows must have unique name and EIN pairs.", "Schedule A partnership rows must have unique name and EIN pairs.")
            seen.add(identity)
        e = c + d
        # Instructions p. 12: h is lesser of total e or current f+g, plus specified exceptions.
        h = min(e, f + g) + h_additional
        # Column i cannot represent a negative carryforward; excess treated-as-paid and basis reductions
        # consume the carryforward but cannot create a negative balance.
        i = max(e - h - basis_reduction, ZERO)
        row = {k: r[k] for k in identity_fields if k in r}
        row.update({"c": c, "d": d, "e": e, "f": f, "g": g, "h": h, "i": i})
        out_rows.append(row)
        for k in totals:
            totals[k] += row[k]
    return {"rows": out_rows, "line44": totals}


def schedule_a(rows) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    if type(rows) is not list:
        raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule A rows must be a list.", "Schedule A rows must be a list.")
    with localcontext(arithmetic_context()):
        return _schedule_a(rows)


def _schedule_b(rows) -> dict:
    out_rows = []
    total_c = total_d = ZERO
    for r in rows:
        if type(r) is not dict or set(r) != {"c", "d"}:
            raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule B row requires only columns c and d.", "Schedule B row requires only columns c and d.")
        c = money(str(r["c"]))
        d = money(str(r["d"]))
        if min(c, d) < ZERO:
            raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule B amounts cannot be negative.", "Schedule B amounts cannot be negative.")
        out_rows.append({"c": c, "d": d})
        total_c += c
        total_d += d
    return {"rows": out_rows, "line46": {"c": total_c, "d": total_d}}


def schedule_b(rows) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    if type(rows) is not list:
        raise refuse('Business Interest 8990 Schedules', 'n/a', "Schedule B rows must be a list.", "Schedule B rows must be a list.")
    with localcontext(arithmetic_context()):
        return _schedule_b(rows)


def part3_s_corp(*, line1, line2, line3, line4, line5, line22, line25, line26) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    with localcontext(arithmetic_context()):
        l1, l2, l3, l4, l5, l22, l25, l26 = (money(str(v)) for v in (line1, line2, line3, line4, line5, line22, line25, line26))
        if min(l1, l2, l3, l4, l5, l22, l25, l26) < ZERO:
            raise refuse('Business Interest 8990 Schedules', 'n/a', "Form 8990 pass-through and limitation lines cannot be negative.", "Form 8990 pass-through and limitation lines cannot be negative.")
        l38 = max(l5 - (l4 + l25), ZERO)
        l39 = max(l26 - l38, ZERO)
        # Printed Form 8990 calls for a decimal ratio and gives no 4-place
        # rounding instruction. Keep full precision through line 41.
        l40 = Decimal("0") if l26 == ZERO else l39 / l26
        l41 = (l40 * l22).quantize(Decimal("0.01"))
        l42 = max(l25 - (l1 + l2 + l3), ZERO)
        return {"38": l38, "39": l39, "40": l40, "41": l41, "42": l42}
