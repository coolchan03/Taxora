"""Main 2010-2017 individual credits from the pinned IRS Form 1040 instructions and forms.

Sources (all pinned in data/irs-2010-2017-pdf-sha256.json under references/federal/irs/YEAR):
- i1040gi--YEAR.pdf: EIC eligibility, EIC Worksheets A/B, the official EIC Table pages,
  and the Child Tax Credit Worksheet (line 51 for 2010-2013, line 52 for 2014-2017).
- f8812--2010.pdf and f8812--2011.pdf: Form 8812 Additional Child Tax Credit.
- f1040s8--YEAR.pdf (2012-2017): Schedule 8812 Child Tax Credit / Additional Child Tax Credit.
- f8863--YEAR.pdf and i8863--YEAR.pdf: Form 8863 education credits (2010-2011 form layout
  differs from 2012-2017; line numbers are kept year-specific below).

EIC Tables for all eight years are embedded from the PDF text in eic_tables.py with PDF and
table SHA-256 digests. The EIC table columns are single/HOH/QW/MFS (0, 1, 2, 3+ children)
then MFJ (0, 1, 2, 3+ children); the 2010-2017 instructions deny the EIC to married filing
separately, so MFS is refused here.

All amounts are Decimal rounded half up to cents. Whole-dollar EIC Table credits are
returned as exact dollars. Eligibility facts that cannot be inferred from numbers (valid
SSNs, residency, age with no qualifying child, no Form 2555, no disallowance, reviewed
student eligibility) are explicit caller attestations; missing or false facts are refused
or produce zero only where the official worksheet says the credit is zero.

This module is standalone and does not change engine.py. It returns candidate amounts keyed
by each year's printed Form 1040 line numbers:
  2010-2013: child tax credit 51, EIC 64a, additional child tax credit 65,
             refundable American opportunity credit 66, nonrefundable education credits 49;
  2014-2017: child tax credit 52, EIC 66a, additional child tax credit 67,
             refundable American opportunity credit 68, nonrefundable education credits 50.
"""
from __future__ import annotations

from bisect import bisect_right
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP

from .eic_tables import FOOTNOTES, SOURCES as EIC_TABLE_SOURCES, TABLES, validate_tables

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
RATIO = Decimal("0.000001")
YEARS = tuple(range(2010, 2018))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
EIC_ATTESTATIONS = ("filer_valid_ssns", "us_resident_all_year", "not_qualifying_child_of_another",
                    "no_form_2555", "no_disallowance_requiring_8862")

# Printed Form 1040 lines for each year's credits (read from f1040--YEAR.pdf).
FORM_LINES = {
    year: {
        "child_tax_credit": "51" if year <= 2013 else "52",
        "eic": "64a" if year <= 2013 else "66a",
        "additional_child_tax_credit": "65" if year <= 2013 else "67",
        "education_refundable": "66" if year <= 2013 else "68",
        "education_nonrefundable": "49" if year <= 2013 else "50",
        "total_credits": "54" if year <= 2013 else "55",
        "tax_before_credits": "46" if year <= 2013 else "47",
        "agi": "38",
    }
    for year in YEARS
}

# EIC eligibility limits and Worksheet A line 5 AGI thresholds from i1040gi--YEAR.pdf.
# limits[status][children capped at 3] is the maximum AGI and earned income
# (Step 1 and Step 5 say the amount must be less than this number).
# agi_threshold[status] = (no qualifying children, one or more qualifying children)
# for Worksheet A line 5. The status key is only False (not MFJ) and True (MFJ).
EIC_RULES = {
    2010: {"investment_limit": 3100,
           "limits": {False: (13460, 35535, 40363, 43352), True: (18470, 40545, 45373, 48362)},
           "agi_threshold": {False: (7500, 16450), True: (12500, 21500)}},
    2011: {"investment_limit": 3150,
           "limits": {False: (13660, 36052, 40964, 43998), True: (18740, 41132, 46044, 49078)},
           "agi_threshold": {False: (7600, 16700), True: (12700, 21800)}},
    2012: {"investment_limit": 3200,
           "limits": {False: (13980, 36920, 41952, 45060), True: (19190, 42130, 47162, 50270)},
           "agi_threshold": {False: (7800, 17100), True: (13000, 22300)}},
    2013: {"investment_limit": 3300,
           "limits": {False: (14340, 37870, 43038, 46227), True: (19680, 43210, 48378, 51567)},
           "agi_threshold": {False: (8000, 17550), True: (13350, 22900)}},
    2014: {"investment_limit": 3350,
           "limits": {False: (14590, 38511, 43756, 46997), True: (20020, 43941, 49186, 52427)},
           "agi_threshold": {False: (8150, 17850), True: (13550, 23300)}},
    2015: {"investment_limit": 3400,
           "limits": {False: (14820, 39131, 44454, 47747), True: (20330, 44651, 49974, 53267)},
           "agi_threshold": {False: (8250, 18150), True: (13750, 23650)}},
    2016: {"investment_limit": 3400,
           "limits": {False: (14880, 39296, 44648, 47955), True: (20430, 44846, 50198, 53505)},
           "agi_threshold": {False: (8300, 18200), True: (13850, 23750)}},
    2017: {"investment_limit": 3450,
           "limits": {False: (15010, 39617, 45007, 48340), True: (20600, 45207, 50597, 53930)},
           "agi_threshold": {False: (8350, 18350), True: (13950, 23950)}},
}

