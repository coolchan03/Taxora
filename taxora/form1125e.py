"""Form 1125-E, Compensation of Officers (Rev. October 2016), lines 1-4.

Sources (gitignored references/federal/irs/2025/):
- f1125e.pdf, SHA-256 7d3295ba7039b4b0e84786f75f481dd1ca98df10c0695fade6fdaacc6817e729:
  line 1 columns (a) name, (b) social security number, (c) percent of time devoted to business,
  (d)/(e) percent of common/preferred stock owned, (f) amount of compensation; line 2 total
  compensation of officers; line 3 compensation of officers claimed on Form 1125-A or elsewhere
  on return; line 4 = line 2 - line 3, entered on the return's officer compensation line.
- i1125e.pdf (Rev. October 2018), SHA-256 8a0d1031aaa6229e8528657a9fcef3b4f8dc03d84f9c4a7abd6d82b344d45854:
  complete it when total receipts are $500,000 or more and the entity deducts officer
  compensation; column (b) may give only the last four digits of the SSN.
- 2025 Instructions for Form 1120-S, line 7: total receipts are "page 1, line 1a, plus lines 4
  and 5; income reported on Schedule K, lines 3a, 4, 5a, and 6; income or net gain reported on
  Schedule K, lines 7, 8a, 9, and 10; and income or net gain reported on Form 8825, lines 2, 21,
  and 22a"; when $500,000 or more, line 7 is Form 1125-E line 4.
"""
import re
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
THRESHOLD = Decimal("500000.00")
ROW = {"name", "ssn", "time_percent", "common_percent", "preferred_percent", "compensation"}
SSN = re.compile(r"\d{3}-\d{2}-\d{4}|\d{4}")


def _amount(value, what, signed=False):
    try:
        out = money(str(value))
    except ValueError:
        raise ValueError(f"Form 1125-E {what} is not an amount.") from None
    if out < ZERO and not signed:
        raise ValueError(f"Form 1125-E {what} can't be negative.")
    return out


def compute(*, officers, line3):
    """Lines 2-4 from the officer rows (line 1) and line 3."""
    if type(officers) not in (list, tuple) or not officers:
        raise ValueError("Form 1125-E line 1 needs at least one officer.")
    rows = []
    for i, row in enumerate(officers, 1):
        if type(row) is not dict or set(row) != ROW:
            raise ValueError("Each Form 1125-E officer needs " + ", ".join(sorted(ROW)) + ".")
        if type(row["name"]) is not str or not row["name"].strip():
            raise ValueError(f"Form 1125-E officer {i} needs a name.")
        if type(row["ssn"]) is not str or not SSN.fullmatch(row["ssn"]):
            raise ValueError(f"Form 1125-E officer {i}: column (b) is the SSN (NNN-NN-NNNN) or its last four digits.")
        out = {"name": row["name"].strip(), "ssn": row["ssn"]}
        for key in ("time_percent", "common_percent", "preferred_percent"):
            pct = _amount(row[key], f"officer {i} {key}")
            if pct > 100:
                raise ValueError(f"Form 1125-E officer {i} {key} is over 100%.")
            out[key] = pct
        out["compensation"] = _amount(row["compensation"], f"officer {i} column (f)")
        rows.append(out)
    line2 = sum((r["compensation"] for r in rows), ZERO)
    line3 = _amount(line3, "line 3")
    if line3 > line2:
        raise ValueError("Form 1125-E line 3 can't be more than line 2.")
    return {"1": rows, "2": line2, "3": line3, "4": line2 - line3}


def total_receipts_1120s(*, page1_1a, page1_4, page1_5, schedule_k, form8825=ZERO):
    """Total receipts for the $500,000 test (2025 i1120s line 7): page 1 lines 1a, 4 and 5 as
    entered; income on Schedule K lines 3a, 4, 5a and 6; income or net gain (positive amounts
    only) on lines 7, 8a, 9 and 10; and the Form 8825 lines 2, 21 and 22a income given."""
    total = money(str(page1_1a)) + money(str(page1_4)) + money(str(page1_5))
    for line in ("3a", "4", "5a", "6"):
        total += money(str(schedule_k.get(line, "0")))
    for line in ("7", "8a", "9", "10"):
        total += max(ZERO, money(str(schedule_k.get(line, "0"))))
    return total + money(str(form8825))
