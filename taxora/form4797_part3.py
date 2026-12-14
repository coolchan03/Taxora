"""Form 4797 Part III: gain from disposition of section 1245, 1250, 1252, 1254 and 1255 property (2025).

Source (read-only): references/federal/irs/2025/f4797--2025.pdf, Part III lines 20-32 (captions below).
Per property column (A-D): 23 = 21 - 22; 24 = 20 - 23; 25b = min(24, 25a); 26b = applicable percentage
(100% by default) x min(24, 26a); 26c = 24 - 26a; 26e = min(26c, 26d); 26g = 26b + 26e + 26f;
27c = min(24, 27b); 28b = min(24, 28a); 29b = min(24, 29a).
Summary: 30 = sum of line 24 across columns; 31 = sum of 25b, 26g, 27c, 28b, 29b; 32 = 30 - 31.
Line 26b percentage defaults to 100% per references/federal/irs/2025/i4797--2025.pdf (line 26b instructions);
low-income housing percentages under section 1250(a)(1)(B) must be supplied explicitly.
Exact Decimal money; blank inputs refused.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 4797 Part III"
ZERO = Decimal("0.00")


def _a(key, p):
    if key not in p or p[key] is None:
        raise ValueError(f"Missing {FORM} input {key}; enter 0 if none.")
    return money(str(p[key]))


def property_column(p: dict) -> dict:
    l23 = _a("21", p) - _a("22", p)
    l24 = _a("20", p) - l23
    l25a = _a("25a", p)
    l25b = min(l24, l25a)
    # i4797--2025: "Generally, use 100% as the percentage for this line" (low-income housing excepted).
    pct = Decimal(str(p.get("26b_applicable_percentage", "1")))
    if pct < 0 or pct > 1:
        raise ValueError("Applicable percentage for line 26b must be between 0 and 1.")
    l26a = _a("26a", p)
    l26b = (pct * min(l24, l26a)).quantize(Decimal("0.01"))
    l26c = l24 - l26a
    l26d = _a("26d", p)
    l26e = min(max(l26c, ZERO), l26d)
    l26f = _a("26f", p)
    l26g = l26b + l26e + l26f
    l27c = min(l24, _a("27b", p))
    l28b = min(l24, _a("28a", p))
    l29b = min(l24, _a("29a", p))
    return {"23": l23, "24": l24, "25b": l25b, "26g": l26g, "27c": l27c, "28b": l28b, "29b": l29b}


def part3(columns: list) -> dict:
    if type(columns) is not list or not columns or len(columns) > 4:
        raise ValueError("Form 4797 Part III takes one to four property columns (A-D).")
    cols = [property_column(c) for c in columns]
    l30 = sum((c["24"] for c in cols), ZERO)
    l31 = sum((c["25b"] + c["26g"] + c["27c"] + c["28b"] + c["29b"] for c in cols), ZERO)
    return {"columns": cols, "30": l30, "31": l31, "32": l30 - l31}
