"""Form 1040 (2025) return lines from the reviewed individual workpapers, calculation only.

The reviewed income, deduction, regular tax and settlement workpapers (route
"income-tax-settlement" in taxora/individual_workpapers.py) produce line candidates. This
module feeds their source lines (1z, 2b, 3b, 4b, 5b, 6b, 7a, 8, 10, 12e, 13a, 13b, 16, 17,
19, 20, 23, 25d, 26, 27a, 28-31) into the independent line arithmetic in
taxora/form1040_chain.py and refuses the return unless every computed line (9, 11a, 14, 15,
18, 21, 22, 24, 32, 33, 34, 37) agrees to the cent. Line 11b repeats line 11a on page 2 of
the 2025 Form 1040, and line 35a can't be more than line 34.

Source: f1040--2025.pdf line captions; the workpapers cite their own 2025 sources.
Screens and printing belong to the UI work.
"""
from __future__ import annotations

from decimal import Decimal

from taxora.form1040_chain import INPUTS, ChainError, chain
from taxora.individual_workpapers import run

ROUTE = "income-tax-settlement"


def build(request):
    """request: an individual-workpaper envelope for the income-tax-settlement route."""
    if type(request) is not dict or request.get("workpaper") != ROUTE:
        raise ChainError(f"Form 1040 return lines need the {ROUTE!r} workpaper route.")
    composed = run(request)
    cand = composed["1040_line_candidates"]
    missing = [k for k in INPUTS if k not in cand]
    if missing:
        raise ChainError(f"Workpapers left Form 1040 lines {missing} without a figure.")
    computed = chain({k: cand[k] for k in INPUTS})
    diffs = {k: (cand.get(k), v) for k, v in computed.items()
             if cand.get(k) is None or Decimal(cand[k]) != Decimal(v)}
    if diffs:
        raise ChainError(f"Workpaper and Form 1040 line arithmetic disagree: {diffs}.")
    if Decimal(cand["11b"]) != Decimal(cand["11a"]):
        raise ChainError("Form 1040 line 11b must repeat line 11a.")
    if Decimal(cand.get("35a", "0")) > Decimal(computed["34"]):
        raise ChainError("Form 1040 line 35a can't be more than line 34.")
    lines = {**cand, **computed}
    return {"lines": lines, "workpapers": composed,
            "can_finalize": False, "can_file": False, "can_efile": False}
