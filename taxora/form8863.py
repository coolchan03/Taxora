"""Form 8863 (2025), American opportunity credit only (Part I and Part III lines 23-30).

Lines follow the printed 2025 Form 8863 (f8863--2025.pdf, Sequence No. 50). One student (the
taxpayer or a claimed dependent) per call. Refused: lifetime learning credit (Part III line 31,
Part II line 10), more than one student, the under-24 refundable rule (caller must answer 'not
applicable' by stating the student is not under 24), any answer that stops the credit (lines
23, 24 'no', 25 'yes', 26 'yes'). Adjusted qualified expenses (line 27) are caller inputs; the
phase-out thresholds (line 2 and line 13) are 90,000 single/HOH and 180,000 joint, and line 5 and
line 16 are 10,000 and 20,000. Nonrefundable part (line 19) is the Credit Limit Worksheet line 7 (taxora/form8863_credit_limit.py);
the caller supplies Form 8863 line 18, Form 1040 line 18 and Schedule 3 lines 1, 2, 6d and 6l. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.form8863_credit_limit import credit_limit


def fmt_money(d):
    return f"{d:.2f}"

ZERO = Decimal("0")


class Form8863Error(ValueError):
    pass


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8863Error(f"Form 8863 {label}: {exc}") from None
    if v < 0:
        raise Form8863Error(f"Form 8863 {label} cannot be negative.")
    return v


def _q2(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def american_opportunity(*, filing_status, magi, expenses, lifetime_line18, form1040_line18,
                         schedule3_1, schedule3_2, schedule3_6d, schedule3_6l,
                         line23_prior_claims, line24_half_time, line25_first_four_years,
                         line26_felony, student_under_24_not_applicable=True):
    """Return printed Form 8863 lines as cent strings: 1, 2, 4, 5, 6, 7, 8, 9, 27-30, 19."""
    if filing_status not in ("single", "hoh", "qss", "mfj", "mfs"):
        raise Form8863Error("Unsupported filing status for Form 8863.")
    if filing_status == "mfs":
        raise Form8863Error("Married filing separately cannot claim the education credit.")
    if line23_prior_claims is not False:
        raise Form8863Error("AOTC claimed for 4 prior years: credit stops (line 23 Yes).")
    if line24_half_time is not True:
        raise Form8863Error("Student not enrolled at least half-time: credit stops (line 24 No).")
    if line25_first_four_years is not False:
        raise Form8863Error("First four years completed before 2025: credit stops (line 25 Yes).")
    if line26_felony is not False:
        raise Form8863Error("Felony drug conviction: credit stops (line 26 Yes).")
    if student_under_24_not_applicable is not True:
        raise Form8863Error("Under-24 refundable rule must be determined by the caller.")

    exp = _amount(expenses, "line 27 adjusted qualified education expenses")
    m = _amount(magi, "line 3 modified AGI")
    line27 = min(exp, Decimal("4000"))
    line28 = max(ZERO, line27 - Decimal("2000"))
    line29 = _q2(line28 * Decimal("0.25"))
    line30 = line27 if line28 == 0 else line29 + Decimal("2000")
    line1 = line30

    threshold = Decimal("180000") if filing_status == "mfj" else Decimal("90000")
    line2 = threshold
    line3 = m
    line4 = max(ZERO, line2 - line3)
    if line4 == 0:
        raise Form8863Error("Modified AGI at or above the phase-out end: no education credit.")
    line5 = Decimal("20000") if filing_status == "mfj" else Decimal("10000")
    line6 = Decimal("1") if line4 >= line5 else (line4 / line5).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    line7 = _q2(line1 * line6)
    line8 = _q2(line7 * Decimal("0.40"))
    line9 = line7 - line8

    # Form 8863 line 19 = Credit Limit Worksheet line 7 (i8863--2025.pdf p.8), with Form 8863 line 18
    # (lifetime learning, supplied explicitly by the caller) and Form 8863 line 9 (this credit).
    wk = credit_limit(line18_lifetime=lifetime_line18, line9_american=fmt_money(line9),
                      form1040_line18=form1040_line18, schedule3_1=schedule3_1,
                      schedule3_2=schedule3_2, schedule3_6d=schedule3_6d, schedule3_6l=schedule3_6l)
    line19 = money(wk["7"])

    fmt = lambda d: f"{d:.2f}"
    return {"1": fmt(line1), "4": fmt(line4), "5": fmt(line5), "6": f"{line6:.3f}",
            "7": fmt(line7), "8": fmt(line8), "9": fmt(line9), "19": fmt(line19),
            "27": fmt(line27), "28": fmt(line28), "29": fmt(line29), "30": fmt(line30)}
