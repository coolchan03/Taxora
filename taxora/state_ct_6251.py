"""Connecticut 2025 Form CT-6251, alternative minimum tax return for individuals, Parts 1 and 2 and Schedule A.

Source (pinned in data/ct-2025-sources-sha256.json): ct-6251_1225.pdf (Rev. 12/25, the form and its instructions).
  Part 1: 3 = 1 + 2; 5 = 3 - 4; 6 = $137,000 joint or qualifying surviving spouse, $88,100 single or head of household,
  $68,500 separate; 7 = $1,252,700 joint, $626,350 otherwise; 8 = 5 - 7, not below zero; 9 = 25% of 8;
  10 = 6 - 9, not below zero; 11 = 5 - 10 (zero stops at line 23 = 0); 12 = federal Form 6251 line 7 when lines 2 and
  4 are zero, Part 2 line 52 when federal Part III was completed, otherwise 26% of line 11 up to $239,100 ($119,550
  separate), or 28% less $4,782 ($2,391); 14 = 12 - 13; 15 = 19% of 14; 16 = 5.5% of 5; 17 = the smaller of 15 and
  16; 18 = 1.0000 for residents (four decimals); 19 = 17 x 18; 21 = 19 - 20, not below zero; 23 = 21 - 22.
  Part 2: the federal Form 6251 Part III lines with the Connecticut line 24, the 15% / 20% / 25% steps and the
  thresholds on the form ($96,700 / $48,350 / $64,750 and $533,400 / $300,000 / $600,050 / $566,700); 52 = the
  smaller of 50 and 51.
  Schedule A: 56 = 55 / 53 to four decimals; 58 = 56 x 57; 60 = the smaller of 58 and 59; 61 = the columns' total.
Readings: whole dollars; line 18 limited to 0-1; line 47 to 49 use the form's order (skip when line 26 is zero).
Refused: unreviewed input; the under-24 exemption, a federal Form 2555 return (its worksheet is not built);
  Schedule A for a nonresident; an unknown status or line.
Entered, not computed: lines 1, 2, 4, 13, 20 and the federal Form 6251 lines that Part 2 copies; the line 18 Connecticut
  source amount; Schedule A lines 53, 55 and 59. Forms CT-1040 (line 9) and CT-1040NR/PY (line 13)
  compute it when given as amt_schedule.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ct_1040 import STATUSES

_P = "Connecticut CT-6251"
JOINT = ("mfj", "widowed")
EXEMPTION = {"mfj": 137000, "widowed": 137000, "single": 88100, "hoh": 88100, "mfs": 68500}
PHASE = {"mfj": 1252700, "widowed": 1252700, "single": 626350, "hoh": 626350, "mfs": 626350}
ZERO_RATE = {"mfj": 96700, "widowed": 96700, "single": 48350, "mfs": 48350, "hoh": 64750}
FIFTEEN = {"single": 533400, "mfs": 300000, "mfj": 600050, "widowed": 600050, "hoh": 566700}


def _four(top, bottom):
    return (top / bottom).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _tmt(amount, separate):
    top, cut = (Decimal(119550), Decimal(2391)) if separate else (Decimal(239100), Decimal(4782))
    if amount <= top:
        return whole(amount * Decimal("0.26"))
    return whole(amount * Decimal("0.28") - cut)


def part2(*, filing_status, line24, f13, f14, f15, f20, f27):
    """Lines 24-52; f13 ... f27 are the federal Form 6251 lines with the Connecticut bond gain modification."""
    require_state_package("CT")
    l = {"24": line24, "25": f13, "26": f14, "27": f15, "32": f20, "39": f27}
    sep = filing_status == "mfs"
    l["28"] = min(l["24"], l["27"])
    l["29"] = l["24"] - l["28"]
    l["30"] = _tmt(l["29"], sep)
    l["31"] = Decimal(ZERO_RATE[filing_status])
    l["33"] = max(l["31"] - l["32"], ZERO)
    l["34"] = min(l["24"], l["25"])
    l["35"] = min(l["33"], l["34"])
    l["36"] = l["34"] - l["35"]
    l["37"] = Decimal(FIFTEEN[filing_status])
    l["38"] = l["33"]
    l["40"] = l["38"] + l["39"]
    l["41"] = max(l["37"] - l["40"], ZERO)
    l["42"] = min(l["36"], l["41"])
    l["43"] = whole(l["42"] * Decimal("0.15"))
    l["44"] = l["35"] + l["42"]
    l["46"] = l["49"] = ZERO
    if l["44"] != l["24"]:
        l["45"] = l["34"] - l["44"]
        l["46"] = whole(l["45"] * Decimal("0.20"))
        if l["26"]:
            l["47"] = l["29"] + l["44"] + l["45"]
            l["48"] = l["24"] - l["47"]
            l["49"] = whole(l["48"] * Decimal("0.25"))
    l["50"] = l["30"] + l["43"] + l["46"] + l["49"]
    l["51"] = _tmt(l["24"], sep)
    l["52"] = min(l["50"], l["51"])
    return l


def compute_ct6251(*, filing_status, residency="resident", lines=None, federal_line7="0", federal_part3=None,
                   ct_source_amount=None, schedule_a=None, under_24=False, form_2555=False, reviewed=False):
    """lines: 1, 2, 4, 13, 20. federal_part3: federal Form 6251 lines 13, 14, 15, 20, 27 (when its Part III was
    completed). ct_source_amount: the Connecticut-source part of line 5 (nonresidents and part-year residents).
    schedule_a: {"53": amount, "columns": [(line 55, line 59), ...]}."""
    require_state_package("CT")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if filing_status not in STATUSES:
        raise ValueError(f"{_P}: filing status must be one of {STATUSES}.")
    if residency not in ("resident", "nonresident", "part_year"):
        raise ValueError(f"{_P}: residency must be resident, nonresident or part_year.")
    if under_24 or form_2555:
        raise ValueError(f"{_P}: the under-24 exemption and the Form 2555 worksheet are not built.")
    given = dict(lines or {})
    extra = set(given) - {"1", "2", "4", "13", "20"}
    if extra:
        raise ValueError(f"{_P}: unknown lines {sorted(extra)}.")
    l = {}
    for k in ("1", "2", "4", "13", "20"):
        v = given.get(k)
        v = "0" if v in (None, "") else str(v)
        l[k] = signed(v) if k == "1" else nonneg(_P, f"line {k}", v)
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"], l["7"] = Decimal(EXEMPTION[filing_status]), Decimal(PHASE[filing_status])
    l["8"] = max(l["5"] - l["7"], ZERO)
    l["9"] = whole(l["8"] * Decimal("0.25"))
    l["10"] = max(l["6"] - l["9"], ZERO)
    l["11"] = max(l["5"] - l["10"], ZERO)
    if l["11"] == 0:
        for k in ("12", "14", "15", "16", "17", "19", "21", "22", "23"):
            l[k] = ZERO
        return l
    if not l["2"] and not l["4"]:
        l["12"] = nonneg(_P, "federal Form 6251 line 7", str(federal_line7))
    elif federal_part3:
        f = dict(federal_part3)
        if set(f) != {"13", "14", "15", "20", "27"}:
            raise ValueError(f"{_P} Part 2 needs federal Form 6251 lines 13, 14, 15, 20 and 27.")
        p2 = part2(filing_status=filing_status, line24=l["11"],
                   **{f"f{k}": nonneg(_P, f"federal Form 6251 line {k}", str(v)) for k, v in f.items()})
        l.update(p2)
        l["12"] = p2["52"]
    else:
        l["12"] = _tmt(l["11"], filing_status == "mfs")
    l["14"] = l["12"] - l["13"]
    l["15"] = whole(l["14"] * Decimal("0.19"))
    l["16"] = whole(l["5"] * Decimal("0.055"))
    l["17"] = min(l["15"], l["16"])
    if residency == "resident":
        l["18"] = Decimal("1.0000")
    else:
        src = signed(str(ct_source_amount if ct_source_amount is not None else "0"))
        l["18"] = min(max(_four(src, l["5"]), ZERO), Decimal(1)) if l["5"] > 0 else ZERO
    l["19"] = whole(l["17"] * l["18"])
    l["21"] = max(l["19"] - l["20"], ZERO)
    l["22"] = ZERO
    if schedule_a:
        if residency == "nonresident":
            raise ValueError(f"{_P}: Schedule A is for residents and part-year residents.")
        a = dict(schedule_a)
        l["53"] = signed(str(a.get("53", "0")))
        for i, (c55, c59) in enumerate(a.get("columns", ()), 1):
            l[f"55_{i}"] = nonneg(_P, f"Schedule A line 55 column {i}", str(c55))
            l[f"56_{i}"] = min(_four(l[f"55_{i}"], l["53"]), Decimal(1)) if l["53"] > 0 else ZERO
            l[f"57_{i}"] = l["21"]
            l[f"58_{i}"] = whole(l[f"56_{i}"] * l[f"57_{i}"])
            l[f"59_{i}"] = nonneg(_P, f"Schedule A line 59 column {i}", str(c59))
            l[f"60_{i}"] = min(l[f"58_{i}"], l[f"59_{i}"])
            l["22"] += l[f"60_{i}"]
        l["61"] = l["22"]
    l["23"] = max(l["21"] - l["22"], ZERO)
    return l
