"""Form 8962 (2025), Premium Tax Credit: Part I (lines 1-8b), Part II (annual line 11 or monthly lines 12-23, then lines
24-26) and Part III repayment (lines 27-29).

Sources (pinned): f8962--2025.pdf (data/irs-2025-pdf-sha256.json) and i8962 (Instructions for Form 8962 (2025),
data/irs-v1-sources-sha256.json): Tables 1-1, 1-2 and 1-3 (federal poverty line by family size and region), Worksheet 2
and line 5 rule, Table 2 (taxora/ptc_table_2025.py, generated from the instructions), Table 5 (repayment limitation).
  line 3 = 2a + 2b; line 4 = federal poverty line (48 states and DC: 15,060 for one person and 5,380 more per person;
    Alaska 18,810 and 6,730; Hawaii 17,310 and 6,190); line 5 = floor(100 x line 3 / line 4), or 401 when line 3 is more than
    4.0 x line 4; line 7 = Table 2 (0.0000 below 150, 0.0850 at 400 or more); line 8a = line 3 x line 7 rounded to a whole
    dollar; line 8b = line 8a / 12 rounded to a whole dollar (half up).
  Annual: (d) = (b) - (c), not below zero; (e) = smaller of (a) and (d). Monthly: the same each month with (c) = line 8b.
  Line 24 = total of (e); line 25 = total of (f); line 26 = line 24 - line 25 if line 24 is greater; otherwise line 27 =
    line 25 - line 24, line 28 = Table 5 (line 5 under 200: 375 single / 750 other; 200 to under 300: 975 / 1,950; 300 to
    under 400: 1,625 / 3,250; 400 or more: no limit), line 29 = smaller of 27 and 28.
Household income below 100% of the poverty line: the PTC needs the instructions' conditions (entered flag). If they aren't
met and advance payments were made, lines 7-8 are skipped, the PTC is zero and the advance payments are repaid subject to
Table 5.
Refused (ValueError): married filing separately without the exception flag; negative household income; family size below 1;
policy allocation (Part IV) or the alternative marriage calculation (Part V); an individual not lawfully present or the
self-employed health insurance deduction on the repayment limit (Pub. 974 computations); annual calculation chosen without
the flag that allows it; an amount that isn't zero or more; an unreviewed input set.
Not built: Part IV, Part V, Pub. 974 repayment special cases, Worksheets 1-1 and 1-2 (modified AGI is entered on lines 2a, 2b).

tax_year=2026: f8962--2026.pdf is the pinned final 2026 face. It prints lines 1-27 only; lines 28 and
29 are reserved for future use, so there is NO Table 5 repayment limitation for 2026: line 27 (the
full excess advance payment of PTC) goes to Schedule 2 (Form 1040), line 1a, and line 26 (net PTC)
goes to Schedule 3 (Form 1040), line 9. The 2026 Instructions for Form 8962 (i8962--2026.pdf) are
not posted; the 2025 applicable figure table (taxora/ptc_table_2025.py) and 2025 federal poverty
lines are used as PROVISIONAL placeholders and every 2026 result is marked provisional_2026
(key f8962), never filing-ready. CHANGE WHEN FINAL 2026 SOURCES POST.
"""
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal

from taxora.money import money
from taxora.ptc_table_2025 import APPLICABLE_FIGURE
from .diagnostics import refuse

ZERO = Decimal("0.00")
ONE = Decimal("1")
FPL = {"48": (Decimal(15060), Decimal(5380)), "AK": (Decimal(18810), Decimal(6730)),
       "HI": (Decimal(17310), Decimal(6190))}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
REPAY = ((200, Decimal(375), Decimal(750)), (300, Decimal(975), Decimal(1950)), (400, Decimal(1625), Decimal(3250)))
CHANGE_LATER_2026 = (
    "PROVISIONAL 2026: f8962--2026.pdf face removes the line 28/29 repayment limitation; the 2025 "
    "Form 8962 applicable figure table and 2025 federal poverty lines were used because i8962--2026.pdf "
    "is not posted. CHANGE WHEN FINAL 2026 SOURCES POST. Result is not filing-ready."
)


