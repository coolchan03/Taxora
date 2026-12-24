"""Schedule 8812 (Form 1040) helper worksheets, 2024 and 2025: Credit Limit Worksheet A
(line 13), Credit Limit Worksheet B and the Earned Income Worksheet (line 18a and Worksheet B line 3).

Sources: 2025 Instructions for Schedule 8812 (Form 1040), i1040s8--2025.pdf, irs.gov/pub/irs-prior,
sha256 bb9788cdf068... (dated Jan 23, 2026), pages 3-7.  The 2024 instructions
(i1040s8--2024.pdf, sha256 90a5507b485f6e8c5ebb7aaaca0d9f999a0ad709269ac22c48320992d25f8d60)
have the same Worksheet A and B lines, the same $1,700 ACTC per child, the same $2,500 earned
income floor and the same $5,100 three-child threshold.  The 2024 Schedule 8812 line 5 is
$2,000 per qualifying child (f1040s8--2024.pdf) instead of $2,200 for 2025.

- Worksheet A: line 1 is Form 1040 line 18; line 2 adds Schedule 3 lines 1, 2, 3, 4, 5b, 6d, 6f, 6l
  and 6m; line 4 is Worksheet B's last line (zero when Worksheet B isn't used); line 5 = 3 - 4.
- Worksheet B is used only when the return claims Form 8396, Form 8839, Form 5695 Part I or Form
  8859, no Form 2555 is filed, and Schedule 8812 line 4 is more than zero. Line 14 is the amount those
  credits' own forms use as their limit; line 15 (Schedule 3 lines 5a, 6c, 6g and 6h) goes to
  Worksheet A line 4.
- Earned Income Worksheet lines 1a-7, with the optional farm method cap on line 2e.

Refused: the Additional Medicare Tax and RRTA Tax Worksheet path for Worksheet B line 7, and bona fide
residents of Puerto Rico. Money is int cents; the one product (15%) is rounded half up to the cent.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided

ACTC_PER_CHILD = 170_000            # $1,700 (Worksheet B line 2)
EARNED_FLOOR = 250_000              # $2,500 (Worksheet B line 4)
THREE_CHILD_ACTC = 510_000          # $5,100 (Worksheet B line 6)
LIMIT_A_LINES = ("1", "2", "3", "4", "5b", "6d", "6f", "6l", "6m")
LIMIT_B_LINES = ("5a", "6c", "6g", "6h")


def _need(ok, message):
    if not ok:
        raise guided("Schedule 8812 (Form 1040)", "Credit limit worksheets",
            message,
            "Correct the worksheet input this message names, then recompute.")


def _sched3(raw, allowed):
    _need(type(raw) is dict, "Schedule 3 amounts must be a mapping of line to amount.")
    for k in raw:
        _need(k in allowed, f"Schedule 3 line {k} does not belong on this worksheet line.")
    return {k: cents(raw.get(k, "0")) for k in allowed}


def earned_income_worksheet(*, form1040_line1z, nontaxable_combat_pay="0", statutory_employee="0",
                            business_profit="0", farm_profit="0", farm_optional_line15=None,
                            medicaid_waiver_not_included="0", schedule1_line15="0"):
    """Earned Income Worksheet (Schedule 8812 instructions, 2025). Business and farm amounts are
    signed (line 2b Schedule C line 31 and K-1 box 14 code A; line 2c Schedule F line 34 and farm
    K-1 amounts). `farm_optional_line15` is Schedule SE line 15 when the farm optional method was used."""
    l = {"1a": cents(form1040_line1z), "1b": cents(nontaxable_combat_pay), "2a": cents(statutory_employee),
         "2b": cents(business_profit, True), "2c": cents(farm_profit, True)}
    if farm_optional_line15 is None:
        l["2e"] = l["2c"]
    else:
        l["2d"] = cents(farm_optional_line15)
        l["2e"] = min(l["2c"], l["2d"]) if l["2c"] > 0 else l["2c"]
    l["3"] = l["1a"] + l["1b"] + l["2a"] + l["2b"] + l["2e"]
    if l["3"] <= 0:
        out = {k: usd(v) for k, v in l.items()}
        out["7"] = usd(0)
        return 0, out
    l["4"] = cents(medicaid_waiver_not_included)
    l["5"] = cents(schedule1_line15)
    l["6"] = l["4"] + l["5"]
    l["7"] = l["3"] - l["6"]
    return l["7"], {k: usd(v) for k, v in l.items()}


def credit_limit_worksheet_b(*, line12_8812, ctc_children, earned_income, ss_medicare_withheld,
                             schedule1_line15="0", schedule2_5="0", schedule2_6="0", schedule2_13="0",
                             form1040_27a="0", schedule3_11="0", schedule3=None,
                             additional_medicare_or_rrta=False, puerto_rico_resident=False,
                             form2555=False):
    """Credit Limit Worksheet B (2025). `earned_income` is Earned Income Worksheet line 7 (int cents
    or a money string). Returns (line 15 for Worksheet A line 4, lines)."""
    _need(not form2555, "Credit Limit Worksheet B isn't used with Form 2555.")
    _need(type(ctc_children) is int and ctc_children > 0,
          "Credit Limit Worksheet B is used only when Schedule 8812 line 4 is more than zero.")
    _need(not additional_medicare_or_rrta,
          "Line 7 needs the Additional Medicare Tax and RRTA Tax Worksheet; not built.")
    _need(not puerto_rico_resident, "Bona fide residents of Puerto Rico are not built.")
    l = {"1": cents(line12_8812), "2": ctc_children * ACTC_PER_CHILD,
         "3": earned_income if type(earned_income) is int else cents(earned_income)}
    l["4"] = max(0, l["3"] - EARNED_FLOOR)
    l["5"] = rate(l["4"], 15, 100)
    skipped = []
    if l["2"] >= THREE_CHILD_ACTC and l["5"] < l["1"]:
        l["7"] = cents(ss_medicare_withheld)
        l["8"] = sum(cents(x) for x in (schedule1_line15, schedule2_5, schedule2_6, schedule2_13))
        l["9"] = l["7"] + l["8"]
        l["10"] = cents(form1040_27a) + cents(schedule3_11)
        l["11"] = max(0, l["9"] - l["10"])
    else:
        skipped = ["7", "8", "9", "10"]
        l["11"] = 0
    l["12"] = max(l["5"], l["11"])
    l["13"] = min(l["2"], l["12"])
    l["14"] = 0 if l["13"] > l["1"] else l["1"] - l["13"]
    s3 = _sched3(schedule3 or {}, LIMIT_B_LINES)
    l["15"] = sum(s3.values())
    return l["15"], {"lines": {k: usd(v) for k, v in l.items()}, "skipped_lines": skipped,
                     "limit_for_8396_8839_5695_8859": usd(l["14"])}


def credit_limit_worksheet_a(*, form1040_line18, schedule3=None, worksheet_b_line15=0):
    """Credit Limit Worksheet A (2025). Line 5 goes to Schedule 8812 line 13."""
    l = {"1": cents(form1040_line18)}
    s3 = _sched3(schedule3 or {}, LIMIT_A_LINES)
    l["2"] = sum(s3.values())
    l["3"] = l["1"] - l["2"]
    _need(l["3"] >= 0, "Schedule 3 credits on Worksheet A line 2 can't be more than Form 1040 line 18.")
    l["4"] = worksheet_b_line15 if type(worksheet_b_line15) is int else cents(worksheet_b_line15)
    l["5"] = max(0, l["3"] - l["4"])
    return l["5"], {k: usd(v) for k, v in l.items()}


CTC_PER_CHILD = 220_000             # $2,200 (2025 and 2026 Schedule 8812 line 5; 2026 Form 1040 instructions not posted)
CTC_PER_CHILD_BY_YEAR = {2024: 200_000, 2025: 220_000, 2026: 220_000}   # $2,000 for 2024, $2,200 for 2025 and 2026
ODC_PER_DEPENDENT = 50_000          # $500 (line 7)
FILER_TINS = ("valid_ssn", "other_ssn", "itin")
DEPENDENT_TINS = ("valid_ssn", "other_ssn", "itin", "atin", "none")


def dependent_counts(*, filer_tins, dependents):
    """Schedule 8812 lines 4 and 6 from each dependent's facts. `filer_tins` lists the taxpayer's
    (and spouse's, on a joint return) identification number kind. Each dependent: age_at_year_end,
    qualifying_child (meets the qualifying-child tests for the credit), us_citizen_national_or_resident,
    tin ("valid_ssn" = SSN valid for employment issued by the return due date). The credit for a child
    under 17 also needs at least one filer with a valid SSN; a dependent who misses the child tax credit
    but has an identification number and meets the citizenship test counts on line 6."""
    _need(type(filer_tins) in (list, tuple) and 1 <= len(filer_tins) <= 2, "List one or two filers.")
    _need(all(t in FILER_TINS for t in filer_tins), f"Filer identification number must be one of {FILER_TINS}.")
    ssn_filer = "valid_ssn" in filer_tins
    ctc = odc = 0
    trace = []
    for d in dependents:
        _need(type(d) is dict and set(d) == {"age_at_year_end", "qualifying_child",
                                             "us_citizen_national_or_resident", "tin"},
              "Each dependent needs age_at_year_end, qualifying_child, us_citizen_national_or_resident and tin.")
        age = d["age_at_year_end"]
        _need(type(age) is int and 0 <= age <= 130, "Dependent age must be a whole number of years.")
        _need(type(d["qualifying_child"]) is bool and type(d["us_citizen_national_or_resident"]) is bool,
              "qualifying_child and us_citizen_national_or_resident are yes or no.")
        _need(d["tin"] in DEPENDENT_TINS, f"Dependent identification number must be one of {DEPENDENT_TINS}.")
        domestic = d["us_citizen_national_or_resident"]
        if ssn_filer and domestic and d["qualifying_child"] and age < 17 and d["tin"] == "valid_ssn":
            ctc += 1
            trace.append("line 4")
        elif domestic and d["tin"] != "none":
            odc += 1
            trace.append("line 6")
        else:
            trace.append("neither")
    return ctc, odc, trace


def lines_1_to_11(*, filing_status, form1040_line11, ctc_children, other_dependents, tax_year=2025,
                  form2555_lines_45_50="0"):
    """Schedule 8812 lines 1-11 (int cents) for 2024, 2025 or 2026. Line 12 is line 8 minus line 11 when line 8 is more.
    form2555_lines_45_50: line 2b (Form 2555 lines 45 and 50, f1040s8 2025); lines 2a and 2c stay refused."""
    _need(type(tax_year) is int and tax_year in CTC_PER_CHILD_BY_YEAR,
          "Schedule 8812 rules are built for 2024, 2025 and 2026 only.")
    _need(filing_status in ("single", "mfj", "mfs", "hoh", "qss"), "Unsupported filing status.")
    for n in (ctc_children, other_dependents):
        _need(type(n) is int and n >= 0, "Dependent counts must be whole numbers.")
    l = {"1": cents(form1040_line11, True)}
    l["2b"] = cents(form2555_lines_45_50)
    if l["2b"]:
        l["2d"] = l["2b"]
    l["3"] = l["1"] + l["2b"]
    l["5"] = ctc_children * CTC_PER_CHILD_BY_YEAR[tax_year]
    l["7"] = other_dependents * ODC_PER_DEPENDENT
    l["8"] = l["5"] + l["7"]
    l["9"] = 40_000_000 if filing_status == "mfj" else 20_000_000   # $400,000 MFJ, $200,000 others
    over = max(0, l["3"] - l["9"])
    l["10"] = -(-over // 100_000) * 100_000      # next multiple of $1,000
    l["11"] = l["10"] // 20                      # 5% of a whole $1,000 multiple is exact
    return l


def schedule8812(*, filing_status, form1040_line11, ctc_children, other_dependents, line13,
                 earned_income, nontaxable_combat_pay="0", ss_medicare_withheld="0", schedule1_line15="0",
                 schedule2_5="0", schedule2_6="0", schedule2_13="0", form1040_27a="0", schedule3_11="0",
                 additional_medicare_or_rrta=False, puerto_rico_resident=False, form2555=False, tax_year=2025,
                 form2555_lines_45_50=None):
    """Schedule 8812 (2024, 2025 or 2026) lines 1-27. Lines 2a and 2c (excluded Puerto Rico and Form 4563 income) are
    refused. With Form 2555 (form2555_lines_45_50, 2025 only), line 2b is its lines 45 and 50 and there is no
    additional child tax credit (f1040s8 2025 Part II-A caution); Credit Limit Worksheet B isn't used. `line13` is Credit Limit Worksheet A line 5 and
    `earned_income` the Earned Income Worksheet line 7 (int cents). Returns the lines and the Form 1040
    line 19 and 28 amounts. Line 10 rounds up to the next $1,000; the 15% product rounds half up."""
    _need(type(tax_year) is int and tax_year in CTC_PER_CHILD_BY_YEAR,
          "Schedule 8812 rules are built for 2024, 2025 and 2026 only.")
    _need(filing_status in ("single", "mfj", "mfs", "hoh", "qss"), "Unsupported filing status.")
    _need(not puerto_rico_resident,
          "Excluded Puerto Rico income (line 2a, Part II-B for Puerto Rico) is not built.")
    _need(not form2555 or form2555_lines_45_50 is not None,
          "With Form 2555, give its lines 45 and 50 as form2555_lines_45_50 (Schedule 8812 line 2b).")
    with_2555 = form2555_lines_45_50 is not None
    _need(not with_2555 or tax_year == 2025, "Schedule 8812 with Form 2555 is built for 2025 only.")
    for n in (ctc_children, other_dependents):
        _need(type(n) is int and n >= 0, "Dependent counts must be whole numbers.")
    _need(type(line13) is int and line13 >= 0, "Line 13 must be Credit Limit Worksheet A line 5 in cents.")
    _need(type(earned_income) is int and earned_income >= 0, "Earned income must be int cents.")
    l = lines_1_to_11(filing_status=filing_status, form1040_line11=form1040_line11,
                      ctc_children=ctc_children, other_dependents=other_dependents, tax_year=tax_year,
                      form2555_lines_45_50=form2555_lines_45_50 if with_2555 else "0")
    skipped = []
    if l["8"] <= l["11"]:
        l["12"] = l["13"] = l["14"] = 0
        skipped = ["13", "14", "16a", "16b", "17", "18a", "18b", "19", "20"] + [str(k) for k in range(21, 27)]
        l["27"] = 0
        return _out8812(l, ctc_children, other_dependents, skipped, False)
    l["12"] = l["8"] - l["11"]
    l["13"] = line13
    l["14"] = min(l["12"], l["13"])
    if with_2555:
        # "If you file Form 2555, you cannot claim the additional child tax credit."
        skipped = ["16a", "16b", "17", "18a", "18b", "19", "20"] + [str(k) for k in range(21, 27)]
        l["27"] = 0
        return _out8812(l, ctc_children, other_dependents, skipped, False)
    l["16a"] = l["12"] - l["14"]
    l["16b"] = ctc_children * ACTC_PER_CHILD
    if not l["16a"] or not l["16b"]:
        skipped = ["17", "18a", "18b", "19", "20"] + [str(k) for k in range(21, 27)]
        l["27"] = 0
        return _out8812(l, ctc_children, other_dependents, skipped, False)
    l["17"] = min(l["16a"], l["16b"])
    l["18a"] = earned_income
    l["18b"] = cents(nontaxable_combat_pay)
    if l["18a"] > EARNED_FLOOR:
        l["19"] = l["18a"] - EARNED_FLOOR
    else:
        skipped.append("19")
        l["19"] = 0
    l["20"] = rate(l["19"], 15, 100)
    part_b = l["16b"] >= THREE_CHILD_ACTC and l["20"] < l["17"]
    if part_b:
        _need(not additional_medicare_or_rrta,
              "Line 21 with Additional Medicare Tax or tier 1 RRTA tax needs the instructions' worksheet; not built.")
        l["21"] = cents(ss_medicare_withheld)
        l["22"] = sum(cents(x) for x in (schedule1_line15, schedule2_5, schedule2_6, schedule2_13))
        l["23"] = l["21"] + l["22"]
        l["24"] = cents(form1040_27a) + cents(schedule3_11)
        l["25"] = max(0, l["23"] - l["24"])
        l["26"] = max(l["20"], l["25"])
        l["27"] = min(l["17"], l["26"])
    else:
        skipped += [str(k) for k in range(21, 27)]
        l["27"] = min(l["17"], l["20"])
    return _out8812(l, ctc_children, other_dependents, skipped, part_b)


def _out8812(l, ctc, odc, skipped, part_b):
    lines = {k: usd(v) for k, v in l.items()}
    lines["4"], lines["6"] = ctc, odc
    return {"lines": lines, "skipped_lines": skipped, "part_ii_b_used": part_b,
            "1040_line_candidates": {"19": usd(l["14"]), "28": usd(l["27"])}}
