"""Mississippi 2025 Form 80-401, Tax Credit Summary Schedule (individual).

Pinned source (references/state-local/US-MS/2025/80401258.pdf, SHA-256 in
data/ms-2025-sources-sha256.json): Form 80-401-25-8-1-000 (Rev. 09/25); 2025
Form 80-100 instructions page 17.

The form lists the credit codes (two digits, 02 through 60) and has four
income tax credit rows. For each row:
  column B = credit earned this year
  column C = credit received from a pass-through entity
  column D = credit carryover from prior year
  column E = credit used this year
  column F = credit expired or allocated this year
  column G = credit carryover available for next year (B + C + D - E - F)
Line 1 = total column E; Form 80-105 line 19 (Form 80-205 line 21) takes it.
Line 2 = total column G.
Codes marked with an asterisk on the form have no carryover: 02, 03, 11, 12,
27, 41, 44, 50 and 60 (MFLEX; 80-100 instructions p. 27). A carryover in column D, or an unused balance in column G,
is refused for those codes; the unused amount goes in column F.

Refused: unreviewed input; more than four rows; a repeated code; a code not on
the form; a negative amount; credit used above what is available; used plus
expired above what is available; a carryover on an asterisk code. Amounts are
kept to the cent; the Form 80-105 line 19 copy is rounded to whole dollars.
"""
from decimal import Decimal

from taxora.entry_state_tables import Box, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

YEAR = 2025
ZERO = Decimal("0.00")
FORM_SHA256 = "a982d87ede43d6c95266e00adfcd69d59977435a1b5b6b87552ef77a3945de96"
CODES = frozenset({2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26,
                   27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 50, 60})
NO_CARRYOVER = frozenset({2, 3, 11, 12, 27, 41, 44, 50, 60})
SOURCES = {
    "form_80_401": "references/state-local/US-MS/2025/80401258.pdf",
    "form_80_401_sha256": FORM_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824",
}

ENTRY_TABLES = {
    "rows": rows(Box("code", "Column A: credit code (02-60)", "text", True),
                 Box("earned", "Column B: credit earned this year", "text"),
                 Box("received", "Column C: credit received from a pass-through entity", "text"),
                 Box("carryover", "Column D: credit carryover from prior year", "text"),
                 Box("used", "Column E: credit used this year", "text"),
                 Box("expired", "Column F: credit expired or allocated this year", "text"), limit=4),
}
ENTRY_CAPTIONS = {"rows": "Form 80-401 income tax credits (up to four rows)"}
_ROW_KEYS = {"code", "earned", "received", "carryover", "used", "expired"}


def _refuse(message, fix, line="n/a"):
    raise refuse("80-401", line, message, fix)


def _cents(value, label, *, allow_blank=True):
    if value in (None, "") and allow_blank:
        return ZERO
    try:
        return money(str(value))
    except ValueError as exc:
        _refuse(f"{label}: {exc}", f"Enter a non-negative amount with at most two decimals for {label}.")


def compute_80_401(rows=None, *, reviewed=False):
    """Form 80-401: rows, per-code carryover and lines 1-2 totals.

    Returns the printed line values (`r1_code` ... `r4_available`, `1`, `2`),
    the row detail, and a `credit_summary` copy for the print map section.
    """
    require_state_package("MS")
    if reviewed is not True:
        _refuse("Mississippi Form 80-401 input must be reviewed.", "Tick the reviewed box.")
    rows = [] if rows is None else rows
    if not isinstance(rows, list):
        _refuse("Expected a list of credit rows.", "Enter one row per credit code.")
    if len(rows) > 4:
        _refuse("Form 80-401 has four credit rows.", "If more than four credits are claimed, attach a supplemental schedule and enter the total on line 1.")
    detail, seen, flat = [], set(), {}
    for index, row in enumerate(rows, start=1):
        if type(row) is not dict or not set(row) <= _ROW_KEYS or "code" not in row:
            _refuse(f"Form 80-401 row {index} is incomplete.", "Give a code and the B-F amounts.")
        raw_code = str(row.get("code", "")).strip()
        if not raw_code.isdigit():
            _refuse(f"Form 80-401 row {index} code {raw_code!r} is not a two-digit code.", "Use a code from the form's list, such as 05 or 34.")
        code = int(raw_code)
        if code not in CODES:
            _refuse(f"Form 80-401 code {code} is not on the form's list.", "Use a two-digit code printed on Form 80-401.")
        if code in seen:
            _refuse(f"Form 80-401 code {code} is repeated.", "Combine the amounts for one code on one row.")
        seen.add(code)
        amounts = {key: _cents(row.get(key, ""), f"code {code:02d} column {col}")
                   for key, col in (("earned", "B"), ("received", "C"), ("carryover", "D"),
                                    ("used", "E"), ("expired", "F"))}
        if min(amounts.values()) < ZERO:
            _refuse(f"Form 80-401 code {code:02d} amounts cannot be negative.", "Enter non-negative amounts.")
        available = amounts["earned"] + amounts["received"] + amounts["carryover"]
        if code in NO_CARRYOVER and amounts["carryover"] > ZERO:
            _refuse(f"Form 80-401 code {code:02d} has no carryover available (marked * on the form).",
                    "Leave column D at zero for that code.")
        if amounts["used"] > available:
            _refuse(f"Form 80-401 code {code:02d}: credit used exceeds credit available.",
                    "Column E cannot exceed columns B + C + D.")
        carry = available - amounts["used"] - amounts["expired"]
        if carry < ZERO:
            _refuse(f"Form 80-401 code {code:02d}: used plus expired exceeds credit available.",
                    "Check columns E and F.")
        if code in NO_CARRYOVER and carry > ZERO:
            _refuse(f"Form 80-401 code {code:02d} has no carryover available (marked * on the form).",
                    "Show the unused amount as expired in column F.")
        detail.append({"code": code, **amounts, "available": carry})
        flat[f"r{index}_code"] = f"code:{code:02d}"
        for key in ("earned", "received", "carryover", "used", "expired"):
            flat[f"r{index}_{key}"] = amounts[key]
        flat[f"r{index}_available"] = carry
    line_1 = sum((row["used"] for row in detail), ZERO)
    line_2 = sum((row["available"] for row in detail), ZERO)
    flat.update({"1": line_1, "2": line_2})
    out = {
        "form": "80-401", "tax_year": YEAR,
        "rows": [{**row, **{key: f"{row[key]:.2f}" for key in ("earned", "received", "carryover", "used", "expired", "available")}}
                 for row in detail],
        "line1": f"{line_1:.2f}", "line2": f"{line_2:.2f}",
        **flat,
        "verification_status": "verified", "sources": dict(SOURCES),
        "can_finalize": False, "can_file": False, "can_efile": False,
    }
    out["credit_summary"] = dict(flat)
    return out
