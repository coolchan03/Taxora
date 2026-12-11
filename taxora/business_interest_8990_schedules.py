"""Form 8990 Schedule A (partner items, lines 43-44), Schedule B (S shareholder items, lines 45-46) and
Part III (S corporation pass-through items, lines 38-42). Draft (2025).

Sources (read-only, references/federal/irs/2025/f8990--2025.pdf, Rev. 12-2025 text):
  Schedule A columns: (c) current-year excess business interest expense; (d) prior-year carryforward;
    (e) = (c) + (d); (f) current-year excess taxable income; (g) current-year excess business interest income;
    (h) excess business interest expense treated as paid or accrued (Section I line 3); (i) carryforward.
    Line 44 = total of each column. Column (i) is computed separately for each partnership as
    max(0, (e) - (h)); excess treated as paid for one partnership cannot reduce another partnership's
    carryforward. When identity fields are provided, names and EINs must be present and unique.
  Schedule B columns: (c) current-year excess taxable income; (d) current-year excess business interest income.
    Line 46 = total of each column.
  Part III lines 38-42: 38 = max(0, line 5 - (line 4 + line 25)); 39 = max(0, line 26 - line 38);
    40 = line 39 / line 26 (0 when line 26 is 0); 41 = line 40 x line 22; 42 = max(0, line 25 - (1 + 2 + 3)).
Caller supplies per-partnership and per-S-corporation rows; no entity data is inferred.
"""
from decimal import Decimal

from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")


def schedule_a(rows) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    out_rows = []
    totals = {k: ZERO for k in ("c", "d", "e", "f", "g", "h", "i")}
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) - {"c", "d", "f", "g", "h", "name", "ein"}:
            raise ValueError("Schedule A row has unknown fields or is not an object.")
        c = money(str(r["c"]))
        d = money(str(r["d"]))
        f = money(str(r["f"]))
        g = money(str(r["g"]))
        h = money(str(r["h"]))
        if min(c, d, f, g, h) < ZERO:
            raise ValueError("Schedule A amounts cannot be negative.")
        identity_fields = ("name", "ein")
        if any(k in r for k in identity_fields):
            if any(not isinstance(r.get(k), str) or not r[k].strip() for k in identity_fields):
                raise ValueError("Schedule A partnership name and EIN must both be provided when identifying a row.")
            identity = (r["name"].strip().casefold(), r["ein"].strip())
            if identity in seen:
                raise ValueError("Schedule A partnership rows must have unique name and EIN pairs.")
            seen.add(identity)
        e = c + d
        i = max(e - h, ZERO)
        row = {k: r[k] for k in identity_fields if k in r}
        row.update({"c": c, "d": d, "e": e, "f": f, "g": g, "h": h, "i": i})
        out_rows.append(row)
        for k in totals:
            totals[k] += row[k]
    return {"rows": out_rows, "line44": totals}


def schedule_b(rows) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    out_rows = []
    total_c = total_d = ZERO
    for r in rows:
        if not isinstance(r, dict) or set(r) != {"c", "d"}:
            raise ValueError("Schedule B rows must contain exactly columns c and d.")
        c = money(str(r["c"]))
        d = money(str(r["d"]))
        if min(c, d) < ZERO:
            raise ValueError("Schedule B amounts cannot be negative.")
        out_rows.append({"c": c, "d": d})
        total_c += c
        total_d += d
    return {"rows": out_rows, "line46": {"c": total_c, "d": total_d}}


def part3_s_corp(*, line1, line2, line3, line4, line5, line22, line25, line26) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    l1, l2, l3, l4, l5, l22, l25, l26 = (money(str(v)) for v in (line1, line2, line3, line4, line5, line22, line25, line26))
    if min(l1, l2, l3, l4, l5, l22, l25, l26) < ZERO:
        raise ValueError("Form 8990 Part III input amounts must be nonnegative.")
    l38 = max(l5 - (l4 + l25), ZERO)
    l39 = max(l26 - l38, ZERO)
    l40 = Decimal("0") if l26 == ZERO else (l39 / l26).quantize(Decimal("0.0001"))
    l41 = (l40 * l22).quantize(Decimal("0.01"))
    l42 = max(l25 - (l1 + l2 + l3), ZERO)
    return {"38": l38, "39": l39, "40": l40, "41": l41, "42": l42}