def _year(tax_year):
    if tax_year not in (2025, 2026):
        raise refuse('Form 8962', 'n/a', "Form 8962 is built for 2025 and 2026.", "Use tax year 2025 or 2026.")
    return tax_year


def _provisional(result, tax_year):
    if tax_year != 2026:
        return result
    from taxora import provisional_2026
    if "f8962" in provisional_2026.CHANGE_LATER:
        return provisional_2026.mark(result, "f8962")
    out = dict(result)
    out.update(unverified=provisional_2026.PROVISIONAL_LABEL + " " + CHANGE_LATER_2026,
               provisional_2026=True, provisional_sources=["f8962"], rules_tax_year=2025,
               change_later=[CHANGE_LATER_2026], can_file=False, can_efile=False)
    return out


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8962', 'n/a', f"Form 8962 {label} cannot be negative.", f"Form 8962 {label} cannot be negative.")
    return m


def poverty_line(family_size, region, tax_year=2025):
    _year(tax_year)
    if region not in FPL:
        raise refuse('Form 8962', 'n/a', "Form 8962 region must be '48' (48 states and DC), 'AK' or 'HI'.", "Form 8962 region must be '48' (48 states and DC), 'AK' or 'HI'.")
    if isinstance(family_size, bool) or not isinstance(family_size, int) or family_size < 1:
        raise refuse('Form 8962', 'n/a', "Form 8962 family size must be a whole number of at least 1.", "Form 8962 family size must be a whole number of at least 1.")
    base, extra = FPL[region]  # 2025 lines; provisional placeholders for 2026
    return base + extra * (family_size - 1)


def line5_percent(household_income, fpl):
    if household_income > fpl * 4:
        return 401
    return int((household_income * 100 / fpl).to_integral_value(rounding=ROUND_FLOOR))


def applicable_figure(line5, tax_year=2025):
    _year(tax_year)
    if line5 < 150:
        return Decimal("0.0000")
    if line5 >= 400:
        return Decimal("0.0850")
    # 2025 Table 2; provisional placeholder for 2026 until i8962--2026 is posted.
    return Decimal(APPLICABLE_FIGURE[line5])


def repayment_limit(line5, single, tax_year=2025):
    _year(tax_year)
    if tax_year == 2026:
        # f8962--2026 lines 28 and 29 are reserved for future use: no repayment cap.
        return None
    if line5 >= 400:
        return None
    for upper, s, o in REPAY:
        if line5 < upper:
            return s if single else o
    return None


def _rnd(x):
    return x.quantize(ONE, rounding=ROUND_HALF_UP)


