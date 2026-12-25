"""Reviewed-input arithmetic for the 2025 Form 4970 partial accumulation tax.

Taxable-income values and historical tax/credit/AMT results must be supplied
from reviewed prior-year return workpapers. This module computes Form 4970's
arithmetic only; it does not reconstruct historical returns or decide filing
eligibility. Source: references/federal/irs/2025/f4970--2025.pdf, SHA-256
ca60bf19f34733d0e9e899c2c04e60f87f6fbe3f0415293ab203de9f1044de65.

tax_year=2026: f4970--2026.pdf (sha256 6a4d285a95e8...); line 13 covers 2021-2025, the other lines are the same.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
SCHEMA = "taxora/reviewed-form4970/2025/1"
YEARS = (2020, 2021, 2022, 2023, 2024)
YEARS_BY_TAX_YEAR = {2025: YEARS, 2026: (2021, 2022, 2023, 2024, 2025)}
TAX_FIELDS = {"tax_with_distribution", "tax_without_distribution", "credit_adjustment", "amt_adjustment", "reviewed"}


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 4970', 'n/a', f"Missing Form 4970 input: {label}.", f"Missing Form 4970 input: {label}.")
    amount = money(value)
    if not signed and amount < 0:
        raise refuse('Form 4970', 'n/a', f"Form 4970 {label} cannot be negative.", f"Form 4970 {label} cannot be negative.")
    return amount


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(*, distribution, pre_age21_exclusion, trust_tax, tax_exempt_interest,
              throwback_distributions, taxable_income_by_year, reviewed_tax_by_year,
              reviewed, tax_year=2025):
    """Calculate Form 4970 lines 1-28 from explicit, reviewed source amounts.

    Three middle taxable-income years (after removing the highest and lowest
    of 2020-2024) require reviewed tax with and without the recomputed amount,
    the associated credit adjustment, and AMT adjustment. No historical tax
    tables or credit/AMT returns are approximated here.
    """
    if type(tax_year) is not int or tax_year not in YEARS_BY_TAX_YEAR:
        raise refuse('Form 4970', 'n/a', "Form 4970 is built for 2025 and 2026.", "Form 4970 is built for 2025 and 2026.")
    years, schema = YEARS_BY_TAX_YEAR[tax_year], SCHEMA.replace("2025", str(tax_year))
    if reviewed is not True:
        raise refuse('Form 4970', 'n/a', "Form 4970 requires an explicitly reviewed input set.", "Form 4970 requires an explicitly reviewed input set.")
    l1 = _amt("line 1 accumulation distribution", distribution)
    l2 = _amt("line 2 pre-age-21 exclusion", pre_age21_exclusion)
    l4 = _amt("line 4 trust tax", trust_tax)
    l6 = _amt("line 6 tax-exempt interest", tax_exempt_interest)
    if l2 > l1:
        raise refuse('Form 4970', '2', "Form 4970 line 2 cannot exceed line 1.", "Form 4970 line 2 cannot exceed line 1.")
    l3 = l1 - l2
    l5 = l3 + l4
    l7 = l5 - l6
    if l6 > l5:
        raise refuse('Form 4970', '6', "Form 4970 line 6 cannot exceed line 5.", "Form 4970 line 6 cannot exceed line 5.")

    if not isinstance(throwback_distributions, list) or not throwback_distributions:
        raise refuse('Form 4970', 'n/a', "Form 4970 requires the Schedule J Part IV throwback-year distribution amounts.", "Form 4970 requires the Schedule J Part IV throwback-year distribution amounts.")
    distributions = [_amt(f"throwback distribution {i + 1}", x) for i, x in enumerate(throwback_distributions)]
    l8 = len(distributions)
    if l3 == 0 or l7 == 0:
        lines = {"1":l1,"2":l2,"3":l3,"4":l4,"5":l5,"6":l6,"7":l7,"8":l8,
                 "9":ZERO,"10":ZERO,"11":0,"12":ZERO,"14":[],"15":[],"16":[],"17":[],"18":[],
                 "19":[],"20":[],"21":[],"22":[],"23":[],"24":ZERO,"25":ZERO,"26":ZERO,"27":l4,"28":ZERO}
        return {"schema":schema,"tax_year":tax_year,"lines":lines,"schedule_g_line8_candidate":ZERO,"reviewed_for_filing":False}

    l9 = _round(l3 / l8)
    l10 = _round(l9 * Decimal("0.25"))
    l11 = sum(1 for amount in distributions if amount >= l10)
    if l11 == 0:
        raise refuse('Form 4970', '11', "Form 4970 line 11 is zero; tax cannot be averaged across throwback years.", "Form 4970 line 11 is zero; tax cannot be averaged across throwback years.")
    l12 = _round(l7 / l11)

    if not isinstance(taxable_income_by_year, dict) or set(taxable_income_by_year) != {str(y) for y in years}:
        raise refuse('Form 4970', 'n/a', "Form 4970 requires taxable income for each of " f"{years[0]} through {years[-1]}.", "Form 4970 requires taxable income for each of " f"{years[0]} through {years[-1]}.")
    income = {y:_amt(f"line 13 taxable income {y}", taxable_income_by_year[str(y)]) for y in years}
    ranked = sorted(years, key=lambda y:(income[y], y))
    selected = ranked[1:4]
    if len({income[y] for y in (ranked[0], ranked[-1])}) != 2:
        raise refuse('Form 4970', 'n/a', "Tied highest or lowest prior-year incomes require manual Form 4970 review.", "Tied highest or lowest prior-year incomes require manual Form 4970 review.")
    if not isinstance(reviewed_tax_by_year, dict) or set(reviewed_tax_by_year) != {str(y) for y in selected}:
        raise refuse('Form 4970', '13', "Reviewed historical tax inputs must match the three middle line 13 years.", "Reviewed historical tax inputs must match the three middle line 13 years.")

    l14, l15, l16, l17, l18, l19, l20, l21, l22, l23 = ([] for _ in range(10))
    for year in selected:
        record = reviewed_tax_by_year[str(year)]
        if not isinstance(record, dict) or set(record) != TAX_FIELDS or record["reviewed"] is not True:
            raise refuse('Form 4970', 'n/a', f"Form 4970 historical tax inputs for {year} are not fully reviewed.", f"Form 4970 historical tax inputs for {year} are not fully reviewed.")
        base = income[year]
        recomputed = _amt(f"{year} tax on line 16 income", record["tax_with_distribution"])
        base_tax = _amt(f"{year} tax on line 14 income", record["tax_without_distribution"])
        credit = _amt(f"{year} line 20 credit adjustment", record["credit_adjustment"])
        amt = _amt(f"{year} line 22 AMT adjustment", record["amt_adjustment"], signed=True)
        delta = recomputed - base_tax
        if delta < 0:
            raise refuse('Form 4970', 'n/a', f"Form 4970 recomputed income tax is below the tax on prior income for {year}.", f"Form 4970 recomputed income tax is below the tax on prior income for {year}.")
        after_credit = delta - credit
        total = after_credit + amt
        l14.append(base);l15.append(l12);l16.append(base+l12);l17.append(recomputed);l18.append(base_tax)
        l19.append(delta);l20.append(credit);l21.append(after_credit);l22.append(amt);l23.append(total)
    l24 = sum(l23, ZERO)
    l25 = _round(l24 / Decimal("3"))
    l26 = _round(l25 * l11)
    l28 = max(l26 - l4, ZERO)
    lines = {"1":l1,"2":l2,"3":l3,"4":l4,"5":l5,"6":l6,"7":l7,"8":l8,"9":l9,"10":l10,
             "11":l11,"12":l12,"13":{str(y):income[y] for y in years},"14":l14,"15":l15,"16":l16,
             "17":l17,"18":l18,"19":l19,"20":l20,"21":l21,"22":l22,"23":l23,"24":l24,
             "25":l25,"26":l26,"27":l4,"28":l28}
    return {"schema":schema,"tax_year":tax_year,"lines":lines,"schedule_g_line8_candidate":l28,"reviewed_for_filing":False}
