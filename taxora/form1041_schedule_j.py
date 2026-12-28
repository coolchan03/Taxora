"""Form 1041 Schedule J (2025): accumulation distribution workpapers for complex trusts.

Line structure follows the printed 2025 Schedule J (references/federal/irs/2025/f1041sj--2025.pdf,
read-only) and the Schedule J instructions in i1041--2025.pdf (Part II lines 6-17, Part III lines 18-25,
Part IV). Part III lines 26-31 (alternative tax on capital gains, repealed after 1978) are refused.

Form 4970 arithmetic is in taxora.form4970 and requires reviewed historical tax,
credit and AMT results. This module does not determine those historical amounts.
Not built: throwback-year interest, Part II line 9 source selection beyond the
regular-tax path, beneficiary Part IV source amounts beyond the sum check. All inputs are required;
blank is refused, never zeroed. Money is Decimal, rounded to cents only at line 14 and line 25.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_THROWBACK_YEARS = 5


def _amt(label, value) -> Decimal:
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Schedule J input: {label}.", f"Missing Schedule J input: {label}.")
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
        raise refuse('Form 1041', 'n/a', "Regular tax cannot be negative.", "Regular tax cannot be negative.")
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
        raise refuse('Form 1041', 'n/a', "Schedule J needs at least one throwback year.", "Schedule J needs at least one throwback year.")
    if len(years) > MAX_THROWBACK_YEARS:
        raise refuse('Form 1041', 'n/a', "More than 5 throwback years: attach additional Schedule J pages (not built).", "More than 5 throwback years: attach additional Schedule J pages (not built).")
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
        raise refuse('Form 1041', '5', "Accumulation distribution (line 5) is larger than the undistributed "
                         "net income of all listed throwback years; add years or review inputs.", "Accumulation distribution (line 5) is larger than the undistributed "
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
                raise refuse('Form 1041', 'see message', f"Beneficiary shares of line {key} year {i + 1} do not sum to "
                                 f"the Schedule J total.", f"Beneficiary shares of line {key} year {i + 1} do not sum to "
                                 f"the Schedule J total.")
    return result


def schedule_g_line8_amount(schedule_j_result: dict) -> Decimal:
    """Return the reviewed beneficiary Form 4970 amount for Schedule G line 8.

    Schedule J Part III line 25 is the trust's tax on undistributed net income;
    it is not the beneficiary's Form 4970 tax. The 2025 Form 1041 instructions
    direct a trust or estate beneficiary to put Form 4970 line 28 on Schedule G
    line 8. Schedule J Part IV allocates the underlying amounts to the
    beneficiary but does not itself compute that partial tax.
    """
    from taxora.form4970 import SCHEMA
    if not isinstance(schedule_j_result, dict) or schedule_j_result.get("schema") != SCHEMA:
        raise refuse('Form 1041', '8', "Schedule G line 8 requires a reviewed-input Form 4970 result.", "Schedule G line 8 requires a reviewed-input Form 4970 result.")
    if schedule_j_result.get("reviewed_for_filing") is not False:
        raise refuse('Form 1041', 'n/a', "Form 4970 result must remain review-only until approved.", "Form 4970 result must remain review-only until approved.")
    return schedule_j_result["schedule_g_line8_candidate"]
