"""Georgia 2025 Form 600S: Schedules 5-8, from federal income to Georgia net income.

Sources (pinned in data/ga-2025-sources-sha256.json): 2025-600s.pdf, the printed 2025 Form 600S (Rev. 09/11/25)
pages 2-3, and it611s.pdf (2025 IT-611S, "Allocation and Apportionment of Income").
  Schedule 8 line 5 = lines 1-4. Schedule 7 line 8 = lines 1-7 (line 4 is reserved).
  Schedule 6: 3c = 3a - 3b; 7 = 1 + 2 + 3c + 4a..4f + 5 + 6; 9 = 7 + 8; 11 = 9 - 10.
  Schedule 5: 1 = Sch. 6 line 11; 3 = 1 - 2; 4 = the Schedule 9 ratio (six decimals); 5 = 3 x 4; 7 = 5 + 6.
  Amounts are whole dollars ("round to nearest dollar"). Line 5 rounds half away from zero.
Refused (ValueError): cents or non-numeric amounts, a nonzero Schedule 7 line 4 (reserved), a ratio outside 0 to 1 or
with more than six decimals, unreviewed input.
Entered, not computed: each Schedule 6, 7 and 8 line (including the interest-expense reduction of U.S. obligation
interest), Schedule 5 lines 2 and 6, and the Schedule 9 ratio.
Not built: Schedules 1-4 and 9-12, the income tax (entity-level election), net worth tax on the 600S, Form 600S-CA.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package
from .diagnostics import refuse

SCHEDULE6 = ("1", "2", "3a", "3b", "4a", "4b", "4c", "4d", "4e", "4f", "5", "6")
SCHEDULE7 = ("1", "2", "3", "5", "6", "7")
SCHEDULE8 = ("1", "2", "3", "4")
_WHOLE = re.compile(r"-?\d+")


def _whole(label, value):
    if isinstance(value, bool) or not isinstance(value, (int, str)) or not _WHOLE.fullmatch(str(value)):
        raise refuse('State GA Form600S Income', 'n/a', f"Georgia Form 600S {label} must be a whole-dollar amount (an integer or digit string).", f"Georgia Form 600S {label} must be a whole-dollar amount (an integer or digit string).")
    return Decimal(str(value))


def _schedule(label, entered, allowed):
    unknown = sorted(set(entered or {}) - set(allowed))
    if unknown:
        raise refuse('State GA Form600S Income', 'see message', f"Georgia Form 600S {label} has no enterable line {', '.join(unknown)}.", f"Georgia Form 600S {label} has no enterable line {', '.join(unknown)}.")
    return {line: _whole(f"{label} line {line}", (entered or {}).get(line, 0)) for line in allowed}


def compute_600s_net_income(*, schedule6, schedule7=None, schedule8=None, allocated_everywhere=0,
                            ga_ratio=None, allocated_to_georgia=0, reviewed=False):
    """Return Schedules 5-8 as {'s5': ..., 's6': ..., 's7': ..., 's8': ...} keyed by printed line."""
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Form600S Income', 'n/a', "Georgia Form 600S input must be reviewed.", "Georgia Form 600S input must be reviewed.")
    if ga_ratio is None or isinstance(ga_ratio, (bool, float)):
        raise refuse('State GA Form600S Income', '4', "Georgia Form 600S Schedule 5 line 4 ratio must be entered as a string or Decimal (Schedule 9).", "Georgia Form 600S Schedule 5 line 4 ratio must be entered as a string or Decimal (Schedule 9).")
    if not re.fullmatch(r"[01]?(\.\d{1,6})?|[01]\.", str(ga_ratio)) or str(ga_ratio) in ("", "."):
        raise refuse('State GA Form600S Income', '4', "Georgia Form 600S Schedule 5 line 4 ratio must be 0 to 1 with at most six decimals.", "Georgia Form 600S Schedule 5 line 4 ratio must be 0 to 1 with at most six decimals.")
    ratio = Decimal(str(ga_ratio))
    if ratio > 1:
        raise refuse('State GA Form600S Income', '4', "Georgia Form 600S Schedule 5 line 4 ratio cannot exceed 1.", "Georgia Form 600S Schedule 5 line 4 ratio cannot exceed 1.")
    s7 = _schedule("Schedule 7", schedule7, SCHEDULE7)
    s7["8"] = sum(s7.values(), Decimal(0))
    s8 = _schedule("Schedule 8", schedule8, SCHEDULE8)
    s8["5"] = sum(s8.values(), Decimal(0))
    s6 = _schedule("Schedule 6", schedule6, SCHEDULE6)
    s6["3c"] = s6["3a"] - s6["3b"]
    s6["7"] = sum((s6[k] for k in ("1", "2", "3c", "4a", "4b", "4c", "4d", "4e", "4f", "5", "6")), Decimal(0))
    s6["8"] = s7["8"]
    s6["9"] = s6["7"] + s6["8"]
    s6["10"] = s8["5"]
    s6["11"] = s6["9"] - s6["10"]
    s5 = {"1": s6["11"], "2": _whole("Schedule 5 line 2", allocated_everywhere), "4": ratio}
    s5["3"] = s5["1"] - s5["2"]
    s5["5"] = (s5["3"] * ratio).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    s5["6"] = _whole("Schedule 5 line 6", allocated_to_georgia)
    s5["7"] = s5["5"] + s5["6"]
    return {"s5": s5, "s6": s6, "s7": s7, "s8": s8}
