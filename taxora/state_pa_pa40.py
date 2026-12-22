"""Pennsylvania 2025 Form PA-40 (full-year resident): lines 1a-36.

Sources (pinned in data/pa-2025-sources-sha256.json): 2025_pa-40.pdf (PA-40 MOD 04-25) and 2025_pa-40in.pdf (2025 booklet), "Losses on lines
4, 5 and 6 only", the spouse netting rules and lines 9-12.
  Each spouse nets their own income within a class (jointly owned items already split). A class line adds the positive spouse amounts and drops the
  other spouse's loss; only when neither is positive does it add the losses. Line 1c = 1a - 1b per spouse. Line 9 adds positive class amounts only
  (no loss offsets another class). Line 11 = 9 - 10; line 12 = 3.07% of line 11; 18 = 14 + 15 + 16; 24 = 13 + 18 + 21 + 22 + 23;
  26 = 12 + 25 - 24 when positive; 28 = 12 + 25 + 27 - 24 when positive; 29 = 24 - 12 - 25 - 27 when positive; lines 30-36 must total line 29.
  Whole dollars: under $0.50 drops, $0.50 or more rounds up.
Refused (ValueError): part-year and nonresident (line 17, Schedule NRK-1), losses in classes 1c, 2, 3, 7 or 8, line 1b above line 1a, line 10 above
line 9, line 25 not entered, lines 30-36 not equal to line 29, a second spouse on a non-joint return, unreviewed input.
Entered, not computed: every class amount (PA rules differ from federal), Schedule O deductions, Schedule SP credit, credits, use tax, penalties.
Not built: Schedules A, B, C, D, E, J, O, SP, G-L, OC, DC, the per-spouse line 10 limit.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal(0)
RATE = Decimal("0.0307")
CLASSES = ("1a", "1b", "2", "3", "4", "5", "6", "7", "8")
SIGNED = ("4", "5", "6")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _m(v):
    return _w(money(v))


def _a(label, v):
    m = _m(v)
    if m < 0:
        raise ValueError(f"Pennsylvania PA-40 {label} cannot be negative.")
    return m


def compute_pa40(*, taxpayer, spouse=None, joint=False, deductions="0", withholding="0", prior_credit="0",
                 estimated_payments="0", extension_payment="0", sp_forgiveness_credit="0", resident_credit="0",
                 other_credits="0", use_tax=None, penalties="0", allocation=None, part_year_or_nonresident=False,
                 reviewed=False):
    """`taxpayer`/`spouse` map class lines '1a'-'8' to each person's PA amounts. `allocation` maps lines '30'-'36'."""
    require_state_package("PA")
    if not reviewed:
        raise ValueError("Pennsylvania PA-40 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Pennsylvania PA-40 part-year and nonresident returns are not supported.")
    if spouse is not None and not joint:
        raise ValueError("Pennsylvania PA-40 spouse income belongs on a joint return only.")
    if use_tax is None:
        raise ValueError("Pennsylvania PA-40 line 25 use tax must be entered (enter 0 when none is owed).")
    people = []
    for data in (taxpayer, spouse):
        if data is None:
            continue
        unknown = sorted(set(data) - set(CLASSES))
        if unknown:
            raise ValueError(f"Pennsylvania PA-40 has no enterable income line {', '.join(unknown)}.")
        p = {k: (_m(data.get(k, "0")) if k in SIGNED else _a(f"line {k}", data.get(k, "0"))) for k in CLASSES}
        if p["1b"] > p["1a"]:
            raise ValueError("Pennsylvania PA-40 line 1b expenses cannot exceed the same person's line 1a compensation.")
        people.append(p)
    l = {}
    for k in CLASSES:
        values = [p[k] for p in people]
        gains = [v for v in values if v > 0]
        l[k] = sum(gains if gains else values, ZERO)
    l["1c"] = l["1a"] - l["1b"]
    l["9"] = sum((max(ZERO, l[k]) for k in ("1c", "2", "3", "4", "5", "6", "7", "8")), ZERO)
    l["10"] = _a("line 10", deductions)
    if l["10"] > l["9"]:
        raise ValueError("Pennsylvania PA-40 line 10 deductions cannot exceed line 9.")
    l["11"] = l["9"] - l["10"]
    l["12"] = _w(l["11"] * RATE)
    for line, value in (("13", withholding), ("14", prior_credit), ("15", estimated_payments), ("16", extension_payment),
                        ("21", sp_forgiveness_credit), ("22", resident_credit), ("23", other_credits),
                        ("25", use_tax), ("27", penalties)):
        l[line] = _a(f"line {line}", value)
    l["18"] = l["14"] + l["15"] + l["16"]
    l["24"] = l["13"] + l["18"] + l["21"] + l["22"] + l["23"]
    due = l["12"] + l["25"] - l["24"]
    l["26"] = max(ZERO, due)
    l["28"] = max(ZERO, due + l["27"])
    l["29"] = max(ZERO, -(due + l["27"]))
    split = dict(allocation or {})
    if set(split) - {str(n) for n in range(30, 37)}:
        raise ValueError("Pennsylvania PA-40 line 29 can be split only across lines 30-36.")
    split = {k: _a(f"line {k}", v) for k, v in split.items()} or ({"30": l["29"]} if l["29"] else {})
    if sum(split.values(), ZERO) != l["29"]:
        raise ValueError("Pennsylvania PA-40 lines 30 through 36 must equal line 29.")
    for n in range(30, 37):
        l[str(n)] = split.get(str(n), ZERO)
    return l
