"""District of Columbia 2025 Schedule HSR, DC Health Care Shared Responsibility (D-40 line 25), with Worksheets
A-1, A-2, B-1, B-2, C-1 and C-2.

Source (pinned in data/dc-2025-sources-sha256.json): the 2025 D-40 booklet (2025_D40_Book_082026_v1.pdf), Schedule HSR
pages 1-2 (revised 12/2025), the worksheets and their instructions, read 2026-12-24 from the rendered pages:
  Part I: everyone covered every month gives zero. Part II: zero when someone else can claim you (2), federal AGI
    is below the D-40 filing threshold for your status (3: $15,000 single and married filing separately, $22,500 head
    of household, $30,000 joint, separate on the same return and qualifying widow(er)), or federal AGI is $34,743 or
    less (4).
  A-1 (no exemption and no partial-year coverage for anyone): $795 per member 18 or older plus $397.50 per member
    under 18, at most $2,385. A-2 (otherwise): for each month, 1a = members marked (at most 5), 2 = members 18 or
    older marked, 3 = half the members under 18 marked, 5 = (2 + 3) x $795, at most $2,385; 7 = the sum / 12.
  B-1: 4 = 2.5% of (D-40 line 4 less the filing threshold). B-2 (with A-2): each month with a 1a count, the larger
    of that month's A-2 line 5 and B-1 line 4; 14 = the sum / 12.
  C-1 (with A-1): the average bronze premium for the family size ($4,494, $8,987, $13,481, $17,975, $22,468 for five
    or more). C-2 (with A-2): the sum of the 1a counts x $375.
  Part IV: 15 = the larger of 13 and 14; 17 = the smaller of 15 and 16, to D-40 line 25.
A member is marked for a month without minimum essential coverage or a coverage exemption (the caller decides
exemptions; the Part III codes are recorded, not checked). Whole dollars, 50 cents up, on each line.
Refused: an unreviewed input, a month outside 1-12, a family with no members.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "DC Schedule HSR"
ZERO = Decimal("0")
THRESHOLD = {"single": 15000, "mfs": 15000, "dependent": 15000, "hoh": 22500, "mfj": 30000, "mfs-same": 30000,
             "widowed": 30000}
BRONZE = (4494, 8987, 13481, 17975, 22468)
CAP = Decimal(2385)


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def compute_hsr(*, filing_status, federal_agi, members, claimed_as_dependent=False, reviewed=False):
    require_state_package("DC")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if filing_status not in THRESHOLD:
        raise ValueError(f"{_P}: unknown filing status {filing_status}.")
    if not isinstance(members, (list, tuple)) or not members:
        raise ValueError(f"{_P} takes the members of your shared responsibility family.")
    rows = []
    for n, m in enumerate(members, 1):
        m = dict(m)
        boxes = {f"m{x}" for x in range(1, 13)}
        if set(m) - {"adult", "months_without_coverage"} - boxes:
            raise ValueError(f"{_P} member {n}: give adult (18 or older on 12/31/2025) and months_without_coverage "
                             "(or m1 to m12).")
        months = sorted(set(int(x) for x in (m.get("months_without_coverage") or ()))
                        | {x for x in range(1, 13) if m.get(f"m{x}") is True})
        if any(not 1 <= x <= 12 for x in months):
            raise ValueError(f"{_P} member {n}: months are 1 to 12.")
        rows.append((m.get("adult") is True, months))
    agi = Decimal(str(federal_agi).replace(",", ""))
    out = {"part1_all_covered": not any(months for _, months in rows)}
    threshold = Decimal(THRESHOLD[filing_status])
    out["2"], out["3"], out["4"] = bool(claimed_as_dependent), agi < threshold, agi <= 34743
    if out["part1_all_covered"] or out["2"] or out["3"] or out["4"]:
        out["17"] = ZERO
        return out
    b1 = {"1": _whole(agi), "2": threshold}
    b1["3"] = max(ZERO, b1["1"] - b1["2"])
    b1["4"] = _whole(b1["3"] * Decimal("0.025"))
    out["b1"] = b1
    if all(len(months) == 12 for _, months in rows):
        adults = sum(1 for adult, _ in rows if adult)
        kids = len(rows) - adults
        a1 = {"1": _whole(Decimal(795) * adults), "2": _whole(Decimal("397.50") * kids)}
        a1["3"] = a1["1"] + a1["2"]
        a1["4"] = CAP
        a1["5"] = min(a1["3"], a1["4"])
        out["a1"] = a1
        out["13"], out["14"] = a1["5"], b1["4"]
        out["c1"] = {"1": len(rows), "2": Decimal(BRONZE[min(len(rows), 5) - 1])}
        out["16"] = out["c1"]["2"]
    else:
        a2 = {"1a": [], "2": [], "3": [], "4": [], "5": []}
        b2 = []
        for month in range(1, 13):
            marked = [adult for adult, months in rows if month in months]
            count = min(len(marked), 5)
            adults = sum(1 for adult in marked if adult)
            half = Decimal(len(marked) - adults) / 2
            line4 = adults + half
            line5 = min(_whole(line4 * 795), CAP)
            for key, value in (("1a", count), ("2", adults), ("3", half), ("4", line4), ("5", line5)):
                a2[key].append(value)
            b2.append(max(line5, b1["4"]) if count else ZERO)
        a2["1b"] = sum(a2["1a"])
        a2["6"] = sum(a2["5"], ZERO)
        a2["7"] = _whole(a2["6"] / 12)
        out["a2"] = a2
        out["b2"] = {"c": b2, "13": sum(b2, ZERO), "14": _whole(sum(b2, ZERO) / 12)}
        out["13"], out["14"] = a2["7"], out["b2"]["14"]
        out["c2"] = {"1": a2["1b"], "2": Decimal(375) * a2["1b"]}
        out["16"] = out["c2"]["2"]
    out["15"] = max(out["13"], out["14"])
    out["17"] = min(out["15"], out["16"])
    return out
