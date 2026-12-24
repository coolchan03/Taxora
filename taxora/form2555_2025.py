"""Form 2555 (2025) Parts IV and VI-IX: foreign earned income, the housing exclusion, the foreign
earned income exclusion and the housing deduction, plus the Form 1040 Foreign Earned Income Tax
Worksheet (line 16).

Sources (irs.gov/pub/irs-prior, read 2026-12-24; pinned in data/irs-2025-pdf-sha256.json):
  f2555--2025.pdf (sha256 979a90f0...54fad6a): lines 19-26 (line 24 = 19 through 21d, 22g and 23;
    line 26 = 24 - 25), 27-36 (line 32 = $56.99 x line 31, or $20,800 for 365 days; line 35 =
    line 34 / line 27, at least three places, at most 1.000; line 36 = 33 x 35, at most line 34),
    37-42 ($130,000 x line 39; line 42 the smaller of 40 and 41), 43-45 (onto Schedule 1 line
    8d), 46-50 (Part IX only when line 33 > line 36 and line 27 > line 43; onto Schedule 1 line
    24j).
  i2555--2025.pdf (sha256 69408819...b759bde3f): the Limit on Housing Expenses Worksheet (line
    29b: $39,000 for 365 days outside the Notice 2025-16 table, otherwise days x the daily limit,
    $106.85 for unlisted places; one worksheet per location, days not over line 31); self-employed
    only: skip lines 34 and 35, line 36 zero; the Housing Deduction Carryover Worksheet (line 49).
  i1040gi--2025.pdf (sha256 482e9c48...0468364a, already pinned): Foreign Earned Income Tax
    Worksheet lines 1-6 (line 3 = line 15 + (2a - 2b); line 4 the tax on line 3; line 5 the tax on
    line 2c by the Tax Table or Tax Computation Worksheet; line 6 = line 4 - line 5).
Readings: amounts are figured to the cent, half up; lines 35 and 39 are rounded to three places
  (the form allows "at least three"); the instructions' 276-day example shows 29,491, the cents
  result 29,490.60 rounded to whole dollars.
Entered, not computed: qualification (tax home, bona fide residence or physical presence; see
  substantial_presence_test for the residency rules), the qualifying days, the Notice 2025-16 daily
  or full-year limit for a listed location, the employer-provided amount (line 34), line 44 (the
  deductions definitely related to the excluded income, Pub. 54), the 2024 carryover figures.
The capital gain excess (QDCGT line 4 over Form 1040 line 15) reduces worksheet line 3, then line 2,
  on the second Qualified Dividends and Capital Gain Tax Worksheet (i1040 footnote modifications 1-2).
The Schedule D Tax Worksheet route is taxora.schedule_d_tax_worksheet with feitw_form1040_line15
  (modifications 1-3; with unrecaptured section 1250 gain and an excess, refused).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_regular_tax import ordinary_tax, preferential_tax

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
DAYS_IN_YEAR = 365
MAX_EXCLUSION = Decimal("130000.00")
BASE_DAILY, BASE_FULL = Decimal("56.99"), Decimal("20800.00")
LIMIT_DAILY, LIMIT_FULL = Decimal("106.85"), Decimal("39000.00")

PART4 = ("19", "20a", "20b", "21a", "21b", "21c", "21d", "22a", "22b", "22c", "22d", "22e", "22f",
         "23", "25")


def _amt(label, v):
    try:
        d = Decimal(str(v if v not in (None, "") else "0").replace(",", ""))
    except Exception:
        raise ValueError(f"Form 2555 {label}: enter an amount.") from None
    if not d.is_finite() or d < 0:
        raise ValueError(f"Form 2555 {label}: enter an amount of zero or more.")
    return d.quantize(CENT, ROUND_HALF_UP)


def _days(label, v):
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= DAYS_IN_YEAR:
        raise ValueError(f"Form 2555 {label}: enter whole days from 0 to {DAYS_IN_YEAR}.")
    return v


def _r3(x):
    return Decimal(x).quantize(Decimal("0.001"), ROUND_HALF_UP)


def housing_limit(locations):
    """Limit on Housing Expenses Worksheet, one row per location:
    {"days": n, "daily_limit": Notice 2025-16 daily amount (blank: 106.85),
     "full_year_limit": the full-year amount (used only when days are 365)}."""
    total, rows = ZERO, []
    for i, loc in enumerate(locations, 1):
        days = _days(f"location {i} days", loc.get("days"))
        if days == DAYS_IN_YEAR:
            full = loc.get("full_year_limit")
            limit = _amt(f"location {i} full-year limit", full) if full not in (None, "") else LIMIT_FULL
        else:
            daily = loc.get("daily_limit")
            rate = _amt(f"location {i} daily limit", daily) if daily not in (None, "") else LIMIT_DAILY
            limit = (rate * days).quantize(CENT, ROUND_HALF_UP)
        rows.append({"days": days, "limit": limit})
        total += limit
    return total, rows


def form2555(*, income, qualifying_days, housing_expenses=None, housing_locations=None,
             employer_provided=None, self_employed_only=False, claim_exclusion=True,
             line44="0", carryover_2024=None, reviewed=False):
    """income: Part IV lines 19-23 and 25 by line number. qualifying_days: line 31 / line 38.
    housing_expenses: line 28 (blank: no Part VI). housing_locations: rows for line 29b (blank: one
    unlisted location for the qualifying days). employer_provided: line 34. carryover_2024:
    {"line46": ..., "line48": ...} from the 2024 Form 2555."""
    if reviewed is not True:
        raise ValueError("Form 2555: the qualification facts and entries must be reviewed.")
    extra = set(income) - set(PART4)
    if extra:
        raise ValueError(f"Form 2555 Part IV has unknown lines: {sorted(extra)}.")
    out = {k: _amt(f"line {k}", income.get(k)) for k in PART4}
    out["22g"] = sum((out[k] for k in ("22a", "22b", "22c", "22d", "22e", "22f")), ZERO)
    out["24"] = sum((out[k] for k in ("19", "20a", "20b", "21a", "21b", "21c", "21d", "22g", "23")), ZERO)
    if out["25"] > out["24"]:
        raise ValueError("Form 2555 line 25 can't be more than line 24.")
    out["26"] = out["27"] = out["24"] - out["25"]
    days = _days("line 31 (qualifying days)", qualifying_days)
    if days == 0:
        raise ValueError("Form 2555 needs a qualifying period in 2025.")
    out["36"] = ZERO
    out["33"] = ZERO
    if housing_expenses not in (None, ""):
        out["28"] = _amt("line 28", housing_expenses)
        locs = housing_locations or [{"days": days}]
        if sum(loc.get("days", 0) for loc in locs if isinstance(loc.get("days"), int)) > days:
            raise ValueError("Form 2555: the housing worksheets' days can't add up to more than line 31.")
        out["29b"], out["29b_worksheets"] = housing_limit(locs)
        out["30"] = min(out["28"], out["29b"])
        out["31"] = days
        out["32"] = BASE_FULL if days == DAYS_IN_YEAR else (BASE_DAILY * days).quantize(CENT, ROUND_HALF_UP)
        out["33"] = max(out["30"] - out["32"], ZERO)
        if out["33"] > 0 and not self_employed_only:
            out["34"] = _amt("line 34", employer_provided)
            if out["27"] <= 0:
                raise ValueError("Form 2555 line 35 divides by line 27, which is zero.")
            out["35"] = min(_r3(out["34"] / out["27"]), Decimal("1.000"))
            out["36"] = min((out["33"] * out["35"]).quantize(CENT, ROUND_HALF_UP), out["34"])
    out["42"] = ZERO
    if claim_exclusion:
        out["37"] = MAX_EXCLUSION
        out["38"] = days
        out["39"] = Decimal("1.000") if days == DAYS_IN_YEAR else _r3(Decimal(days) / DAYS_IN_YEAR)
        out["40"] = (out["37"] * out["39"]).quantize(CENT, ROUND_HALF_UP)
        out["41"] = out["27"] - out["36"]
        out["42"] = min(out["40"], out["41"])
    out["43"] = out["36"] + out["42"]
    out["44"] = _amt("line 44", line44)
    if out["44"] > out["43"]:
        raise ValueError("Form 2555 line 44 can't be more than line 43.")
    out["45"] = out["43"] - out["44"]
    out["50"] = ZERO
    if out["33"] > out["36"] and out["27"] > out["43"]:
        out["46"] = out["33"] - out["36"]
        out["47"] = out["27"] - out["43"]
        out["48"] = min(out["46"], out["47"])
        out["49"] = ZERO
        if carryover_2024:
            w1 = _amt("2024 line 46", carryover_2024.get("line46"))
            w2 = _amt("2024 line 48", carryover_2024.get("line48"))
            w3 = max(w1 - w2, ZERO)
            if w3 > 0:
                out["49"] = min(w3, out["47"] - out["48"])
        out["50"] = out["48"] + out["49"]
        out["carryover_to_2026"] = max(out["46"] - out["47"], ZERO)
    out["schedule1_line8d"] = -out["45"]
    out["schedule1_line24j"] = out["50"]
    return out


def _tax(amount_cents, status, qdiv=0, netcg=0):
    if qdiv or netcg:
        return preferential_tax(amount_cents, qdiv, netcg, status)
    return ordinary_tax(amount_cents, status)


def foreign_earned_income_tax(*, line15, form2555_results, filing_status, related_disallowed="0",
                              qualified_dividends="0", net_capital_gain="0", line4_tax=None):
    """Foreign Earned Income Tax Worksheet, Form 1040 line 16. Amounts in dollars; the tax
    figures come from taxora.individual_regular_tax (cents). line4_tax: a function of line 3 in cents
    returning (tax cents, worksheet) for the Schedule D Tax Worksheet route, which makes its own
    capital gain excess changes (taxora.schedule_d_tax_worksheet)."""
    l1 = _amt("worksheet line 1", line15)
    l2a = sum((r["45"] + r["50"] for r in form2555_results), ZERO)
    l2b = _amt("worksheet line 2b", related_disallowed)
    l2c = max(l2a - l2b, ZERO)
    if l1 == 0:
        # "If Form 1040 line 15 is zero, don't complete this worksheet"; 2c is still kept for the
        # Form 6251 worksheet.
        return {"1": ZERO, "2a": l2a, "2b": l2b, "2c": l2c, "3": l2c, "6": ZERO, "skipped": True,
                "qualified_worksheet": None}
    l3 = l1 + l2c
    c = lambda d: int((d * 100).to_integral_value(ROUND_HALF_UP))
    qd, cg = c(_amt("qualified dividends", qualified_dividends)), c(_amt("net capital gain", net_capital_gain))
    # Qualified Dividends and Capital Gain Tax Worksheet line 4 is line 2 (qualified dividends) +
    # line 3 (net capital gain); more than Form 1040 line 15 is a capital gain excess. The second
    # worksheet reduces line 3 by the excess (not below zero), then line 2 by what is left
    # (i1040 2025 footnote, modifications 1 and 2; 3 and 4 are for the Schedule D Tax Worksheet).
    if line4_tax is not None:
        due, sheet = line4_tax(c(l3))
        excess = 0
    else:
        excess = max(qd + cg - c(l1), 0)
        if excess:
            cut = min(cg, excess)
            cg, qd = cg - cut, max(qd - (excess - cut), 0)
        due, sheet = _tax(c(l3), filing_status, qd, cg)
    l5, _ = ordinary_tax(c(l2c), filing_status)
    l6 = max(due - l5, 0)
    cents_ = lambda n: (Decimal(n) / 100).quantize(CENT)
    return {"1": l1, "2a": l2a, "2b": l2b, "2c": l2c, "3": l3, "4": cents_(due), "5": cents_(l5),
            "6": cents_(l6), "capital_gain_excess": cents_(excess),
            "qualified_worksheet": sheet if (qd or cg) and line4_tax is None else None,
            "schedule_d_tax_worksheet": sheet if line4_tax is not None else None}
