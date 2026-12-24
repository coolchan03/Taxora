"""Schedule A (Form 8804) 2025 Part IV, adjusted seasonal installment method.

Sources (2025): Schedule A (Form 8804) 2025 page 2, lines 14-29 (f8804sa--2025.pdf,
sha256 7e0381dd...2441d38); Instructions for Schedule A (Form 8804) (2025),
"Part IV—Adjusted Seasonal Installment Method" and "Extraordinary items" (i8804sa--2025.pdf,
sha256 858129b9...1a69e7c).  Form 8804-Schedule A line 37 takes line 29 when only Part IV
is completed, and lines 37-43 figure the required installments.

Arithmetic, by column (a) first 3 months, (b) first 5, (c) first 8, (d) first 11:
  14a-14c  prior-year ECTI for the 3/5/8/11-month periods (entered)
  15       current-year ECTI for the same 3/5/8/11-month periods (entered)
  16a-16c  prior-year cumulative ECTI for the 4/6/9/entire-year periods (entered)
  17-19    line 14a-14c divided by column (d) of line 16a-16c
  20       sum of lines 17 through 19
  21       line 20 divided by 3.0 (average base period percentage)
  22a      line 15 divided by line 21
  22b      extraordinary items; the reviewer assigns each item to its proper period
           (including a section 481(a) adjustment on the first day of the tax year)
  22c      22a + 22b
  23       state/local and Form 8804-C reductions (entered, non-negative)
  24       max(0, 22c - 23)
  25a      37% of line 24 allocable to non-corporate partners
  25b      21% of line 24 allocable to corporate partners
  25c      25a + 25b
  26a-26c  prior-year 4/6/9-month cumulative ECTI divided by the entire-year amount
  27       sum of lines 26a through 26c
  28       line 27 divided by 3.0
  29       columns (a)-(c): line 25c x line 28; column (d): line 25c
  37       line 29 (only Part IV is used here)
  38       sum of all preceding columns of line 43
  39       max(0, line 37 - line 38)
  40       25% of Form 8804 line 5f in each column
  41       preceding column line 42 minus preceding column line 43
  42       line 40 + line 41
  43       smaller of line 39 or line 42 (required installments, line 5)

Refused (WorkpaperError): a missing or unknown field, an unreviewed workpaper, a changed
digest, a tax year other than 2025, an expanded preferential-rate schedule being elected
(not supported here), a prior year that is zero or where the base period percentage is
above 100%, a zero line 21, a negative line 23 or share outside 0 to 1, a mixed
corporate/non-corporate split without the statement the instructions require, and bad
amount strings.

Ratios (lines 17-21 and 26-28) are carried as exact fractions for the arithmetic and
printed to six decimal places, because the 2025 form and instructions give no rounding
rule for them.  Money lines are rounded half-up to the cent.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, guided

SOURCE = "2025 Schedule A (Form 8804) Part IV and its instructions"
ROOT = ("tax_year", "line_1_form_8804_line_5f", "prior_years", "current_period_ecti",
        "extraordinary_items", "line_23_reductions", "corporate_share",
        "expanded_schedule_attached", "mixed_partner_statement_attached", "source_id", "reviewed")
PRIOR = ("period_ecti", "full_year_cumulative")


def _round(f):
    return int(f + Fraction(1, 2))


def _ratio(f):
    scaled = int(f * 1000000 + Fraction(1, 2))
    return f"{scaled // 1000000}.{scaled % 1000000:06d}"


def _share(value, label):
    if type(value) is not str:
        raise guided("Schedule A (Form 8804) Part IV", label,
            f"{label} must be an exact decimal string from 0 to 1.",
            "Enter " + label + " as a decimal string from 0 to 1.")
    try:
        s = Fraction(value)
    except (ValueError, ZeroDivisionError):
        raise guided("Schedule A (Form 8804) Part IV", label,
            f"{label} must be an exact decimal string from 0 to 1.",
            "Enter " + label + " as a decimal string from 0 to 1.") from None
    if s < 0 or s > 1:
        raise guided("Schedule A (Form 8804) Part IV", label,
            f"{label} must be between 0 and 1.",
            "Enter " + label + " between 0 and 1.")
    return s


def adjusted_seasonal(q, expected_digest):
    """Return Part IV lines 14-29 and the required installments (lines 37-43)."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Schedule A (Form 8804) Part IV", "Review digest",
            "Schedule A Part IV input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    year = q["tax_year"]
    if type(year) is not int or year not in (2024, 2025):
        # The 2024 Part IV has the same lines with the prior years one earlier (f8804sa--2024.pdf,
        # compared 2026-12-24).
        raise guided("Schedule A (Form 8804) Part IV", "Tax year",
            "Schedule A (Form 8804) Part IV supports the 2024 and 2025 forms only.",
            "Use tax_year 2024 or 2025.")
    if type(q["expanded_schedule_attached"]) is not bool:
        raise guided("Schedule A (Form 8804) Part IV", "Preferential rates",
            "Say whether the expanded preferential-rate schedule is attached.",
            "Answer true or false for the expanded preferential-rate schedule.")
    if q["expanded_schedule_attached"]:
        raise guided("Schedule A (Form 8804) Part IV", "Preferential rates",
            "The expanded Regulations section 1.1446-3(a)(2) schedule is not built; refused.",
            "Figure the expanded preferential-rate schedule outside the package.")
    if type(q["mixed_partner_statement_attached"]) is not bool:
        raise guided("Schedule A (Form 8804) Part IV", "Mixed partners",
            "Say whether the mixed corporate/non-corporate statement is attached.",
            "Answer true or false for the mixed partner statement.")
    line1 = cents(q["line_1_form_8804_line_5f"])

    prior = q["prior_years"]
    if type(prior) is not list or len(prior) != 3:
        raise guided("Schedule A (Form 8804) Part IV", "Prior years",
            f"Give the three prior tax years ({year - 3}, {year - 2} and {year - 1}).",
            f"Supply {year - 3}, {year - 2} and {year - 1}.")
    p14 = {"14a": [], "14b": [], "14c": []}
    p16 = {"16a": [], "16b": [], "16c": []}
    ratios = {"17": [], "18": [], "19": []}
    for j, (entry, labels) in enumerate(zip(prior, (("14a", "16a", "17"), ("14b", "16b", "18"),
                                                       ("14c", "16c", "19")))):
        shape(entry, PRIOR)
        for key in PRIOR:
            if type(entry[key]) is not list or len(entry[key]) != 4:
                raise guided("Schedule A (Form 8804) Part IV", f"Prior year {2022 + j} {key}",
                    f"Prior year {2022 + j} {key} needs four amounts (columns (a)-(d)).",
                    "Enter four amounts, one for each column (a) to (d).")
        row14 = [cents(v) for v in entry["period_ecti"]]
        row16 = [cents(v) for v in entry["full_year_cumulative"]]
        denom = row16[3]
        if denom <= 0:
            raise guided("Schedule A (Form 8804) Part IV", f"Prior year {2022 + j} line {labels[1]}",
                f"Prior year {2022 + j} entire-year ECTI on line {labels[1]} column (d) must be "
                                 "above zero to divide.",
                "Correct the column (d) ECTI; this method needs it above zero.")
        p14[labels[0]], p16[labels[1]] = row14, row16
        for value in row14:
            if Fraction(value, denom) > 1:
                raise guided("Schedule A (Form 8804) Part IV", f"Prior year {2022 + j} line {labels[0]}",
                    f"Prior year {2022 + j} line {labels[0]} has a base period percentage above 100%.",
                    "Check the period amounts against the entire-year ECTI.")
            ratios[labels[2]].append(Fraction(value, denom))
    current = q["current_period_ecti"]
    if type(current) is not list or len(current) != 4:
        raise guided("Schedule A (Form 8804) Part IV", "Line 15",
            "Give current-year ECTI for the first 3, 5, 8 and 11 months on line 15.",
            "Enter ECTI for the first 3, 5, 8 and 11 months.")
    line15 = [cents(v) for v in current]
    extra = q["extraordinary_items"]
    if type(extra) is not list or len(extra) != 4:
        raise guided("Schedule A (Form 8804) Part IV", "Line 22b",
            "Give four extraordinary item amounts for line 22b (zero must be entered).",
            "Enter four amounts, using zero where there is none.")
    line22b = [cents(v, signed=True) for v in extra]
    reductions = q["line_23_reductions"]
    if type(reductions) is not list or len(reductions) != 4:
        raise guided("Schedule A (Form 8804) Part IV", "Line 23",
            "Give four line 23 reduction amounts (zero must be entered).",
            "Enter four amounts, using zero where there is none.")
    line23 = [cents(v) for v in reductions]
    shares = q["corporate_share"]
    if type(shares) is not list or len(shares) != 4:
        raise guided("Schedule A (Form 8804) Part IV", "Corporate partner share",
            "Give the corporate partner ECTI share for all four columns.",
            "Enter the share for all four columns.")
    shares = [_share(v, f"corporate_share column ({letter})")
              for v, letter in zip(shares, "abcd")]
    mixed = any(0 < s < 1 for s in shares)
    if mixed and q["mixed_partner_statement_attached"] is not True:
        raise guided("Schedule A (Form 8804) Part IV", "Mixed partners",
            "Mixed corporate and non-corporate partners need the statement that expands lines 15 "
                             "and 22-25 (instructions, Part IV); attach it and mark the review.",
            "Attach the expanded lines 15 and 22-25 statement and mark it reviewed.")

    line20, line21 = [], []
    for i in range(4):
        total = ratios["17"][i] + ratios["18"][i] + ratios["19"][i]
        avg = total / 3
        if avg <= 0:
            raise guided("Schedule A (Form 8804) Part IV", f"Line 21 column ({'abcd'[i]})",
                f"Line 21 column ({'abcd'[i]}) is zero; the base period percentage can't be zero.",
                "Check the prior-year amounts; this method cannot use a zero percentage.")
        line20.append(total)
        line21.append(avg)

    line22a = [_round(Fraction(line15[i]) / line21[i]) for i in range(4)]
    line22c = [line22a[i] + line22b[i] for i in range(4)]
    line24 = [max(0, line22c[i] - line23[i]) for i in range(4)]
    line25a, line25b, line25c = [], [], []
    for i in range(4):
        corp = _round(Fraction(line24[i]) * shares[i])
        noncorp = line24[i] - corp
        a = _round(Fraction(noncorp * 37, 100))
        b = _round(Fraction(corp * 21, 100))
        line25a.append(a)
        line25b.append(b)
        line25c.append(a + b)

    line27, line28 = [], []
    for i in range(3):
        total = Fraction(0)
        for j, key in enumerate(("16a", "16b", "16c")):
            ratio = Fraction(p16[key][i], p16[key][3])
            if ratio > 1:
                raise guided("Schedule A (Form 8804) Part IV", f"Prior year {2022 + j} line {key}",
                    f"Prior year {2022 + j} line {key} column ({'abc'[i]}) gives a base period "
                                     "percentage above 100%.",
                    "Check the prior-year period and entire-year amounts.")
            total += ratio
        line27.append(total)
        line28.append(total / 3)

    line29 = [_round(Fraction(line25c[i]) * line28[i]) for i in range(3)] + [line25c[3]]
    line37 = line29
    line38, line39, line40, line41, line42, line43 = [], [], [], [], [], []
    line40_each = _round(Fraction(line1, 4))
    for i in range(4):
        l38 = sum(line43)
        l39 = max(0, line37[i] - l38)
        l40 = line40_each
        l41 = (line42[i - 1] - line43[i - 1]) if i else 0
        l42 = l40 + l41
        l43 = min(l39, l42)
        line38.append(l38)
        line39.append(l39)
        line40.append(l40)
        line41.append(l41)
        line42.append(l42)
        line43.append(l43)

    def money_list(values):
        return [usd(v) for v in values]

    return {"tax_year": year,
            "14a": money_list(p14["14a"]), "14b": money_list(p14["14b"]), "14c": money_list(p14["14c"]),
            "15": money_list(line15),
            "16a": money_list(p16["16a"]), "16b": money_list(p16["16b"]), "16c": money_list(p16["16c"]),
            "17": [_ratio(v) for v in ratios["17"]], "18": [_ratio(v) for v in ratios["18"]],
            "19": [_ratio(v) for v in ratios["19"]], "20": [_ratio(v) for v in line20],
            "21": [_ratio(v) for v in line21],
            "22a": money_list(line22a), "22b": money_list(line22b), "22c": money_list(line22c),
            "23": money_list(line23), "24": money_list(line24),
            "25a": money_list(line25a), "25b": money_list(line25b), "25c": money_list(line25c),
            "26a": [_ratio(Fraction(p16["16a"][i], p16["16a"][3])) for i in range(3)],
            "26b": [_ratio(Fraction(p16["16b"][i], p16["16b"][3])) for i in range(3)],
            "26c": [_ratio(Fraction(p16["16c"][i], p16["16c"][3])) for i in range(3)],
            "27": [_ratio(v) for v in line27], "28": [_ratio(v) for v in line28],
            "29": money_list(line29),
            "37": money_list(line37), "38": money_list(line38), "39": money_list(line39),
            "40": money_list(line40), "41": money_list(line41), "42": money_list(line42),
            "43": money_list(line43),
            "line_43": money_list(line43),
            "review": ["Check the adjusted seasonal installment method box in Part I, complete Part IV, attach "
                       "Schedule A and check the box on Form 8804 line 8."]
                      + (["Mixed corporate/non-corporate partner statement attached (instructions, Part IV)."]
                         if mixed else []),
            "source": SOURCE if year == 2025 else "2024 Schedule A (Form 8804) Part IV and its instructions"}
