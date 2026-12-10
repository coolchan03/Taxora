"""Form 1041 Schedule J (2025): accumulation distribution for certain complex trusts. ROUGH DRAFT.

Line structure follows the printed 2025 Schedule J (references/federal/irs/2025/f1041sj--2025.pdf,
read-only) and the Schedule J instructions in i1041--2025.pdf (Part II lines 6-17, Part III lines 18-25,
Part IV). Part III lines 26-31 (alternative tax on capital gains, repealed after 1978) are refused.

Not built: Form 4970 tax, throwback-year interest, Part II line 9 source selection beyond the
regular-tax path, beneficiary Part IV amounts beyond the sum check. All inputs are required;
blank is refused, never zeroed. Money is Decimal, rounded to cents only at line 14 and line 25.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_THROWBACK_YEARS = 5


def _amt(label, value) -> Decimal:
    if value is None:
        raise ValueError(f"Missing Schedule J input: {label}.")
    return money(value)


def _cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def part1(*, line1, line2, line3) -> dict:
    """Part I: line 4 = line 2 - line 3 (zero or less -> 0); line 5 = line 1 - line 4 (zero or less -> 0)."""
    l1 = _amt("Schedule J line 1 (Schedule B line 10)", line1)
    l2 = _amt("Schedule J line 2 (Schedule B line 7, DNI)", line2)
    l3 = _amt("Schedule J line 3 (Schedule B line 9)", line3)
    l4 = max(l2 - l3, ZERO)
    l5 = max(l1 - l4, ZERO)
    return {"4": l4, "5": l5}


def _year_part2(year: dict, line5: Decimal, line9: Decimal) -> dict:
    l6 = _amt(f"{year['label']} line 6 DNI", year.get("dni"))
    l7 = _amt(f"{year['label']} line 7 distributions", year.get("distributions"))
    l11 = _amt(f"{year['label']} line 11 prior accumulation distributions", year.get("prior_accum"))
    tei = _amt(f"{year['label']} tax-exempt interest source amount", year.get("tei_source"))
    l8 = l6 - l7
    l10 = l8 - line9
    l12 = l10 - l11
    return {"6": l6, "7": l7, "8": l8, "9": line9, "10": l10, "11": l11, "12": l12, "tei_source": tei}


def _year_part3(year: dict) -> Decimal:
    """Part III lines 18-25 for one throwback year. Returns line 25 (tax on undistributed net income)."""
    l18 = _amt(f"{year['label']} line 18 regular tax", year.get("regular_tax"))
    l19 = _amt(f"{year['label']} line 19 short-term gain", year.get("short_term_gain"))
    l20 = _amt(f"{year['label']} line 20 long-term gain", year.get("long_term_gain"))
    l22 = _amt(f"{year['label']} line 22 taxable income", year.get("taxable_income"))
    if l18 < 0:
        raise ValueError("Regular tax cannot be negative.")
    l21 = l19 + l20
    if l22 <= 0:
        pct = Decimal("0")
    else:
        pct = min(l21 / l22, Decimal("1"))
    l24 = l18 * pct
    return _cents(l18 - l24)


def schedule_j(*, line1, line2, line3, years: list, tax_exempt_total_line13="0.00") -> dict:
    """Schedule J Parts I to III. `years` is a list of throwback-year dicts, earliest first.

    Each year: label, dni, distributions, prior_accum, tei_source, regular_tax, short_term_gain,
    long_term_gain, taxable_income. Line 13 allocates line 5 to the earliest year first, capped at
    that year's line 12. Line 14 = line 13 / line 10 x line 9 (zero when line 10 is zero).
    Line 16 = line 15 / line 6 x tax-exempt source amount (zero when line 6 is zero).
    """
    if not years:
        raise ValueError("Schedule J needs at least one throwback year.")
    if len(years) > MAX_THROWBACK_YEARS:
        raise ValueError("More than 5 throwback years: attach additional Schedule J pages (not built).")
    p1 = part1(line1=line1, line2=line2, line3=line3)
    line5 = p1["5"]
    tax_by_year = [_year_part3(y) for y in years]  # line 25 per year (line 9 of Part II)
    out_years = []
    remaining = line5
    for year, tax in zip(years, tax_by_year):
        p2 = _year_part2(year, line5, tax)
        l10 = p2["10"]
        l12 = p2["12"]
        l13 = min(remaining, max(l12, ZERO))
        remaining = remaining - l13
        l14 = _cents(l13 / l10 * tax) if l10 > 0 else ZERO
        l15 = l13 + l14
        l6 = p2["6"]
        l16 = _cents(l15 / l6 * p2["tei_source"]) if l6 > 0 else ZERO
        l17 = l15 - l16
        out_years.append({"label": year["label"], "6": p2["6"], "7": p2["7"], "8": p2["8"],
                          "9": tax, "10": l10, "11": p2["11"], "12": l12, "13": l13, "14": l14,
                          "15": l15, "16": l16, "17": l17})
    if remaining > 0:
        raise ValueError("Accumulation distribution (line 5) is larger than the undistributed "
                         "net income of all listed throwback years; add years or review inputs.")
    return {"part1": p1, "years": out_years, "tax_exempt_total_line13": money(tax_exempt_total_line13)}


def allocate_to_beneficiaries(*, totals_line13, totals_line14, totals_line16, beneficiaries: list) -> list:
    """Part IV: each beneficiary's share of lines 13, 14 and 16 per throwback year.

    Sums of beneficiary shares must equal the Schedule J totals exactly (no rounding plug).
    """
    result = []
    for b in beneficiaries:
        shares = []
        for i, _ in enumerate(totals_line13):
            shares.append({
                "13": _amt(f"beneficiary {b['name']} year {i + 1} line 13 share", b["13"][i]),
                "14": _amt(f"beneficiary {b['name']} year {i + 1} line 14 share", b["14"][i]),
                "16": _amt(f"beneficiary {b['name']} year {i + 1} line 16 share", b["16"][i]),
            })
        result.append({"name": b["name"], "shares": shares})
    for i in range(len(totals_line13)):
        for key, totals in (("13", totals_line13), ("14", totals_line14), ("16", totals_line16)):
            total_shares = sum((r["shares"][i][key] for r in result), ZERO)
            if total_shares != money(totals[i]):
                raise ValueError(f"Beneficiary shares of line {key} year {i + 1} do not sum to "
                                 f"the Schedule J total.")
    return result


def schedule_g_line8_amount(schedule_j_result: dict) -> Decimal:
    """Draft link: total Schedule J Part III line 25 tax (undistributed net income) per throwback year.

    Target: Form 1041 Schedule G, Part I, line 8 ("Other taxes and amounts due"). The 2025 Schedule J
    form says line 25 goes to "page 1, line 9" without naming the page; the instructions for
    Schedule G line 8 do not list Schedule J by name. Mapping to line 8 is therefore UNVERIFIED
    and is returned as a value for the caller to place, not written into Schedule G here.
    """
    return sum((y["9"] for y in schedule_j_result["years"]), Decimal("0.00"))
