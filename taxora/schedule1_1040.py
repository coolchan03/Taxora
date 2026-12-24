"""Schedule 1 (Form 1040), Additional Income and Adjustments to Income, 2024 and 2025.

Sources:
- printed 2025 Schedule 1, f1040s1--2025.pdf
  (sha256 8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa): Part I lines 1-10
  (8a net operating loss, 8d Form 2555 exclusion and 8s Medicaid waiver payments are
  subtractions, printed in parentheses) and Part II lines 11-26 (line 22 is reserved).
- 2025 Instructions for Form 1040, i1040gi--2025.pdf
  (sha256 482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a):
  line 11 educator expenses ($300 per eligible educator), the Self-Employed Health Insurance
  Deduction Worksheet (line 17), the IRA Deduction Worksheet (line 20) and the Student Loan
  Interest Deduction Worksheet (line 21).

2024 (``year=2024``): printed 2024 Schedule 1, f1040s1--2024.pdf
(sha256 2fe9bc204a82a037a50b21c6eda9949e266eafa423e604f312bc177fc721b552), same line numbers;
2024 Instructions for Form 1040, i1040gi--2024.pdf
(sha256 0ae53ed5020d69e6571d40cd7955b7735f44a28df483626d128628d2810e93d4): line 11 ($300),
the line 17 worksheet, the IRA Deduction Worksheet (pages 92-93: $7,000/$8,000; line 2 amounts
$87,000, $143,000, $240,000, $10,000; line 10 joint floor $14,000) and the Student Loan Interest
Deduction Worksheet (page 94: $2,500; line 5 $80,000 or $165,000; line 7 $15,000 or $30,000).
The default year stays 2025; other years are refused.

Leaf amounts from other forms (Schedules C, E, F, Forms 4797, 8889, 2555 and so on) are
reviewed caller inputs. When a worksheet's inputs are given, its line is figured here and
must not also be entered. For 2024, se_health=dict(form7206=[...],
marketplace_premium_tax_credit=False) figures line 17 on Form 7206 (taxora/form7206.py). The other cases the instructions send to another publication or form
(Form 7206, Pub. 590-A, Pub. 970) are refused with the place to go. Money is int cents,
rounded half up to the cent wherever a product is taken.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided
from taxora.form7206 import form7206_2024, form7206_2025

STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
PART1 = ("1", "2a", "3", "4", "5", "6", "7", "8a", "8b", "8c", "8d", "8e", "8f", "8g", "8h",
         "8i", "8j", "8k", "8l", "8m", "8n", "8o", "8p", "8q", "8r", "8s", "8t", "8u", "8v", "8z")
SIGNED1 = ("3", "4", "5", "6", "8p")         # business, gains, Schedule E, farm, section 461(l)
SUBTRACT1 = ("8a", "8d", "8s")               # printed in parentheses on the form
PART2 = ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "23",
         "24a", "24b", "24c", "24d", "24e", "24f", "24g", "24h", "24i", "24j", "24k", "24z")
EDUCATOR_CAP = 30_000
SLI_CAP = 250_000
SLI_START = {"single": 8_500_000, "hoh": 8_500_000, "qss": 8_500_000, "mfj": 17_000_000}
SLI_RANGE = {"single": 1_500_000, "hoh": 1_500_000, "qss": 1_500_000, "mfj": 3_000_000}

# Year-specific worksheet amounts in cents. The 2024 column comes only from i1040gi--2024.pdf.
YEARS = {
    2024: {"educator_cap": 30_000, "sli_cap": 250_000,
           "sli_start": {"single": 8_000_000, "hoh": 8_000_000, "qss": 8_000_000, "mfj": 16_500_000},
           "sli_range": {"single": 1_500_000, "hoh": 1_500_000, "qss": 1_500_000, "mfj": 3_000_000},
           "ira_limit": (700_000, 800_000), "ira_single": 8_700_000, "ira_mfs": 1_000_000,
           "ira_covered_joint": 14_300_000, "ira_spouse_only": 24_000_000, "ira_joint_floor": 1_400_000},
    2025: {"educator_cap": EDUCATOR_CAP, "sli_cap": SLI_CAP, "sli_start": SLI_START, "sli_range": SLI_RANGE,
           "ira_limit": (700_000, 800_000), "ira_single": 8_900_000, "ira_mfs": 1_000_000,
           "ira_covered_joint": 14_600_000, "ira_spouse_only": 24_600_000, "ira_joint_floor": 1_400_000},
}


def _year(year):
    _need(type(year) is int and year in YEARS, f"Schedule 1 is not built for tax year {year!r}; use 2024 or 2025.")
    return YEARS[year]


def _need(ok, message):
    if not ok:
        raise guided("Schedule 1 (Form 1040)", "Schedule 1 inputs",
            message,
            "Correct the Schedule 1 entry this message names, then recompute.")


def _leaves(raw, allowed, signed=()):
    _need(type(raw) is dict, "Schedule 1 lines must be a mapping of line to amount.")
    out = {}
    for key, value in raw.items():
        _need(key in allowed, f"Unknown or computed Schedule 1 line {key}.")
        out[key] = cents(value, key in signed)
    return out


def educator_expenses(amounts, filing_status, *, year=2025):
    """Line 11: up to $300 for each eligible educator, two only on a joint return."""
    y = _year(year)
    _need(type(amounts) in (list, tuple) and 1 <= len(amounts) <= (2 if filing_status == "mfj" else 1),
          "List one eligible educator's expenses (two on a joint return).")
    return sum(min(cents(a), y["educator_cap"]) for a in amounts)


def se_health_insurance(premiums, business_earned_income, *, form7206_case=False):
    """Self-Employed Health Insurance Deduction Worksheet, line 3 = smaller of lines 1 and 2.
    Line 2 is the business's net profit and other earned income less Schedule 1 lines 15
    and 16 (signed; a loss gives zero)."""
    _need(not form7206_case, "This case needs Form 7206 (more than one source of SE income, "
          "Form 2555, long-term care premiums, or Marketplace coverage with the premium tax credit).")
    return max(0, min(cents(premiums), cents(business_earned_income, True)))


def _ceil10(n):
    return -(-n // 1000) * 1000


def ira_deduction(filing_status, line3_total_income, line4_adjustments, you, spouse=None, *,
                  earned_wages, earned_self_employment, mfs_lived_apart=False,
                  pub590a_case=False, form2555_lines_45_50=None, year=2025):
    """IRA Deduction Worksheet (Schedule 1, line 20), 2024 or 2025.

    `you`/`spouse`: dict(covered=bool, age_50=bool, contribution=str). A spouse column only on
    a joint return. For married filing separately, `you["spouse_covered"]` says whether the
    spouse was covered; if so, you are treated as covered unless you lived apart all year.
    Line 4 is Schedule 1 lines 11 through 19a plus 23 and 25. Line 9 may be negative (enters 0).
    form2555_lines_45_50 (2025): with Form 2555 the modified AGI is Pub. 590-A (2025) Worksheet 1-1,
    which adds Form 2555 lines 45 and 50 to AGI figured without line 20 (line 5 here); the phaseout is
    then the same. Forms 8815 and 8839 (pub590a_case) stay refused.
    """
    y = _year(year)
    _need(filing_status in STATUSES, "Unsupported filing status.")
    _need((spouse is not None) == (filing_status == "mfj"), "A spouse column is used only on a joint return.")
    _need(not mfs_lived_apart or filing_status == "mfs", "Lived-apart applies only to separate returns.")
    people = [("a", you)] + ([("b", spouse)] if spouse is not None else [])
    for _, p in people:
        _need(type(p) is dict and type(p.get("covered")) is bool and type(p.get("age_50")) is bool,
              "Each IRA column needs covered and age_50 as yes/no facts.")
    covered = {k: p["covered"] for k, p in people}
    if filing_status == "mfs" and not mfs_lived_apart and you.get("spouse_covered") is True:
        covered["a"] = True     # i1040gi 2024 and 2025: considered covered unless lived apart all year
    _need(not (pub590a_case and any(covered.values())),
          "Covered by a plan with Form 2555, Form 8815 or excluded adoption benefits: use Pub. 590-A.")
    limit = {k: y["ira_limit"][1 if p["age_50"] else 0] for k, p in people}
    w = {"1a": covered["a"]}
    if "b" in covered:
        w["1b"] = covered["b"]
    l7 = {}
    if not any(covered.values()):
        l7 = dict(limit)                                  # skip lines 2-6
    else:
        joint = filing_status in ("mfj", "qss")
        l3 = cents(line3_total_income, True)
        l4 = cents(line4_adjustments)
        l5 = l3 - l4
        w.update({"3": usd(l3), "4": usd(l4), "5": usd(l5)})
        if form2555_lines_45_50 is not None:
            _need(year == 2025, "The IRA deduction with Form 2555 is built for 2025 only.")
            fe = cents(form2555_lines_45_50)
            l5 += fe
            w.update({"pub590a_1-1_line3_4": usd(fe), "5": usd(l5)})
        for k, _ in people:
            if filing_status in ("single", "hoh") or (filing_status == "mfs" and mfs_lived_apart):
                l2 = y["ira_single"]
            elif filing_status == "mfs":
                l2 = y["ira_mfs"]
            elif filing_status == "qss":
                l2 = y["ira_covered_joint"]
            else:
                l2 = y["ira_covered_joint"] if covered[k] else y["ira_spouse_only"]
            w["2" + k] = usd(l2)
            if l5 >= l2:
                l6 = 0
                l7[k] = 0                                 # none deductible in this column
                w["6" + k] = usd(0)
                continue
            l6 = l2 - l5
            w["6" + k] = usd(l6)
            full_at = 2_000_000 if joint and covered[k] else 1_000_000
            if l6 >= full_at:
                l7[k] = limit[k]
                continue
            age50 = dict(people)[k]["age_50"]
            if joint and covered[k]:
                pct = 40 if age50 else 35
            else:
                pct = 80 if age50 else 70
            l7[k] = max(20_000, _ceil10(rate(l6, pct, 100)))
    for k in l7:
        w["7" + k] = usd(l7[k])
    l8 = cents(earned_wages)
    l9 = max(0, cents(earned_self_employment, True))
    l10 = l8 + l9
    if filing_status == "mfj":
        floor = y["ira_joint_floor"] + 100_000 * sum(p["age_50"] for _, p in people)
        _need(l10 >= floor, "Joint earned income is under the worksheet's floor: use Pub. 590-A.")
    w.update({"8": usd(l8), "9": usd(l9), "10": usd(l10)})
    total = 0
    for k, p in people:
        l11 = cents(p.get("contribution", "0"))
        l12 = min(l7[k], l10, l11)
        w["11" + k], w["12" + k] = usd(l11), usd(l12)
        total += l12
    return total, w


def student_loan_interest(filing_status, interest_paid, line2_total_income, line3_adjustments, *,
                          claimed_as_dependent=False, foreign_or_puerto_rico_exclusion=False,
                          form2555_8d_24j=None, year=2025):
    """Student Loan Interest Deduction Worksheet (Schedule 1, line 21), 2024 or 2025.
    Line 3 is Schedule 1 lines 11 through 20 plus 23 and 25. Line 7 is rounded to three
    places, half up ("at least three places" in the instructions).
    form2555_8d_24j (2025): with Form 2555 this is Pub. 970 (2025) Worksheet 4-1, whose modified AGI
    adds Schedule 1 line 8d (as a positive amount) and line 24j to line 4; its lines 10-14 are the
    same steps. Excluded Puerto Rico or American Samoa income stays refused."""
    y = _year(year)
    _need(filing_status != "mfs", "Married filing separately can't take the student loan interest deduction.")
    _need(not claimed_as_dependent, "Someone claimed as a dependent can't take this deduction.")
    _need(not foreign_or_puerto_rico_exclusion, "With Form 2555, Form 4563 or excluded Puerto Rico "
          "income, figure this deduction with Pub. 970.")
    l1 = min(cents(interest_paid), y["sli_cap"])
    l2 = cents(line2_total_income, True)
    l3 = cents(line3_adjustments)
    l4 = l2 - l3
    w0 = {}
    if form2555_8d_24j is not None:
        _need(year == 2025, "The student loan interest deduction with Form 2555 is built for 2025 only.")
        fe = cents(form2555_8d_24j)
        l4 += fe
        w0 = {"pub970_4-1_lines5_6": usd(fe), "pub970_4-1_line9": usd(l4)}
    l5 = y["sli_start"][filing_status]
    w = {"1": usd(l1), "2": usd(l2), "3": usd(l3), "4": usd(l4), "5": usd(l5), **w0}
    if l4 > l5:
        l6 = l4 - l5
        l7_thousandths = min(1000, rate(l6, 1000, y["sli_range"][filing_status]))
        l8 = rate(l1 * l7_thousandths, 1, 1000)
        w.update({"6": usd(l6), "7": f"{l7_thousandths // 1000}.{l7_thousandths % 1000:03d}"})
    else:
        l8 = 0
    w.update({"8": usd(l8), "9": usd(l1 - l8)})
    return l1 - l8, w


def schedule1(filing_status, part1, part2, *, form1040_other_income="0", se_line13=None,
              educators=None, se_health=None, ira=None, student_loan=None, year=2025):
    """Schedule 1 lines 1-26 and the Form 1040 lines 8 and 10 candidates.

    `form1040_other_income` is Form 1040 lines 1z, 2b, 3b, 4b, 5b, 6b and 7a added together; with
    Schedule 1 line 10 it makes Form 1040 line 9, which the IRA and student loan worksheets use.
    Optional worksheet inputs (each replaces the leaf for its line):
      se_line13 -> line 15; educators -> line 11; se_health=dict(premiums, business_earned_income,
      form7206_case) -> line 17; ira=dict(you, spouse, earned_wages, earned_self_employment,
      mfs_lived_apart, pub590a_case) -> line 20; student_loan=dict(interest_paid,
      claimed_as_dependent, foreign_or_puerto_rico_exclusion) -> line 21.
    """
    _year(year)
    _need(filing_status in STATUSES, "Unsupported filing status.")
    p1 = _leaves(part1, PART1, SIGNED1)
    p2 = _leaves(part2, PART2)
    figured = {"11": educators, "15": se_line13, "17": se_health, "20": ira, "21": student_loan}
    for line, given in figured.items():
        _need(given is None or line not in p2, f"Schedule 1 line {line} is figured here; don't enter it too.")
    l = {k: 0 for k in PART1 + PART2}
    l.update(p1)
    l.update(p2)
    l["9"] = sum(-l[k] if k in SUBTRACT1 else l[k] for k in PART1 if k.startswith("8"))
    l["10"] = sum(l[k] for k in ("1", "2a", "3", "4", "5", "6", "7")) + l["9"]
    line9_1040 = cents(form1040_other_income, True) + l["10"]
    worksheets = {}
    if educators is not None:
        l["11"] = educator_expenses(educators, filing_status, year=year)
    if se_line13 is not None:
        l["15"] = cents(se_line13)
    if se_health is not None:
        _need(type(se_health) is dict, "se_health must be a mapping.")
    if se_health is not None and "form7206" in se_health:
        _need(year in (2024, 2025), "Form 7206 is built for 2024 and 2025.")
        _need(set(se_health) == {"form7206", "marketplace_premium_tax_credit"},
              "With form7206 give only form7206 and marketplace_premium_tax_credit.")
        l["17"], worksheets["form7206"] = (form7206_2024 if year == 2024 else form7206_2025)(
            se_health["form7206"], schedule1_line15=l["15"], schedule1_line16=l["16"],
            marketplace_premium_tax_credit=se_health["marketplace_premium_tax_credit"])
    elif se_health is not None:
        l["17"] = se_health_insurance(se_health["premiums"], se_health["business_earned_income"],
                                      form7206_case=se_health.get("form7206_case", False))
    l["25"] = sum(l[k] for k in PART2 if k.startswith("24"))
    fe_2555 = l.get("8d", 0) + l.get("24j", 0)     # Form 2555 lines 45 and 50
    if ira is not None:
        _need(type(ira) is dict, "ira must be a mapping.")
        line4 = sum(l[k] for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "23", "25"))
        l["20"], worksheets["ira"] = ira_deduction(
            filing_status, usd(line9_1040), usd(line4), ira["you"], ira.get("spouse"),
            earned_wages=ira["earned_wages"], earned_self_employment=ira["earned_self_employment"],
            mfs_lived_apart=ira.get("mfs_lived_apart", False), pub590a_case=ira.get("pub590a_case", False),
            form2555_lines_45_50=usd(fe_2555) if fe_2555 else None, year=year)
    if student_loan is not None:
        _need(type(student_loan) is dict, "student_loan must be a mapping.")
        line3 = sum(l[k] for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "23", "25"))
        l["21"], worksheets["student_loan"] = student_loan_interest(
            filing_status, student_loan["interest_paid"], usd(line9_1040), usd(line3),
            claimed_as_dependent=student_loan.get("claimed_as_dependent", False),
            foreign_or_puerto_rico_exclusion=student_loan.get("foreign_or_puerto_rico_exclusion", False),
            form2555_8d_24j=usd(fe_2555) if fe_2555 else None, year=year)
    _need(filing_status != "mfs" or not l["21"], "Married filing separately can't deduct student loan interest.")
    l["26"] = sum(l[k] for k in ("11", "12", "13", "14", "15", "16", "17", "18", "19a", "20", "21", "23")) + l["25"]
    return {"lines": {k: usd(v) for k, v in l.items()},
            "worksheets": worksheets,
            "1040_line_candidates": {"8": usd(l["10"]), "9": usd(line9_1040), "10": usd(l["26"])}}