def ptc(*, filing_status, mfs_exception, family_size, region, modified_agi, dependents_modified_agi, calculation,
        annual=None, months=None, annual_allowed=None, below_100_conditions_met=None,
        part_iv_allocation=False, alternative_marriage=False, not_lawfully_present_aptc=False,
        self_employed_health_deduction=False, reviewed, tax_year=2025):
    """calculation: 'annual' with annual={"a","b","f"} (needs annual_allowed=True) or 'monthly' with months = 12 dicts
    {"a","b","f"} (premiums, SLCSP premium, advance payments).

    tax_year=2026 uses the pinned f8962--2026 face with the 2025 Table 2/FPL as a PROVISIONAL
    placeholder (key f8962); lines 28-29 are reserved, so excess advance PTC is not capped.
    """
    tax_year = _year(tax_year)
    if reviewed is not True:
        raise refuse('Form 8962', 'n/a', "Form 8962 requires an explicitly reviewed input set.", "Form 8962 requires an explicitly reviewed input set.")
    if part_iv_allocation or alternative_marriage:
        raise refuse('Form 8962', 'n/a', "Form 8962 Part IV allocations and the Part V alternative marriage calculation are not built.", "Form 8962 Part IV allocations and the Part V alternative marriage calculation are not built.")
    if not_lawfully_present_aptc or self_employed_health_deduction:
        raise refuse('Form 8962', '28', "Form 8962 line 28 for an individual not lawfully present or with the self-employed health "
                         "insurance deduction needs the Pub. 974 computation, which isn't built.", "Form 8962 line 28 for an individual not lawfully present or with the self-employed health "
                         "insurance deduction needs the Pub. 974 computation, which isn't built.")
    if filing_status == "mfs" and mfs_exception is not True:
        raise refuse('Form 8962', 'n/a', "Form 8962: married filing separately can't take the PTC unless an exception applies "
                         "(box A).", "Form 8962: married filing separately can't take the PTC unless an exception applies "
                         "(box A).")
    line3 = _a("line 2a", modified_agi) + _a("line 2b", dependents_modified_agi)
    fpl = poverty_line(family_size, region, tax_year)
    line5 = line5_percent(line3, fpl)
    if calculation == "annual":
        if annual_allowed is not True:
            raise refuse('Form 8962', '10', "Form 8962 line 10: the annual calculation is allowed only when the instructions' "
                             "conditions are met (annual_allowed=True).", "Form 8962 line 10: the annual calculation is allowed only when the instructions' "
                             "conditions are met (annual_allowed=True).")
        rows = [annual]
    elif calculation == "monthly":
        if not months or len(months) != 12:
            raise refuse('Form 8962', '12', "Form 8962 monthly calculation needs 12 months (lines 12-23).", "Form 8962 monthly calculation needs 12 months (lines 12-23).")
        rows = months
    else:
        raise refuse('Form 8962', 'n/a', "Form 8962 calculation must be 'annual' or 'monthly'.", "Form 8962 calculation must be 'annual' or 'monthly'.")
    aptc_total = sum((_a("advance payment of PTC", r["f"]) for r in rows), ZERO)
    result = {"line3": line3, "line4": fpl, "line5": line5}
    if tax_year == 2026:
        result.update(tax_year=2026, applicable_figure_tax_year=2025, fpl_tax_year=2025)
    single = filing_status == "single"
    if tax_year == 2026 and line5 >= 401:
        # f8962--2026.pdf line 6: if line 5 is 401%, the taxpayer is not eligible to take
        # the PTC. Any advance payment of the PTC is reported as excess advance PTC.
        result.update(line24=ZERO, line25=aptc_total, line26=ZERO)
        return _repay(result, ZERO, aptc_total, line5, single, tax_year)
    if line5 < 100:
        if below_100_conditions_met is not True:
            total_ptc = ZERO
            result.update(line24=total_ptc, line25=aptc_total, line26=ZERO)
            return _repay(result, total_ptc, aptc_total, line5, single, tax_year)
    line7 = applicable_figure(line5, tax_year)
    line8a = _rnd(line3 * line7)
    line8b = _rnd(line8a / 12)
    total_ptc = ZERO
    out_rows = []
    for r in rows:
        a, b, f = _a("enrollment premium", r["a"]), _a("SLCSP premium", r["b"]), _a("advance payment", r["f"])
        c = line8a if calculation == "annual" else line8b
        d = max(ZERO, b - c)
        e = min(a, d)
        out_rows.append({"c": c, "d": d, "e": e, "f": f})
        total_ptc += e
    result.update(line7=line7, line8a=line8a, line8b=line8b, rows=out_rows, line24=total_ptc, line25=aptc_total)
    return _repay(result, total_ptc, aptc_total, line5, single, tax_year)


def _repay(result, total_ptc, aptc_total, line5, single, tax_year=2025):
    if tax_year == 2026:
        # f8962--2026 lines 28 and 29 are reserved for future use: line 27 is the full
        # excess advance payment (Schedule 2 line 1a), with no Table 5 cap.
        if total_ptc > aptc_total:
            net, excess = total_ptc - aptc_total, ZERO
            result.update(line26=net, line27=excess)
        elif total_ptc == aptc_total:
            net = excess = ZERO
            result.update(line26=ZERO, line27=ZERO)
        else:
            net, excess = ZERO, aptc_total - total_ptc
            result.update(line26=ZERO, line27=excess)
        result.update(schedule3_line9=net, schedule2_line1a=excess)
        return _provisional(result, 2026)
    if total_ptc > aptc_total:
        result["line26"] = total_ptc - aptc_total
        result["line29"] = ZERO
    elif total_ptc == aptc_total:
        result["line26"] = ZERO
        result["line29"] = ZERO
    else:
        result["line26"] = ZERO
        l27 = aptc_total - total_ptc
        limit = repayment_limit(line5, single)
        result["line27"] = l27
        result["line28"] = limit
        result["line29"] = l27 if limit is None else min(l27, limit)
    return result
