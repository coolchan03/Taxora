"""Form 4797 Part III, gain from disposition of property under sections 1245, 1250, 1252, 1254, 1255
(checklist 9.5 draft; up to four property columns A-D).

Source: references/federal/irs/2025/f4797--2025.pdf Part III, lines 20-32 (captions and the printed
arithmetic). Per column: line 23 = line 21 minus line 22; line 24 = line 20 minus line 23;
25b = smaller of line 24 or 25a; 26c = line 24 minus 26a (zero if negative); 26e = smaller of 26c or 26d;
26g = 26b + 26e + 26f; 27c = smaller of 24 or 27b; 28b = smaller of 24 or 28a; 29b = smaller of 24 or 29a.
Line 30 = sum of line 24; line 31 = sum of 25b, 26g, 27c, 28b, 29b; line 32 = line 30 minus line 31.
Explicit inputs (from the instructions, not computed here): 26b (applicable percentage times the smaller
of 24 or 26a), 27a and 27b (applicable percentage applied to soil and clearing expenses), 28a, 29a, 26d, 26f.
"""
from decimal import Decimal
from taxora.money import money


class Form4797Part3Error(ValueError):
    pass


def _nonneg(name, v):
    if v < 0:
        raise Form4797Part3Error(f"{name} cannot be negative.")
    return v


def part3(columns) -> dict:
    if not isinstance(columns, (list, tuple)) or not 1 <= len(columns) <= 4:
        raise Form4797Part3Error("Part III takes one to four property columns.")
    out_cols = []
    total24 = Decimal("0")
    total31 = Decimal("0")
    for i, c in enumerate(columns):
        g = lambda k: money(c.get(k, "0.00"))
        l20, l21, l22 = g("line20"), g("line21"), g("line22")
        for name, v in (("line 20", l20), ("line 21", l21), ("line 22", l22)):
            _nonneg(f"Column {'ABCD'[i]} {name}", v)
        l23 = l21 - l22
        l24 = l20 - l23
        l25a = g("line25a")
        l25b = min(l24, l25a)
        l26a, l26b, l26d, l26f = g("line26a"), g("line26b"), g("line26d"), g("line26f")
        l26c = max(Decimal("0"), l24 - l26a)
        l26e = min(l26c, l26d)
        l26g = l26b + l26e + l26f
        l27a, l27b = g("line27a"), g("line27b")
        l27c = min(l24, l27b)
        l28b = min(l24, g("line28a"))
        l29b = min(l24, g("line29a"))
        total24 += l24
        total31 += l25b + l26g + l27c + l28b + l29b
        out_cols.append({"23": str(l23), "24": str(l24), "25b": str(l25b), "26c": str(l26c),
                         "26e": str(l26e), "26g": str(l26g), "27c": str(l27c), "28b": str(l28b),
                         "29b": str(l29b)})
    return {"columns": out_cols, "line30": str(total24), "line31": str(total31),
            "line32": str(total24 - total31)}
