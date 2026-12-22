"""Form 8863, Education Credits (American Opportunity and Lifetime Learning Credits), 2024, 2025 and 2026.

The 2024 printed form and instructions (f8863--2024.pdf, sha256
71644cc3a12e89dec7f52d6fe89093cb1b4f77cb83c5c692241d3183ed3a4998, and i8863--2024.pdf,
sha256 8b0e0fa846888e3d8482d2501ca4504b9aaa176881a06a8beabd8a6d370b0be7) use the same
limits and worksheet lines as 2025 ($180,000 / $90,000 phase-out ends, $20,000 / $10,000
ranges, $4,000 AOC cap with 100% of the first $2,000 and 25% of the next $2,000, LLC 20% of
up to $10,000, 40% refundable AOC, Schedule 3 lines 1, 2, 6d and 6l on the Credit Limit
Worksheet).

2025 sources:
- printed 2025 Form 8863, f8863--2025.pdf (irs.gov/pub/irs-prior): Part I lines 1-8, Part II lines
  9-19, Part III lines 23-31 ($180,000 / $90,000 phase-out ends, $20,000 / $10,000 ranges, AOC
  $4,000 cap with 100% of the first $2,000 and 25% of the next $2,000, LLC 20% of up to $10,000,
  40% refundable AOC).
- 2025 Instructions for Form 8863, i8863--2025.pdf: the Credit Limit Worksheet for line 19 (lines
  1-7, Schedule 3 lines 1, 2, 6d and 6l come first), married filing separately can't claim either
  credit, and the line 7 rule for filers under age 24 who can't take the refundable part.

Adjusted qualified education expenses (lines 27 and 31) and the Part III eligibility answers
(lines 23-26) are reviewed caller inputs. MAGI other than Form 1040 line 11b (Form 2555, Form 4563,
Puerto Rico exclusions, Pub. 970) is refused. Lines 6 and 17 are rounded to three places, half up
("at least three places"); money products are rounded half up to the cent. Int cents throughout.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided

LIMIT = {"mfj": (18_000_000, 2_000_000)}
for _s in ("single", "hoh", "qss"):
    LIMIT[_s] = (9_000_000, 1_000_000)
AOC_CAP, AOC_FULL = 400_000, 200_000
LLC_CAP = 1_000_000
AOC_QUESTIONS = ("line23_aoc_claimed_4_prior_years", "line24_half_time_degree_program",
                 "line25_completed_first_4_years", "line26_drug_felony")


def _need(ok, message):
    if not ok:
        raise guided("Form 8863", "Education credit inputs",
            message,
            "Correct the student or education credit entry this message names, then recompute.")


def _ratio(line4, line5):
    """Lines 6 and 17: 1.000 when line 4 >= line 5, else the quotient to three places, as thousandths."""
    return 1000 if line4 >= line5 else rate(line4, 1000, line5)


def _student(s):
    _need(type(s) is dict and s.get("credit") in ("aoc", "llc"), "Each student needs credit 'aoc' or 'llc'.")
    if s["credit"] == "llc":
        return 0, cents(s["expenses"]), {"31": usd(cents(s["expenses"]))}
    answers = s.get("answers")
    _need(type(answers) is dict and set(answers) == set(AOC_QUESTIONS)
          and all(type(v) is bool for v in answers.values()), "Answer Form 8863 lines 23-26 for an AOC student.")
    eligible = (not answers["line23_aoc_claimed_4_prior_years"] and answers["line24_half_time_degree_program"]
                and not answers["line25_completed_first_4_years"] and not answers["line26_drug_felony"])
    _need(eligible, "Part III lines 23-26 rule out the American opportunity credit; use line 31 (LLC).")
    l27 = min(cents(s["expenses"]), AOC_CAP)
    l28 = max(0, l27 - AOC_FULL)
    l29 = rate(l28, 25, 100)
    l30 = l27 if l28 == 0 else AOC_FULL + l29
    return l30, 0, {"27": usd(l27), "28": usd(l28), "29": usd(l29), "30": usd(l30)}


def form8863(filing_status, *, magi, students, form1040_line18, schedule3_priority="0",
             no_refundable_aoc=False, magi_adjusted=False, tax_year=2025):
    """Form 8863 (2024, 2025 or 2026). `magi` is Form 1040 line 11b; `schedule3_priority` is Schedule 3 lines 1, 2,
    6d and 6l added together (Credit Limit Worksheet line 5); `no_refundable_aoc` is the line 7 box
    (under age 24 and meeting the instructions' conditions)."""
    _need(type(tax_year) is int and tax_year in (2024, 2025, 2026),
          "Form 8863 rules are built for 2024, 2025 and 2026 only.")
    _need(filing_status != "mfs", "Married filing separately can't claim an education credit.")
    _need(filing_status in LIMIT, "Unsupported filing status.")
    _need(not magi_adjusted, "With Form 2555, Form 4563 or excluded Puerto Rico income, figure MAGI with Pub. 970.")
    _need(type(students) in (list, tuple) and students, "List each student's Part III.")
    top, span = LIMIT[filing_status]
    per, aoc_total, llc_total = [], 0, 0
    for s in students:
        a, b, lines = _student(s)
        aoc_total += a
        llc_total += b
        per.append(lines)
    m = cents(magi, True)
    l = {"1": aoc_total, "2": top, "3": m, "4": max(0, top - m), "5": span}
    skipped = []
    if l["4"] == 0 or aoc_total == 0:
        l["6"], l["7"], l["8"] = 0, 0, 0
    else:
        l["6"] = _ratio(l["4"], span)
        l["7"] = rate(aoc_total * l["6"], 1, 1000)
        l["8"] = 0 if no_refundable_aoc else rate(l["7"], 40, 100)
    if no_refundable_aoc:
        skipped.append("8")
    l["9"] = l["7"] - l["8"]
    l["10"] = llc_total
    if llc_total == 0:
        skipped += ["11", "12", "13", "14", "15", "16", "17"]
        l["18"] = 0
    else:
        l["11"] = min(llc_total, LLC_CAP)
        l["12"] = rate(l["11"], 20, 100)
        l["13"], l["14"] = top, m
        l["15"] = max(0, top - m)
        if l["15"] == 0:
            skipped += ["16", "17"]
            l["18"] = 0
        else:
            l["16"] = span
            l["17"] = _ratio(l["15"], span)
            l["18"] = rate(l["12"] * l["17"], 1, 1000)
    w = {"1": l["18"], "2": l["9"]}
    w["3"] = w["1"] + w["2"]
    w["4"] = cents(form1040_line18)
    w["5"] = cents(schedule3_priority)
    w["6"] = max(0, w["4"] - w["5"])
    w["7"] = min(w["3"], w["6"])
    l["19"] = w["7"]
    fmt = {k: (f"{v // 1000}.{v % 1000:03d}" if k in ("6", "17") else usd(v)) for k, v in l.items()}
    return {"tax_year": tax_year, "lines": fmt, "students": per, "skipped_lines": skipped,
            "credit_limit_worksheet": {k: usd(v) for k, v in w.items()},
            "line_candidates": {"1040.29": usd(l["8"]), "schedule3.3": usd(l["19"])}}