# Child Tax Credit Worksheet thresholds (line 3) and the 1040 lines for worksheet line 7
# and the main Form 1040 credits included on worksheet line 8. Other line 8 credits
# (Form 5695, 8834, 8910, 8936, Schedule R) are supplied by the caller in line8_credits.
CHILD_TAX_RULES = {
    year: {"threshold": {"mfj": 110000, "single": 75000, "hoh": 75000, "qss": 75000, "mfs": 55000},
           "per_child": 1000,
           "line7_line": FORM_LINES[year]["tax_before_credits"],
           "line8_form_lines": ("47", "48", "49", "50") if year <= 2013 else ("48", "49", "50", "51")}
    for year in YEARS
}

# Additional Child Tax Credit: Form 8812 / Schedule 8812 lines 5-6 use $3,000 and 15% for
# every year 2010-2017; the form's Part II (2010-2011) / Part III (2012-2017) lines 7-12
# apply only to filers with three or more qualifying children.
ACTC_RULES = {year: {"earned_income_floor": 3000, "rate_pct": 15} for year in YEARS}

# Education credit thresholds from Form 8863 and its instructions. AOTC top threshold is
# $180,000 MFJ / $90,000 other; the LLC top threshold rises from $120,000/$60,000 in 2010
# to $132,000/$66,000 in 2017. The phaseout range is $20,000 MFJ / $10,000 other for
# both credits in every year here. Values are (MFJ, single/HOH/QW).
EDUCATION_RULES = {
    2010: {"aotc_top": (180000, 90000), "llc_top": (120000, 60000), "range": (20000, 10000)},
    2011: {"aotc_top": (180000, 90000), "llc_top": (122000, 61000), "range": (20000, 10000)},
    2012: {"aotc_top": (180000, 90000), "llc_top": (124000, 62000), "range": (20000, 10000)},
    2013: {"aotc_top": (180000, 90000), "llc_top": (127000, 63000), "range": (20000, 10000)},
    2014: {"aotc_top": (180000, 90000), "llc_top": (128000, 64000), "range": (20000, 10000)},
    2015: {"aotc_top": (180000, 90000), "llc_top": (130000, 65000), "range": (20000, 10000)},
    2016: {"aotc_top": (180000, 90000), "llc_top": (131000, 65000), "range": (20000, 10000)},
    2017: {"aotc_top": (180000, 90000), "llc_top": (132000, 66000), "range": (20000, 10000)},
}


