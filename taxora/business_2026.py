"""2026 business return chains for Forms 1065, 1120-S and 1120-H, from the printed 2026 form faces only.

Sources (pinned in data/irs-2026-pdf-sha256.json): f1065--2026.pdf (sha256 8cdecda3...), f1120s--2026.pdf
(1a421bec...), f1120h--2026.pdf (1de7200c...), f1065sk1--2026.pdf and f1120ssk--2026.pdf. The 2026
instructions (i1065, i1120s, i1120h) and Form 1125-A, 4562 and 4797 are not 2026 revisions yet, so
every supporting amount (cost of goods sold, Form 4797 gain, depreciation, other income and deductions,
credits, line 23a/23b taxes) is a reviewed entry: it is not recomputed or reconciled here, and no 2025
workpaper is called.

Page 1 of all three forms is in this module. The remaining printed 2026 pages and schedules are in
taxora.business_2026_pages and re-exported here:
- Form 1065: Schedule B questions, Schedule K and Analysis line 1, Schedule L, Schedule M-1, Schedule M-2,
  Schedule K-1 and the K-1 allocation summary;
- Form 1120-S: Schedule B questions, Schedule K, Schedule L, Schedule M-1, Schedule M-2, Schedule K-1 and
  the K-1 allocation summary;
- Form 1120-H: the 2026 form has only one printed page; form1120h_return adds header lines A-E and the
  line 26 overpayment split.
Every result is a review copy with instructions_reviewed=False, can_file=False and can_efile=False.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
UNVERIFIED = ("2026 form-face arithmetic only. The 2026 instructions are not posted or reviewed and "
              "supporting amounts are reviewed entries that are not reconciled. Not for filing.")


def _inputs(form, given, keys, signed, reviewed):
    if reviewed is not True:
        raise refuse('Business 2026', 'n/a', f"{form} requires an explicitly reviewed input set.", f"{form} requires an explicitly reviewed input set.")
    unknown = sorted(set(given) - set(keys))
    if unknown:
        raise refuse('Business 2026', 'n/a', f"{form} 2026: unknown line(s) {unknown}.", f"{form} 2026: unknown line(s) {unknown}.")
    missing = [k for k in keys if k not in given]
    if missing:
        raise refuse('Business 2026', 'see message', f"{form} 2026: line {missing[0]} is missing; enter 0 if none.", f"{form} 2026: line {missing[0]} is missing; enter 0 if none.")
    out = {}
    for k in keys:
        value = money(str(given[k]))
        if value < 0 and k not in signed:
            raise refuse('Business 2026', 'see message', f"{form} 2026: line {k} cannot be negative.", f"{form} 2026: line {k} cannot be negative.")
        out[k] = value
    return out


def _result(form, lines):
    return {"tax_year": 2026, "form": form, "lines": lines, "unverified": UNVERIFIED, "can_file": False}


F1065 = ("1a", "1b", "2", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15", "16a", "16b", "17", "18",
         "19", "20", "21", "24", "25", "26", "27", "29", "30")


def form1065_page1(lines, *, reviewed):
    """2026 Form 1065 lines 1a-32a. Line 6 is Form 4797 Part II line 19 (2026 numbering)."""
    v = _inputs("Form 1065", lines, F1065, ("4", "5", "6", "7"), reviewed)
    if v["1b"] > v["1a"] or v["16b"] > v["16a"]:
        raise refuse('Business 2026', '1b', "Form 1065 2026: line 1b can't exceed 1a, nor 16b exceed 16a.", "Form 1065 2026: line 1b can't exceed 1a, nor 16b exceed 16a.")
    v["1c"] = v["1a"] - v["1b"]
    v["3"] = v["1c"] - v["2"]
    v["8"] = sum((v[k] for k in ("3", "4", "5", "6", "7")), ZERO)
    v["16c"] = v["16a"] - v["16b"]
    v["22"] = sum((v[k] for k in ("9", "10", "11", "12", "13", "14", "15", "16c", "17", "18", "19", "20", "21")), ZERO)
    v["23"] = v["8"] - v["22"]
    v["28"] = sum((v[k] for k in ("24", "25", "26", "27")), ZERO)
    paid = v["29"] + v["30"]
    v["31"], v["32a"] = max(v["28"] - paid, ZERO), max(paid - v["28"], ZERO)
    return _result("1065", v)


F1120S = ("1a", "1b", "2", "4", "5", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19",
          "20", "23a", "23b", "24a", "24b", "24c", "24d", "25")


def form1120s_page1(lines, *, reviewed):
    """2026 Form 1120-S lines 1a-27. Line 4 is Form 4797 Part II line 19; lines 23a and 23b are reviewed entries."""
    v = _inputs("Form 1120-S", lines, F1120S, ("4", "5"), reviewed)
    if v["1b"] > v["1a"]:
        raise refuse('Business 2026', '1b', "Form 1120-S 2026: line 1b can't exceed line 1a.", "Form 1120-S 2026: line 1b can't exceed line 1a.")
    v["1c"] = v["1a"] - v["1b"]
    v["3"] = v["1c"] - v["2"]
    v["6"] = v["3"] + v["4"] + v["5"]
    v["21"] = sum((v[str(n)] for n in range(7, 21)), ZERO)
    v["22"] = v["6"] - v["21"]
    v["23c"] = v["23a"] + v["23b"]
    v["24z"] = v["24a"] + v["24b"] + v["24c"] + v["24d"]
    due = v["23c"] + v["25"]
    v["26"], v["27"] = max(due - v["24z"], ZERO), max(v["24z"] - due, ZERO)
    return _result("1120-S", v)


F1120H = ("1", "2", "3", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15", "21", "23a", "23b", "23c",
          "23d", "23e", "23f")


def form1120h(lines, *, timeshare, qualifies, reviewed):
    """2026 Form 1120-H lines 1-25. ``qualifies`` is the reviewer's statement that the 60% and 90% tests and the
    election requirements are met (the 2026 instructions that define them are not posted)."""
    if qualifies is not True:
        raise refuse('Business 2026', 'n/a', "Form 1120-H 2026: confirm the association meets the 60% and 90% tests; they are not "
                         "tested here.", "Form 1120-H 2026: confirm the association meets the 60% and 90% tests; they are not "
                         "tested here.")
    v = _inputs("Form 1120-H", lines, F1120H, ("6", "7"), reviewed)
    v["8"] = sum((v[str(n)] for n in range(1, 8)), ZERO)
    v["16"] = sum((v[str(n)] for n in range(9, 16)), ZERO)
    v["17"] = v["8"] - v["16"]
    v["19"] = max(v["17"] - Decimal("100.00"), ZERO)
    rate = Decimal("0.32") if timeshare else Decimal("0.30")
    v["20"] = (v["19"] * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if v["21"] > v["20"]:
        raise refuse('Business 2026', '21', "Form 1120-H 2026: line 21 credits can't exceed line 20.", "Form 1120-H 2026: line 21 credits can't exceed line 20.")
    v["22"] = v["20"] - v["21"]
    v["23g"] = sum((v[k] for k in ("23a", "23b", "23c", "23d", "23e", "23f")), ZERO)
    v["24"], v["25"] = max(v["22"] - v["23g"], ZERO), max(v["23g"] - v["22"], ZERO)
    return _result("1120-H", v)


# Beyond page 1: 2026 Schedules B, K, L, M-1, M-2, K-1 and the Form 1120-H full-return helper.
from taxora.business_2026_pages import (  # noqa: E402
    FORM1120H_PAGES,
    F1065_B_KEYS,
    F1065_K_AMOUNT,
    F1065_K1_BOXES,
    F1065_L_ASSET_INPUT,
    F1065_L_LIABILITY_INPUT,
    F1120S_B_KEYS,
    F1120S_K_AMOUNT,
    F1120S_K1_BOXES,
    F1120S_L_ASSET_INPUT,
    F1120S_L_LIABILITY_INPUT,
    form1065_k1,
    form1065_k1_summary,
    form1065_schedule_b,
    form1065_schedule_k,
    form1065_schedule_l,
    form1065_schedule_m1,
    form1065_schedule_m2,
    form1120h_return,
    form1120s_k1,
    form1120s_k1_summary,
    form1120s_schedule_b,
    form1120s_schedule_k,
    form1120s_schedule_l,
    form1120s_schedule_m1,
    form1120s_schedule_m2,
)
