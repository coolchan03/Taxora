"""Form 8889, Health Savings Accounts (HSAs), 2024, 2025 and 2026, one HSA beneficiary per call.

tax_year=2024 (f8889--2024.pdf and i8889--2024.pdf, pinned): the same lines and rules with $4,150
self-only and $8,300 family limits ($5,150 / $9,300 on the chart at 55).

Sources:
- printed 2025 Form 8889, f8889--2025.pdf (irs.gov/pub/irs-pdf, sha256 15ed4587...): Part I lines
  1-13, Part II lines 14a-17b (Schedule 1 line 8f, 20% tax to Schedule 2 line 17c), Part III lines
  18-21 (Schedule 1 line 8f, 10% tax to Schedule 2 line 17d).
- 2025 Instructions for Form 8889, i8889--2025.pdf (sha256 da6f2f58...): $4,300 self-only and
  $8,550 family limits, the $1,000 additional contribution at 55, line 3 rules (1)-(6), the Line 3
  Limitation Chart and Worksheet ($4,300 / $5,300 / $8,550 / $9,550 a month, total / 12), the line 6
  equal split between spouses with separate HSAs and family coverage, the Additional Contribution
  Amount Worksheet for line 7 ($1,000 x months / 12), line 13 = smaller of line 2 or line 12, and
  excess employer contributions = line 9 over (line 8 minus line 10). No deduction for someone
  else's dependent.

tax_year=2026: lines 1-21 and the line 3 amounts ($4,400 / $8,750) are on the printed 2026 form
(f8889--2026.pdf, sha256 e206d84f...). The line 3 chart ($4,400 / $5,400 / $8,750 / $9,750), the
last-month rule, line 6 and line 7 follow the final 2026 Instructions for Form 8889 (Aug 4, 2026),
read at https://www.irs.gov/pub/irs-pdf/i8889.pdf on 2027-01-01 from a stored copy. That file has
not been downloaded, so it has no hash pin. The 2026 Schedule 2 lines are 13c and 13d.

`months` is twelve entries, January to December, each the coverage on the first day of that month:
"self", "family", "none" (not an eligible individual) or "medicare" (enrolled in Medicare). The
last-month rule is applied whenever December is "self" or "family" (rule 2); a failed testing
period is reported later through Part III lines 18 and 19, which are reviewed inputs here because
they come from an earlier year's figures. Refused rather than guessed: a married filer 55 or older
whose coverage mixed self-only and family months (the instructions leave the $1,000 split unclear),
and the line 6 Steps 1-4 refigure for spouses who were not family-covered every month. Int cents.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided

SELF, FAMILY, CATCH_UP = 430_000, 855_000, 100_000
COVER = ("self", "family", "none", "medicare")


def _need(ok, message):
    if not ok:
        raise guided("Form 8889", "HSA inputs",
            message,
            "Correct the HSA entry this message names, then recompute.")


LIMITS = {2024: (415_000, 830_000), 2025: (SELF, FAMILY), 2026: (440_000, 875_000)}


def _limit(kind, extra, year=2025):
    return LIMITS[year][0 if kind == "self" else 1] + (CATCH_UP if extra else 0)


def _chart(months, age_55, married, year=2025):
    """Line 3 Limitation Chart and Worksheet: the monthly amounts, total and total / 12."""
    amounts = []
    for m in months:
        if m in ("none", "medicare"):
            amounts.append(0)
        elif m == "self":
            amounts.append(_limit("self", age_55, year))
        else:
            amounts.append(_limit("family", age_55 and not married, year))
    total = sum(amounts)
    return amounts, total, rate(total, 1, 12)


def form8889(*, months, age_55_or_older=False, married=False, dependent=False, line2="0",
             line4_archer_msa="0", line9_employer="0", line10_qhsa_funding="0",
             spouse_separate_hsa_family=False, line6_share=None, line14a="0", line14b="0",
             line15="0", excepted_distributions="0", line18_last_month_rule="0",
             line19_qhsa_funding="0", tax_year=2025):
    _need(tax_year in LIMITS, "Form 8889 is built for 2024, 2025 and 2026.")
    _need(isinstance(months, (list, tuple)) and len(months) == 12 and all(m in COVER for m in months),
          "months must be 12 entries of 'self', 'family', 'none' or 'medicare'.")
    covered = [m in ("self", "family") for m in months]
    family_any = "family" in months
    v = {k: cents(x) for k, x in (("2", line2), ("4", line4_archer_msa), ("9", line9_employer),
                                  ("10", line10_qhsa_funding), ("14a", line14a), ("14b", line14b),
                                  ("15", line15), ("excepted", excepted_distributions),
                                  ("18", line18_last_month_rule), ("19", line19_qhsa_funding))}
    _need(all(x >= 0 for x in v.values()), "Form 8889 amounts can't be negative.")
    _need(not spouse_separate_hsa_family or (married and family_any),
          "The line 6 spouse split applies only to married filers with family coverage.")
    mixed = family_any and "self" in months
    _need(not (married and age_55_or_older and family_any and mixed),
          "Married, 55 or older, with both self-only and family months: the $1,000 split is not "
          "settled by the instructions; enter Form 8889 by hand.")

    line1 = None
    if any(covered):
        # Line 1: the longer coverage, but family when December 1 was family coverage.
        line1 = "family" if months[11] == "family" or months.count("family") >= months.count("self") else "self"

    # Line 3, rules (1)-(6). The $1,000 sits on line 3 only when rule (6) applies; a married
    # filer with family coverage at any time takes it on line 7 instead.
    rule6 = age_55_or_older and (not married or not family_any)
    amounts, total, chart = _chart(months, age_55_or_older and not (married and family_any), married, tax_year)
    dec = months[11]
    if dec in ("self", "family"):
        dec_limit = _limit(dec, rule6, tax_year)
        if all(covered) and len(set(months)) == 1:
            line3, rule = dec_limit, "3"
        elif all(covered):
            line3, rule = max(chart, dec_limit), "4"
        else:
            line3, rule = dec_limit, "2 (last-month rule)"
    else:
        line3, rule = chart, "5 (chart)"

    line5 = max(0, line3 - v["4"])
    line6 = line5
    if spouse_separate_hsa_family:
        _need(all(m == "family" for m in months) or dec == "family",
              "Spouses with separate HSAs not family-covered every month need line 6 Steps 1-4; "
              "enter line 6 by hand.")
        if line6_share is None:
            line6 = rate(line5, 1, 2)
        else:
            line6 = cents(line6_share)
            _need(0 <= line6 <= line5, "line6_share must be between zero and line 5.")
    else:
        _need(line6_share is None, "line6_share applies only with spouse_separate_hsa_family.")

    line7 = 0
    if married and age_55_or_older and family_any:
        if dec == "family":
            eligible = sum(1 for m in months if m != "medicare")
        else:
            eligible = months.count("family")
        line7 = rate(CATCH_UP * eligible, 1, 12)

    line8 = line6 + line7
    line11 = v["9"] + v["10"]
    line12 = max(0, line8 - line11)
    line13 = 0 if dependent else min(v["2"], line12)
    excess_employer = max(0, v["9"] - max(0, line8 - v["10"]))

    _need(v["14b"] <= v["14a"], "Line 14b can't be more than line 14a.")
    line14c = v["14a"] - v["14b"]
    line16 = max(0, line14c - v["15"])
    _need(v["excepted"] <= line16, "Excepted distributions can't be more than line 16.")
    line17b = rate(line16 - v["excepted"], 20, 100)
    line20 = v["18"] + v["19"]
    line21 = rate(line20, 10, 100)

    lines = {"1": line1, "2": v["2"], "3": line3, "4": v["4"], "5": line5, "6": line6, "7": line7,
             "8": line8, "9": v["9"], "10": v["10"], "11": line11, "12": line12, "13": line13,
             "14a": v["14a"], "14b": v["14b"], "14c": line14c, "15": v["15"], "16": line16,
             "17a": v["excepted"] > 0, "17b": line17b, "18": v["18"], "19": v["19"],
             "20": line20, "21": line21}
    out = {k: (usd(x) if isinstance(x, int) and not isinstance(x, bool) else x) for k, x in lines.items()}
    tax20, tax10 = ("13c", "13d") if tax_year == 2026 else ("17c", "17d")
    return {
        "tax_year": tax_year,
        **({"source_note": SOURCE_2026} if tax_year == 2026 else {}),
        "lines": out,
        "line3_rule": rule,
        "line3_chart": {"monthly": [usd(a) for a in amounts], "total": usd(total), "limit": usd(chart)},
        "excess_contributions": usd(v["2"] - line13),
        "excess_employer_contributions": usd(excess_employer),
        "schedule1": {"8f": usd(line16 + line20), "13": usd(line13)},
        "schedule2": {tax20: usd(line17b), tax10: usd(line21)},
    }


SOURCE_2026 = ("The part-year, age 55 and spouse rules follow the final 2026 Instructions for Form 8889 "
               "(Aug 4, 2026), read on irs.gov on 2027-01-01 and not hash-pinned.")


def form8889_2026(**inputs):
    """Form 8889 for tax year 2026, with the same inputs as form8889."""
    return form8889(**inputs, tax_year=2026)