SOURCE_FILES = {
    2010: {
        "i1040gi--2010.pdf": "10c1c136494d7f1fde008a43bb311f3e35aec7ac4f7608b367ce99762780e5e8",
        "f8863--2010.pdf": "3ac0bff86aaa973ea8c97957de4ff1bec33aa3f4aa9c278703c35557be24d605",
        "i8863--2010.pdf": "4b5601572de331c408deba1a0e0f7676f8700144ba6905d6c5d52ed8726408ec",
        "f8812--2010.pdf": "6ac6326b4c9df12d17c3b06925431b37f2aa5a4a230d478c7ff00266eff306c7",
    },
    2011: {
        "i1040gi--2011.pdf": "74bec7a978f3d9b066ce528c8a45a964148e3bddb1996d16953e5d292aaabb79",
        "f8863--2011.pdf": "cb5c297ebfc21cf824426dac6afe24709b58b8c72b9c7cca7cfe0e7e1289e2f4",
        "i8863--2011.pdf": "defd50de3d739504499131eed0dba8ddc788cf2198bf4d3476107570af094fc3",
        "f8812--2011.pdf": "b455b07017ace21619cf87252a919210a7edfd0f8c3261eaf09369551cb0df75",
    },
    2012: {
        "i1040gi--2012.pdf": "322e00d6267f1a0f179bd4c5a8e66e8602a1c383a23d30ebe93be175a6143924",
        "f8863--2012.pdf": "85daf516773a971c8ed689f53cb32417b77d6e005366688190fca2123e935b8f",
        "i8863--2012.pdf": "7548b94dd36004e6fcab77fa765234ced214646aeacfe560a25978f8ac07b2d4",
        "f1040s8--2012.pdf": "c7f2a496e4d4d50727e8bd04a78cffce7064fb7c387d66f49ab901418a766b64",
    },
    2013: {
        "i1040gi--2013.pdf": "52559914925c1e0604a5686a6bc1c489a829dd50d222823607440062ed6a363a",
        "f8863--2013.pdf": "b6daab7786461a38e2d3059226cf1a0e2762ca918e5d74cd9636d81d968caff4",
        "i8863--2013.pdf": "a69a1bbff785df6f8bebb3fb13e05e10397830e267a186f937371f39ad983391",
        "f1040s8--2013.pdf": "9fe3833dfeeb938b90b885818083e91274e0a76b3f766b63ef516b523ea031c0",
    },
    2014: {
        "i1040gi--2014.pdf": "ff89d2521367bda950299896dc6a62b189bf099b4b3b4ca2ecc68fc8f9334443",
        "f8863--2014.pdf": "0b8f609150cf7bd3dd8b1571b06f477e5fe58fce03ae51e0d09419d037071c02",
        "i8863--2014.pdf": "23a6884ab0ff37036d757ba44d94cea8eacbd17c8d7fe20ebb69a2c73474a30d",
        "f1040s8--2014.pdf": "2418fdfdb6fe133ed6035e174522747b8748d218fe23d9a1eb3fdf9ae3d607da",
    },
    2015: {
        "i1040gi--2015.pdf": "d2f01d7c5f9c217723b068e362450b4c7697c70a245fd8bacc691edb08a72fca",
        "f8863--2015.pdf": "60e5d2b0130a709c86ba225a8f60df661bc0312d4a79d6853eb98a7cfe0dd185",
        "i8863--2015.pdf": "00e56e1c32f6a5aa16b9d2fb0ff9c8fd4b70508f841b1c83852ec9cc0ad91880",
        "f1040s8--2015.pdf": "555f776bfda918c6024c1407a1187d76170c756d1d54fe5d1ebd88ad271be607",
    },
    2016: {
        "i1040gi--2016.pdf": "0b0044d0cd68300ea2ba9ea47770665f31a866bd6dc42143354bc9b82c1d3b73",
        "f8863--2016.pdf": "454e3ee9e3e57315af33cd037e0f5c6229a226d5ea762c273faa34c3cf36cbc7",
        "i8863--2016.pdf": "48335f8bb508cfce73e3288b1bda2301fdca8ada4606ffdfae98f1ec7c6c7c37",
        "f1040s8--2016.pdf": "04f0dba8875197ff661f67319e73e950ca1b28409b44f112cb86a8d689976205",
    },
    2017: {
        "i1040gi--2017.pdf": "cf71d932957ad0495c601a8fc2a60a745ed8169a42a2280a72e5f05ea997d092",
        "f8863--2017.pdf": "a332f3d585bb309256409cce6dce25633e6db8b687e964a6d6499ebaad458617",
        "i8863--2017.pdf": "5ad394e7b02d1e3bd6a7cabd285450e87b226d8173a13579be882db4d10f8b11",
        "f1040s8--2017.pdf": "a366455954f96736adc89b2f2ee68fc3bcd61d949eb5df03be92230fbe499267",
    },
}


class CreditError(ValueError):
    """Refusal for an unsupported or incomplete pre-2018 credit input."""


def _refuse(message):
    return CreditError(message)


def _fmt(value):
    return f"{value.quantize(CENT):.2f}"


def _year(tax_year):
    if type(tax_year) is not int or tax_year not in YEARS:
        raise _refuse(f"Tax year {tax_year!r} is not built; built years: {', '.join(map(str, YEARS))}.")
    return tax_year


