"""California 2025 Schedule P (540NR), alternative minimum tax for nonresidents and part-year residents, Parts I and II.

Sources (pinned in data/ca-2025-sources-sha256.json): 2025-540nr-p.pdf (the schedule) and
2025-540nr-p-instructions.html (its instructions).
  Part I: 14 = lines 1 to 13 with line 6 as a subtraction; 19 = 14 + 15 + 16 - 17 - 18; 21 = 19 - 20, with the married
  filing separately addition (25% of line 21 over $479,188, at most $61,830).
  Part II: 22 = the exemption ($92,749 single or head of household, $123,667 joint or qualifying surviving spouse,
  $61,830 separate) less 25% of line 21 over $347,808 / $463,745 / $231,868, not below zero (the same worksheet as
  Schedule P (540)); 23 = 21 - 22; 24 = 7% of 23; 28 = 25 + 26 - 27; 30 = 28 + 29; 32 = 30 - 31; without itemized
  deductions 40 = 32; otherwise 34 = -(34a to 34e), 35 = 33 + 34, 36 = 21, 37 = 35 + 36, 38 = 32 / 37 (four decimals,
  at most 1.0000), 39 = 35 x 38, 40 = 32 - 39; 41 = 24; 42 = 41 / 21 (four decimals); 43 = 40 x 42;
  45 = 43 - 44, not below zero (Form 540NR line 71, filled when given there as amt_schedule).
Readings: whole dollars; when line 23 is zero or less, lines 24 and 43 are zero (instructions); line 42 zero when line 21
  is zero or less.
Refused: unreviewed input; the exemption limit for certain children under 24; an unknown status or line.
Entered, not computed: every Part I adjustment, line 29a-r, lines 25-27, 31, 33 and 44. Not built: Part III credits.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ca_schedules import STATUSES, _AMT

_P = "California Schedule P (540NR)"
PART1 = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "15", "16", "17", "18", "20")
POSITIVE = ("1", "2", "3", "5", "6", "16", "17", "18", "20")
PART2 = ("25", "26", "27", "29", "31", "33", "44")


def _four(top, bottom):
    return (top / bottom).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def compute_540nr_p(*, filing_status, itemized=False, part1=None, part2=None, child_under_24=False, reviewed=False):
    """part1: lines 1-13 (13 as the total of a-l), 15-18, 20; part2: lines 25, 26, 27, 29 (total of a-r), 31, 33, 44."""
    require_state_package("CA")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: filing status must be one of {STATUSES}.")
    if child_under_24:
        raise ValueError(f"{_P}: the exemption limit for certain children under age 24 is not built.")
    a, b = dict(part1 or {}), dict(part2 or {})
    for label, given, allowed in (("Part I", a, PART1), ("Part II", b, PART2)):
        if set(given) - set(allowed):
            raise ValueError(f"{_P} {label}: unknown lines {sorted(set(given) - set(allowed))}.")
    l = {}
    for k in PART1:
        v = a.get(k)
        v = "0" if v in (None, "") else str(v)
        l[k] = nonneg(_P, f"line {k}", v) if k in POSITIVE else signed(v)
    if itemized and l["1"]:
        raise ValueError(f"{_P}: line 1 is the standard deduction, for a return that does not itemize.")
    if not itemized and any(l[k] for k in ("2", "3", "4", "5", "18")):
        raise ValueError(f"{_P}: lines 2-5 and 18 are for a return that itemizes.")
    l["14"] = sum((l[k] for k in ("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "13")), ZERO) - l["6"]
    l["19"] = l["14"] + l["15"] + l["16"] - l["17"] - l["18"]
    l["21"] = l["19"] - l["20"]
    if filing_status == "mfs" and l["21"] > 479188:
        l["21"] += min(whole((l["21"] - 479188) * Decimal("0.25")), Decimal(61830))
    top, threshold = _AMT[filing_status]
    l["22"] = max(ZERO, top - whole(max(ZERO, l["21"] - threshold) * Decimal("0.25")))
    l["23"] = max(ZERO, l["21"] - l["22"])
    l["24"] = whole(l["23"] * Decimal("0.07"))
    for k in PART2:
        v = b.get(k)
        v = "0" if v in (None, "") else str(v)
        l[k] = signed(v) if k in ("25", "29") else nonneg(_P, f"line {k}", v)
    l["28"] = l["25"] + l["26"] - l["27"]
    l["30"] = l["28"] + l["29"]
    l["32"] = l["30"] - l["31"]
    if itemized:
        l["34"] = -(l["2"] + l["3"] + l["4"] + l["5"] + l["7"])
        l["35"] = l["33"] + l["34"]
        l["36"] = l["21"]
        l["37"] = l["35"] + l["36"]
        l["38"] = min(max(_four(l["32"], l["37"]), ZERO), Decimal(1)) if l["37"] > 0 else ZERO
        l["39"] = whole(l["35"] * l["38"])
        l["40"] = l["32"] - l["39"]
    else:
        if l["33"]:
            raise ValueError(f"{_P}: line 33 is for a return that itemizes.")
        l["40"] = l["32"]
    l["41"] = l["24"]
    l["42"] = _four(l["41"], l["21"]) if l["21"] > 0 else ZERO
    l["43"] = whole(max(l["40"], ZERO) * l["42"]) if l["23"] > 0 else ZERO
    l["45"] = max(l["43"] - l["44"], ZERO)
    return l
