"""Mississippi 2025 Form 84-401, Tax Credit Summary Schedule: rows (columns A-G) and totals (lines 1-4).

Sources (pinned in data/ms-2025-sources-sha256.json): Form 84-401-25-8-1-000 (Rev. 10/25) and the 2025 PTE instructions (Form 84-100) credit list.
  Each row: code, B earned this year, C received from pass-through entity, D carryover from prior year, E used this year, F expired or allocated this year;
  G carryover available for next year = B + C + D - E - F.
  Part I (franchise tax credits) covers codes 16, 19, 50 and 60. Part II (income tax credits) covers every other listed code, at most three rows on the form.
  Line 1 = total column E of Part I (Form 84-105 line 3); line 2 = total column G of Part I; line 3 = total column E of Part II (Form 84-105 line 7); line 4 = total column G of Part II.
  Codes marked "carryover not available" on the form: 11, 12, 41, 44, 50.
Refused (ValueError): codes not on the form's list; a carryover (column D) or an unused balance (column G) on a no-carryover code (the unused amount must be shown as expired in column F:
this reading of the starred note is recorded in KNOWN_ISSUES); credit used above what is available (B + C + D); a negative amount; more than three Part II rows; a repeated code;
an unreviewed input.
Not built: the per-credit limits (percent of tax, expiry years and eligibility) described in the instructions; the form takes these amounts as entered.
"""
from decimal import Decimal

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CODES = frozenset({2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
                   34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 50, 60})
FRANCHISE_CODES = frozenset({16, 19, 50, 60})
NO_CARRYOVER = frozenset({11, 12, 41, 44, 50})
ZERO = Decimal("0.00")


def _row(row):
    code = row["code"]
    if isinstance(code, bool) or not isinstance(code, int) or code not in CODES:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 credit code {code!r} is not on the form's list.", f"Mississippi 84-401 credit code {code!r} is not on the form's list.")
    amounts = {k: money(row.get(k, "0")) for k in ("earned", "received", "carryover", "used", "expired")}
    if min(amounts.values()) < 0:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 code {code} amounts cannot be negative.", f"Mississippi 84-401 code {code} amounts cannot be negative.")
    available = amounts["earned"] + amounts["received"] + amounts["carryover"]
    if code in NO_CARRYOVER and amounts["carryover"] > 0:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 code {code}: carryover is not available.", f"Mississippi 84-401 code {code}: carryover is not available.")
    if amounts["used"] > available:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 code {code}: credit used exceeds credit available.", f"Mississippi 84-401 code {code}: credit used exceeds credit available.")
    g = available - amounts["used"] - amounts["expired"]
    if g < 0:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 code {code}: used plus expired exceeds credit available.", f"Mississippi 84-401 code {code}: used plus expired exceeds credit available.")
    if code in NO_CARRYOVER and g > 0:
        raise refuse('State MS Credit Summary', 'n/a', f"Mississippi 84-401 code {code}: carryover is not available; show the unused amount as expired (column F).", f"Mississippi 84-401 code {code}: carryover is not available; show the unused amount as expired (column F).")
    return {"code": code, "used": amounts["used"], "carryover_available": g}


def compute_84_401(rows, *, reviewed=False):
    require_state_package("MS")
    if not reviewed:
        raise refuse('State MS Credit Summary', 'n/a', "Mississippi 84-401 input must be reviewed.", "Mississippi 84-401 input must be reviewed.")
    codes = [r["code"] for r in rows]
    if len(set(codes)) != len(codes):
        raise refuse('State MS Credit Summary', 'n/a', "Mississippi 84-401 repeats a credit code.", "Mississippi 84-401 repeats a credit code.")
    done = [_row(r) for r in rows]
    part1 = [r for r in done if r["code"] in FRANCHISE_CODES]
    part2 = [r for r in done if r["code"] not in FRANCHISE_CODES]
    if len(part2) > 3:
        raise refuse('State MS Credit Summary', 'n/a', "Mississippi 84-401 Part II has room for three credits; more need the instructions' attachment.", "Mississippi 84-401 Part II has room for three credits; more need the instructions' attachment.")
    return {"rows": done,
            "line1": sum((r["used"] for r in part1), ZERO), "line2": sum((r["carryover_available"] for r in part1), ZERO),
            "line3": sum((r["used"] for r in part2), ZERO), "line4": sum((r["carryover_available"] for r in part2), ZERO)}