def _status(status, *, allow_mfs=True):
    if status not in STATUSES:
        raise _refuse(f"Filing status must be one of {', '.join(STATUSES)}.")
    if status == "mfs" and not allow_mfs:
        raise _refuse("Married filing separately cannot claim this credit under the 2010-2017 instructions.")
    return status


def _amount(value, label, *, signed=False, required=False):
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise _refuse(f"{label} is required.")
        return ZERO
    if isinstance(value, (bool, float)):
        raise _refuse(f"{label} must be an exact amount as text, int or Decimal.")
    try:
        amount = Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        raise _refuse(f"{label} is not an amount.") from None
    if not amount.is_finite():
        raise _refuse(f"{label} is not an amount.")
    if amount < 0 and not signed:
        raise _refuse(f"{label} cannot be negative.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _whole(value, label, *, required=False):
    amount = _amount(value, label, required=required)
    if amount != amount.to_integral_value():
        raise _refuse(f"{label} must be a whole number of dollars.")
    return int(amount)


def _ratio(numerator, denominator):
    if numerator <= 0:
        return Decimal("0.000000")
    if numerator >= denominator:
        return Decimal("1.000000")
    return (Decimal(numerator) / Decimal(denominator)).quantize(RATIO, rounding=ROUND_HALF_UP)


def table_credit(tax_year, value, qualifying_children, filing_status):
    """Whole-dollar credit from the official EIC Table for one year."""
    year = _year(tax_year)
    status = _status(filing_status)
    if type(qualifying_children) is not int or qualifying_children < 0:
        raise _refuse("Qualifying child count must be a whole number of 0 or more.")
    amount = _amount(value, "EIC Table lookup amount", required=True)
    rows = TABLES[year]
    if amount < rows[0][0] or amount >= rows[-1][1]:
        return 0
    lower = [row[0] for row in rows]
    row = rows[bisect_right(lower, int(amount)) - 1]
    if not row[0] <= amount < row[1]:
        raise _refuse("EIC Table lookup failed; the table has a gap.")
    column = (4 if status == "mfj" else 0) + min(qualifying_children, 3)
    if status == "mfs":
        column = min(qualifying_children, 3)
    for row_start, col, cutoff, credit in FOOTNOTES[year]:
        if row_start == row[0] and col == column:
            return 0 if amount >= cutoff else credit
    return row[2 + column]


def earned_income_worksheet_b(*, schedule_se_line3="0", other_line1b="0", schedule_se_4b_and_5a="0",
                              schedule_se_line6_or_13="0", farm_profit_no_se="0",
                              business_profit_no_se="0", statutory_employee_income="0",
                              step5_earned_income="0"):
    """Worksheet B Parts 1-4 total earned income (line 4b) for 2010-2017.

    Line names follow the worksheet's Part 1-4 steps: 1a Schedule SE line 3; 1b any other
    amount the year's Part 1 asks for; 1c Schedule SE line 4b and 5a; 1d add 1a-1c; 1e
    Schedule SE line 6 or line 13; 1f subtract 1e from 1d; 2a + 2b = 2c; 3 statutory
    employee income; 4a Step 5 earned income; 4b total (1f + 2c + 3 + 4a). The caller must
    copy the amounts from that year's pinned worksheet; no thresholds are applied here.
    """
    l = {"1a": _amount(schedule_se_line3, "Worksheet B line 1a", signed=True),
         "1b": _amount(other_line1b, "Worksheet B line 1b", signed=True),
         "1c": _amount(schedule_se_4b_and_5a, "Worksheet B line 1c", signed=True),
         "1e": _amount(schedule_se_line6_or_13, "Worksheet B line 1e", signed=True),
         "2a": _amount(farm_profit_no_se, "Worksheet B line 2a", signed=True),
         "2b": _amount(business_profit_no_se, "Worksheet B line 2b", signed=True),
         "3": _amount(statutory_employee_income, "Worksheet B line 3", signed=True),
         "4a": _amount(step5_earned_income, "Worksheet B line 4a", signed=True)}
    l["1d"] = l["1a"] + l["1b"] + l["1c"]
    l["1f"] = l["1d"] - l["1e"]
    l["2c"] = l["2a"] + l["2b"]
    l["4b"] = l["1f"] + l["2c"] + l["3"] + l["4a"]
    return l


def earned_income_credit(*, tax_year, filing_status, qualifying_children, earned_income, agi,
                         investment_income="0", attestations=None, worksheet="A",
                         age_25_to_64=None):
    """Form 1040 EIC line for 2010-2017, using the official table and Worksheet A logic.

    Pass the Worksheet B line 4b amount as ``earned_income`` when ``worksheet="B"``.
    ``qualifying_children`` counts qualifying children with valid SSNs (0-3+).
    Attestations must be a dict with every key in EIC_ATTESTATIONS set to True.
    """
    year = _year(tax_year)
    status = _status(filing_status, allow_mfs=False)
    if worksheet not in ("A", "B"):
        raise _refuse("EIC worksheet must be A or B.")
    if type(qualifying_children) is not int or qualifying_children < 0:
        raise _refuse("Qualifying child count must be a whole number of 0 or more.")
    if type(attestations) is not dict or set(attestations) != set(EIC_ATTESTATIONS):
        raise _refuse("Every EIC eligibility attestation is required: " + ", ".join(EIC_ATTESTATIONS) + ".")
    for key in EIC_ATTESTATIONS:
        if attestations[key] is not True:
            raise _refuse(f"EIC eligibility not met: {key}.")
    if qualifying_children == 0 and age_25_to_64 is not True:
        raise _refuse(f"With no qualifying children, confirm the filer (or spouse) was at least 25 and under 65 at the end of {year}.")
    earned = _amount(earned_income, "EIC earned income", signed=True)
    agi_v = _amount(agi, "Form 1040 line 38 adjusted gross income", signed=True)
    invest = _amount(investment_income, "EIC investment income")
    rules = EIC_RULES[year]
    mfj = status == "mfj"
    kids = min(qualifying_children, 3)
    limit = Decimal(rules["limits"][mfj][kids])
    threshold = Decimal(rules["agi_threshold"][mfj][0 if qualifying_children == 0 else 1])
    lines = {"1": earned, "3": agi_v}
    trace = {"year": year, "worksheet": f"EIC Worksheet {worksheet}", "limit": limit,
             "agi_threshold": threshold, "investment_limit": rules["investment_limit"],
             "table_pages": EIC_TABLE_SOURCES[year]["pages"],
             "table_sha256": EIC_TABLE_SOURCES[year]["table_sha256"]}

    def done(credit, reason=None):
        return {"tax_year": year, "filing_status": status, "qualifying_children": qualifying_children,
                "worksheet": f"EIC Worksheet {worksheet}", "lines": {k: _fmt(v) for k, v in lines.items()},
                "credit": credit, "line_candidates": {FORM_LINES[year]["eic"]: credit},
                "no_credit_reason": reason, "trace": trace}

    if invest > Decimal(rules["investment_limit"]):
        return done(ZERO, f"Investment income is more than ${rules['investment_limit']:,} (Step 2).")
    if agi_v >= limit:
        return done(ZERO, f"Adjusted gross income is not less than ${limit:,} (Step 1).")
    if earned >= limit:
        return done(ZERO, f"Earned income is not less than ${limit:,} (Step 5).")
    if earned <= 0:
        return done(ZERO, "Earned income is zero or less.")
    first = table_credit(year, earned, qualifying_children, status)
    lines["2"] = Decimal(first)
    if first == 0:
        return done(ZERO, "Line 2 EIC Table credit is zero.")
    if agi_v == earned:
        lines["6"] = lines["2"]
        return done(lines["6"])
    if agi_v < threshold:
        lines["6"] = lines["2"]
        return done(lines["6"])
    second = table_credit(year, agi_v, qualifying_children, status)
    lines["5"] = Decimal(second)
    lines["6"] = min(lines["2"], lines["5"])
    return done(lines["6"], None if lines["6"] else "Line 5 EIC Table credit is zero.")


def child_tax_credit(*, tax_year, filing_status, agi, qualifying_children,
                     tax_before_credits, line8_credits="0"):
    """Child Tax Credit Worksheet for 2010-2017.

    ``tax_before_credits`` is the amount from the year's Form 1040 line 46 (2010-2013) or
    line 47 (2014-2017). ``line8_credits`` is the reviewed total the worksheet's line 8
    asks for (the listed Form 1040 credit lines plus any Form 5695/8834/8910/8936 or
    Schedule R line 22 amounts). Returns the worksheet lines, the credit for that year's
    Form 1040 child tax credit line, and the unused tentative credit for Form 8812 or
    Schedule 8812 line 3.
    """
    year = _year(tax_year)
    status = _status(filing_status)
    if type(qualifying_children) is not int or qualifying_children < 0:
        raise _refuse("Qualifying child count must be a whole number of 0 or more.")
    agi_v = _amount(agi, "Adjusted gross income", required=True, signed=True)
    tax = _amount(tax_before_credits, f"Form 1040 line {FORM_LINES[year]['tax_before_credits']} tax before credits", required=True)
    other = _amount(line8_credits, "Child tax credit worksheet line 8 credits")
    rules = CHILD_TAX_RULES[year]
    threshold = Decimal(rules["threshold"][status])
    line1 = _amount(Decimal(qualifying_children) * Decimal(rules["per_child"]), "Child tax credit line 1")
    lines = {"1": line1, "2": agi_v, "3": threshold}
    # Part 1: phaseout; worksheet line 4 rounds the excess up to the next $1,000.
    if line1 == ZERO or agi_v <= threshold:
        lines.update({"4": ZERO, "5": ZERO, "6": line1})
    else:
        excess = agi_v - threshold
        steps = (excess / Decimal(1000)).to_integral_value(rounding=ROUND_CEILING)
        line4 = steps * Decimal(1000)
        line5 = (line4 * Decimal("0.05")).quantize(CENT, rounding=ROUND_HALF_UP)
        line6 = max(ZERO, line1 - line5)
        lines.update({"4": line4, "5": line5, "6": line6})
    # Part 2: limit by tax after the credits listed on worksheet line 8.
    lines["7"] = tax
    lines["8"] = other
    lines["9"] = max(ZERO, tax - other)
    lines["10"] = min(lines["6"], lines["9"])
    credit = lines["10"]
    return {"tax_year": year, "filing_status": status, "qualifying_children": qualifying_children,
            "lines": {k: _fmt(v) for k, v in lines.items()}, "credit": credit,
            "tentative_max": lines["6"], "unused_credit": max(ZERO, lines["6"] - credit),
            "line_candidates": {FORM_LINES[year]["child_tax_credit"]: credit},
            "worksheet_lines": {"line7_source": FORM_LINES[year]["tax_before_credits"],
                                "line8_form_lines": CHILD_TAX_RULES[year]["line8_form_lines"]}}


def additional_child_tax_credit(*, tax_year, filing_status, qualifying_children,
                                unused_child_tax_credit, earned_income,
                                social_security_medicare_withheld="0",
                                se_tax_and_other_line8="0",
                                eic_and_excess_ss_line10="0", form_2555=False):
    """Form 8812 (2010-2011) or Schedule 8812 (2012-2017) line 13 Additional Child Tax Credit.

    ``unused_child_tax_credit`` is line 1 minus line 2 of Form 8812/Schedule 8812 (that is,
    Child Tax Credit Worksheet line 6 less the child tax credit allowed). For filers with
    three or more qualifying children, lines 7-11 use the amounts entered on line 7
    (social security and Medicare withheld), line 8 (self-employment tax and other listed
    taxes), and line 10 (EIC plus excess social security/RRTA); pass the reviewed totals.
    """
    year = _year(tax_year)
    status = _status(filing_status)
    if type(qualifying_children) is not int or qualifying_children < 0:
        raise _refuse("Qualifying child count must be a whole number of 0 or more.")
    unused = _amount(unused_child_tax_credit, "Unused child tax credit", required=True)
    earned = _amount(earned_income, "Additional child tax credit earned income", required=True, signed=True)
    if form_2555:
        return {"tax_year": year, "filing_status": status, "qualifying_children": qualifying_children,
                "credit": ZERO, "line_candidates": {FORM_LINES[year]["additional_child_tax_credit"]: ZERO},
                "lines": {}, "no_credit_reason": "Form 2555 or 2555-EZ filers cannot claim the additional child tax credit."}
    rules = ACTC_RULES[year]
    floor = Decimal(rules["earned_income_floor"])
    lines = {"3": max(ZERO, unused)}
    if lines["3"] <= 0 or qualifying_children < 1:
        lines["13"] = ZERO
        return {"tax_year": year, "filing_status": status, "qualifying_children": qualifying_children,
                "credit": ZERO, "line_candidates": {FORM_LINES[year]["additional_child_tax_credit"]: ZERO},
                "lines": {k: _fmt(v) for k, v in lines.items()},
                "no_credit_reason": "No unused child tax credit." if qualifying_children else "No qualifying child for the child tax credit."}
    lines["4a"] = earned
    lines["5"] = max(ZERO, earned - floor)
    lines["6"] = (lines["5"] * Decimal(rules["rate_pct"]) / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
    if qualifying_children >= 3 and lines["6"] < lines["3"]:
        lines["7"] = _amount(social_security_medicare_withheld, "Form 8812 line 7 social security and Medicare withheld")
        lines["8"] = _amount(se_tax_and_other_line8, "Form 8812 line 8 self-employment and other taxes")
        lines["9"] = lines["7"] + lines["8"]
        lines["10"] = _amount(eic_and_excess_ss_line10, "Form 8812 line 10 EIC and excess social security")
        lines["11"] = max(ZERO, lines["9"] - lines["10"])
        lines["12"] = max(lines["6"], lines["11"])
        lines["13"] = min(lines["3"], lines["12"])
    else:
        lines["13"] = min(lines["3"], lines["6"])
    credit = lines["13"]
    return {"tax_year": year, "filing_status": status, "qualifying_children": qualifying_children,
            "credit": credit, "lines": {k: _fmt(v) for k, v in lines.items()},
            "line_candidates": {FORM_LINES[year]["additional_child_tax_credit"]: credit},
            "form": "Form 8812" if year <= 2011 else "Schedule 8812 (Form 1040)"}


def education_credits(*, tax_year, filing_status, magi, students=(), lifetime_learning_expenses="0",
                      tax_before_credits, other_credits="0", refundable_aotc=True,
                      lifetime_learning_eligible=False, claimed_as_dependent=False,
                      nonresident_alien=False):
    """Form 8863 American opportunity and lifetime learning credits for 2010-2017.

    ``students`` is a sequence of mappings, one per American opportunity credit student,
    each with ``qualified_expenses`` (adjusted qualified expenses paid in the year, before
    the $4,000 cap) and ``eligible: True`` as the reviewed eligibility/4-year-rule
    attestation. ``lifetime_learning_expenses`` is the total adjusted qualified expenses for
    all lifetime learning students (before the $10,000 cap) and needs
    ``lifetime_learning_eligible=True`` when more than zero.

    ``tax_before_credits`` is the year's Form 1040 line 46 (2010-2013) or line 47
    (2014-2017); ``other_credits`` is the reviewed sum of the other credits that reduce the
    tax before these credits on the year's Form 8863 Credit Limit Worksheet. The
    nonrefundable education credit is limited by the remaining tax. The refundable
    American opportunity credit is 40% of the phased American opportunity credit; pass
    ``refundable_aotc=False`` when the under-age-24 support test bars the refundable part.
    Returns year-specific Form 8863 lines and Form 1040 line candidates.
    """
    year = _year(tax_year)
    status = _status(filing_status, allow_mfs=False)
    if claimed_as_dependent:
        raise _refuse("A filer claimed as a dependent on another return cannot claim education credits here.")
    if nonresident_alien:
        raise _refuse("A nonresident alien cannot claim education credits unless treated as a resident; review Pub. 970.")
    if type(refundable_aotc) is not bool:
        raise _refuse("refundable_aotc must be true or false.")
    magi_v = _amount(magi, "Modified adjusted gross income", required=True, signed=True)
    tax = _amount(tax_before_credits, f"Form 1040 line {FORM_LINES[year]['tax_before_credits']} tax before credits", required=True)
    other = _amount(other_credits, "Education credit limit worksheet other credits")
    if type(students) not in (list, tuple):
        raise _refuse("students must be a list of reviewed student mappings.")
    total_aotc = ZERO
    for i, student in enumerate(students, 1):
        if type(student) is not dict or "qualified_expenses" not in student:
            raise _refuse(f"Education student {i} needs qualified_expenses and eligible=True.")
        if student.get("eligible") is not True:
            raise _refuse(f"Education student {i} needs eligible=True after reviewing the American opportunity credit rules.")
        expenses = _amount(student["qualified_expenses"], f"Education student {i} qualified expenses", required=True)
        capped = min(expenses, Decimal("4000"))
        if capped <= Decimal("2000"):
            total_aotc += capped
        else:
            total_aotc += Decimal("2000") + ((capped - Decimal("2000")) * Decimal("0.25")).quantize(CENT, rounding=ROUND_HALF_UP)
    total_aotc = total_aotc.quantize(CENT, rounding=ROUND_HALF_UP)
    llc_expenses = _amount(lifetime_learning_expenses, "Lifetime learning qualified expenses")
    if llc_expenses > 0 and lifetime_learning_eligible is not True:
        raise _refuse("Lifetime learning expenses need lifetime_learning_eligible=True after reviewing the student and qualified expenses rules.")
    rules = EDUCATION_RULES[year]
    idx = 0 if status == "mfj" else 1
    aotc_top = Decimal(rules["aotc_top"][idx])
    aotc_range = Decimal(rules["range"][idx])
    aotc_ratio = _ratio(aotc_top - magi_v, aotc_range)
    aotc_phased = (total_aotc * aotc_ratio).quantize(CENT, rounding=ROUND_HALF_UP)
    refundable = ((aotc_phased * Decimal("0.40")).quantize(CENT, rounding=ROUND_HALF_UP)
                  if refundable_aotc else ZERO)
    nonrefundable_aotc = aotc_phased - refundable
    llc_tentative = (min(llc_expenses, Decimal("10000")) * Decimal("0.20")).quantize(CENT, rounding=ROUND_HALF_UP)
    llc_top = Decimal(rules["llc_top"][idx])
    llc_ratio = _ratio(llc_top - magi_v, aotc_range)
    llc_phased = (llc_tentative * llc_ratio).quantize(CENT, rounding=ROUND_HALF_UP)
    remaining_tax = max(ZERO, tax - other)
    if year <= 2011:
        # 2010-2011 Credit Limit Worksheet limits the lifetime learning credit first, then
        # the nonrefundable American opportunity credit.
        llc_allowed = min(llc_phased, remaining_tax)
        aotc_allowed = min(nonrefundable_aotc, max(ZERO, remaining_tax - llc_allowed))
        nonrefundable_total = llc_allowed + aotc_allowed
        lines = {"2": total_aotc, "6": llc_tentative, "13": aotc_phased, "14": refundable,
                 "15": nonrefundable_aotc, "22": llc_phased, "23": nonrefundable_total}
    else:
        nonrefundable_total = min(nonrefundable_aotc + llc_phased, remaining_tax)
        lines = {"1": total_aotc, "7": aotc_phased, "8": refundable, "9": nonrefundable_aotc,
                 "12": llc_tentative, "18": llc_phased, "19": nonrefundable_total}
    return {"tax_year": year, "filing_status": status,
            "lines": {k: _fmt(v) for k, v in lines.items()},
            "aotc_tentative": total_aotc, "aotc_ratio": aotc_ratio, "aotc_phased": aotc_phased,
            "refundable_aotc": refundable, "nonrefundable_aotc": nonrefundable_aotc,
            "llc_tentative": llc_tentative, "llc_ratio": llc_ratio, "llc_phased": llc_phased,
            "nonrefundable_education": nonrefundable_total,
            "line_candidates": {FORM_LINES[year]["education_refundable"]: refundable,
                                FORM_LINES[year]["education_nonrefundable"]: nonrefundable_total},
            "source_note": ("Form 8863 2010-2011 layout" if year <= 2011 else "Form 8863 2012-2017 layout")}


def verify_sources(require_files=False):
    """Validate the embedded EIC tables and source pins, and optionally the reference PDF bytes."""
    import hashlib
    import json
    from pathlib import Path

    validate_tables()
    root = Path(__file__).resolve().parents[3]
    manifest = json.loads((root / "data" / "irs-2010-2017-pdf-sha256.json").read_text(encoding="utf-8"))
    pins = {item["file"]: item["sha256"] for item in manifest["files"]}
    for year in YEARS:
        for name, expected in SOURCE_FILES[year].items():
            if pins.get(name) != expected:
                raise CreditError(f"Pinned source hash mismatch for {name}.")
            if require_files:
                path = root / "references" / "federal" / "irs" / str(year) / name
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                    raise CreditError(f"Reference PDF hash mismatch for {name}.")
        if pins.get(f"i1040gi--{year}.pdf") != EIC_TABLE_SOURCES[year]["pdf_sha256"]:
            raise CreditError(f"EIC table source hash mismatch for {year}.")
    return True


__all__ = ["CreditError", "YEARS", "STATUSES", "EIC_ATTESTATIONS", "FORM_LINES", "EIC_RULES",
           "CHILD_TAX_RULES", "ACTC_RULES", "EDUCATION_RULES", "table_credit",
           "earned_income_worksheet_b", "earned_income_credit", "child_tax_credit",
           "additional_child_tax_credit", "education_credits", "SOURCE_FILES", "verify_sources"]
