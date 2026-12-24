"""Schedule PH (Form 1120), U.S. Personal Holding Company (PHC) Tax, used for 2025.

Sources: Schedule PH (Form 1120) (Rev. November 2015), https://www.irs.gov/pub/irs-pdf/f1120sph.pdf
(sha256 17a441d73dfb87a418ee34d18ccd595cc599bc2f49622f18c03a936ce35df075), and its instructions
(Rev. December 2016, "Use with the November 2015 revision"), https://www.irs.gov/pub/irs-pdf/i1120sph.pdf
(sha256 91db691203773a03cdbd453cd672fdda106a433f2a7a3e5a8049b603f5914ff8), both read 2026-12-24 and
not yet in the pinned manifest (KNOWN_ISSUES G-20).

Worksheet for Figuring Ordinary Gross Income, Adjusted Ordinary Gross Income, and the PHC Income Test:
  3 = 1 - 2; 4a-4c are each capped at the gross income they're allocable to ("to the extent of the
  gross income"); 4e = 4a + 4b + 4c + 4d; 5 = 3 - 4e; 6 = Part II line 25 / line 5. Under 60% the
  corporation isn't a PHC.
Part II: 14c = 14a - 14b; 15c = 15a - 15b; 18b = worksheet 4a and 18c = 18a - 18b; 19b = worksheet 4b
  and 19c = 19a - 19b; 25 = lines 14c-24. Rents are excluded (lines 18a-18c left out) when 18c is at
  least 50% of adjusted ordinary gross income and Part VI line 3 plus Part I line 12 is at least the
  excess of the other PHC income (with copyright royalties and line 19c, without 18c and 22) over 10% of
  ordinary gross income. Mineral, oil and gas royalties are excluded when 19c is at least 50% of adjusted
  ordinary gross income, the other PHC income (with copyright royalties and 18c, without 19c) is no more
  than 10% of ordinary gross income, and the section 162 deductions given are at least 15% of adjusted
  ordinary gross income. Line 22 counts only when the other PHC income (section 543(a)(6)(C): without
  lines 18c and 22) is more than 10% of ordinary gross income. Copyright, software and film exclusions
  and line 23 are the caller's reviewed entries (enter 0 for an excluded item).
Part IV: the stock ownership requirement is met when 5 or fewer individuals owned more than 50% in value
  at some time in the last half of the year (section 542(a)(2); the value percentages are entered).
Part V: (f) = (d) + (e); (h) = (f) - (g) when more; line 2 = total of (h) = Part I line 3.
Part VI: 3 = 1 + 2; 5 = 3 + 4 = Part I line 9.
Part I: 4 = 1 + 2 + 3; 8c = 8a - 8b; 10 = 5 through 9; 11 = 4 - 10; 12 = dividends paid after year end,
  no more than line 11 or 20% of Part VI line 1; 13 = 11 - 12. Part III line 26 = 20% of line 13, to
  Form 1120 Schedule J line 8.
Not a PHC (worksheet line 6 under 60%, or the ownership test not met, or an excepted corporation):
  ``is_phc`` False and line 26 is 0; the schedule isn't filed.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
SIXTY = Decimal("0.60")
TEN = Decimal("0.10")
TWENTY = Decimal("0.20")


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Schedule PH {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO and not signed:
        raise ValueError(f"Schedule PH {label} can't be negative.")
    return amount


def _c(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _need(d, keys, label):
    if type(d) is not dict or set(d) != set(keys):
        raise ValueError(f"Schedule PH {label} needs exactly: {', '.join(keys)}.")
    return {k: _amt(f"{label} {k}", d[k]) for k in keys}


def schedule_ph(*, worksheet, part2, part1, part5_rows, part6, owners, excepted, reviewed,
                section162_deductions="0"):
    """worksheet: {"1", "2", "4a", "4b", "4c", "4d", "rents_gross", "royalties_gross", "compensation_gross"}.
    part2: {"14a", "14b", "15a", "15b", "16", "17", "18a", "19a", "20", "21", "22", "23", "24"}.
    part1: {"1", "2", "5", "6", "7", "8a", "8b", "dividends_after_year_end"}. part5_rows: [{"d", "e", "g"}].
    part6: {"1", "2", "4"}. owners: [value percent of each individual], at most 5. excepted: True for a
    corporation the instructions except (tax-exempt, bank, insurance, SBIC, title 11, foreign).
    section162_deductions: for the mineral royalties Test 3."""
    if reviewed is not True:
        raise ValueError("Schedule PH requires an explicitly reviewed input set.")
    if type(excepted) is not bool:
        raise ValueError("Schedule PH excepted must be true or false.")
    w = _need(worksheet, ("1", "2", "4a", "4b", "4c", "4d", "rents_gross", "royalties_gross",
                          "compensation_gross"), "worksheet")
    w["3"] = w["1"] - w["2"]
    for line, gross in (("4a", "rents_gross"), ("4b", "royalties_gross"), ("4c", "compensation_gross")):
        if w[line] > w[gross]:
            raise ValueError(f"Schedule PH worksheet line {line} is entered only to the extent of the gross income it "
                             f"is allocable to ({w[gross]}).")
    w["4e"] = w["4a"] + w["4b"] + w["4c"] + w["4d"]
    w["5"] = w["3"] - w["4e"]
    if w["5"] <= ZERO:
        raise ValueError("Schedule PH worksheet line 5 (adjusted ordinary gross income) must be more than zero "
                         "to figure the PHC income test.")
    p2 = _need(part2, ("14a", "14b", "15a", "15b", "16", "17", "18a", "19a", "20", "21", "22", "23", "24"),
               "Part II")
    p6 = _need(part6, ("1", "2", "4"), "Part VI")
    p6["3"] = p6["1"] + p6["2"]
    p6["5"] = p6["3"] + p6["4"]
    if type(part1) is not dict or set(part1) != {"1", "2", "5", "6", "7", "8a", "8b", "dividends_after_year_end"}:
        raise ValueError("Schedule PH Part I needs exactly: 1, 2, 5, 6, 7, 8a, 8b, dividends_after_year_end.")
    p1 = {k: _amt(f"Part I line {k}", v, signed=(k == "1")) for k, v in part1.items()}
    rows5 = []
    for i, r in enumerate(part5_rows, 1):
        v = _need(r, ("d", "e", "g"), f"Part V row {i}")
        v["f"] = v["d"] + v["e"]
        v["h"] = max(v["f"] - v["g"], ZERO)
        rows5.append(v)
    p5_2 = sum((r["h"] for r in rows5), ZERO)

    out2 = {"14c": p2["14a"] - p2["14b"], "15c": p2["15a"] - p2["15b"]}
    if out2["14c"] < ZERO or out2["15c"] < ZERO:
        raise ValueError("Schedule PH lines 14b and 15b can't be more than lines 14a and 15a.")
    out2["18b"] = w["4a"]
    out2["18c"] = p2["18a"] - w["4a"]
    out2["19b"] = w["4b"]
    out2["19c"] = p2["19a"] - w["4b"]
    if out2["18c"] < ZERO or out2["19c"] < ZERO:
        raise ValueError("Schedule PH lines 18a and 19a must be at least the worksheet lines 4a and 4b.")
    base = out2["14c"] + out2["15c"] + p2["16"] + p2["17"] + p2["20"] + p2["21"] + p2["23"] + p2["24"]

    # Line 12 (needed by the rents Test 2): figured below from line 11; the dividends paid after the
    # year end are capped at 20% of Part VI line 1 first, then at line 11.
    def part1_lines(line3):
        l4 = p1["1"] + p1["2"] + line3
        l8c = p1["8a"] - p1["8b"]
        if l8c < ZERO:
            raise ValueError("Schedule PH line 8b can't be more than line 8a.")
        l10 = p1["5"] + p1["6"] + p1["7"] + l8c + p6["5"]
        l11 = l4 - l10
        l12 = max(min(p1["dividends_after_year_end"], l11, _c(p6["1"] * TWENTY)), ZERO)
        return {"1": p1["1"], "2": p1["2"], "3": line3, "4": l4, "5": p1["5"], "6": p1["6"], "7": p1["7"],
                "8a": p1["8a"], "8b": p1["8b"], "8c": l8c, "9": p6["5"], "10": l10, "11": l11, "12": l12,
                "13": max(l11 - l12, ZERO)}
    l1 = part1_lines(p5_2)
    ten_ogi = _c(w["3"] * TEN)
    rents_excluded = (out2["18c"] >= _c(w["5"] / 2)
                      and p6["3"] + l1["12"] >= max(base + out2["19c"] - ten_ogi, ZERO))
    # Section 543(a)(3)(B) and 543(a)(6)(C) count the adjusted rents and royalties whether or not they are
    # excluded on their own lines.
    royalties_excluded = (out2["19c"] >= _c(w["5"] / 2)
                          and base + out2["18c"] <= ten_ogi
                          and _amt("section 162 deductions", section162_deductions) >= _c(w["5"] * Decimal("0.15")))
    line18c = ZERO if rents_excluded else out2["18c"]
    line19c = ZERO if royalties_excluded else out2["19c"]
    other = base + out2["19c"]  # section 543(a)(6)(C): without lines 18c and 22
    line22 = p2["22"] if other > ten_ogi else ZERO
    out2.update({"16": p2["16"], "17": p2["17"], "20": p2["20"], "21": p2["21"], "22": line22,
                 "23": p2["23"], "24": p2["24"]})
    if rents_excluded:
        out2["18a"] = out2["18b"] = out2["18c"] = ZERO
    else:
        out2["18a"] = p2["18a"]
    if royalties_excluded:
        out2["19a"] = out2["19b"] = out2["19c"] = ZERO
    else:
        out2["19a"] = p2["19a"]
    out2["25"] = base + line18c + line19c + line22
    w["6"] = (out2["25"] / w["5"]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    if not isinstance(owners, list) or len(owners) > 5:
        raise ValueError("Schedule PH Part IV lists at most 5 individuals (section 542(a)(2)).")
    shares = [_amt(f"Part IV owner {i} percent", v) for i, v in enumerate(owners, 1)]
    if any(v > 100 for v in shares) or sum(shares, ZERO) > 100:
        raise ValueError("Schedule PH Part IV percentages can't add up to more than 100.")
    ownership_met = sum(shares, ZERO) > 50
    is_phc = (not excepted) and out2["25"] >= w["5"] * SIXTY and ownership_met
    tax = _c(l1["13"] * TWENTY) if is_phc else ZERO
    return {"worksheet": w, "part1": l1, "part2": out2, "part4_total": sum(shares, ZERO),
            "part5": {"rows": rows5, "2": p5_2}, "part6": p6, "rents_excluded": rents_excluded,
            "royalties_excluded": royalties_excluded, "ownership_requirement_met": ownership_met,
            "is_phc": is_phc, "26": tax, "schedule_j_line8": tax}
