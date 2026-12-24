"""2026 Estimated Tax Worksheet (Form 1040-ES), lines 1-15.

Source (official IRS text, irs.gov/pub/irs-pdf/f1040es.pdf, the 2026 package;
sha256 396ffad25baa737b33a67d27624f7444be3ac4e7245d287aebe5f89864f90b54):
  the 2026 Estimated Tax Worksheet lines 1-15; the 2026 Tax Rate Schedules (X, Y-1, Y-2, Z)
  for line 4; line 12a at 90% (66 2/3% for farming and fishing); "Line 12b. Prior year's tax":
  110% of the 2025 tax when 2025 AGI was over $150,000 ($75,000 if married filing separately
  for 2026), unless at least two-thirds of 2025 gross income was from farming or fishing; no
  line 12b when no 2025 return was filed or the 2025 tax year was under 12 months (line 12c is
  then line 12a); lines 14a and 14b (no payments needed when 14a is zero or less or 14b is
  under $1,000); line 15, one quarter of line 14a less any 2025 overpayment applied.

Entered, as the worksheet asks for estimates or for figures from other worksheets: expected AGI,
deductions (lines 2a-2c), AMT, credits, self-employment tax (its own worksheet), other taxes,
refundable credits, the 2025 tax "figured" per the instructions (Form 1040 line 24 less the
listed items, or the joint and separate allocation when the filing status changes), and
withholding. Refused: qualified dividends or net capital gain, and foreign earned income
(line 4 then follows Pub. 505's worksheet, not built here). Each step rounds half up to cents.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
STATUS_KEY = {"single": "single", "mfj": "mfj", "qss": "mfj", "mfs": "mfs", "hoh": "hoh"}
RATES_2026 = {
    "single": ((0, "0", "0.10"), (12400, "1240", "0.12"), (50400, "5800", "0.22"),
               (105700, "17966", "0.24"), (201775, "41024", "0.32"), (256225, "58448", "0.35"),
               (640600, "192979.25", "0.37")),
    "hoh": ((0, "0", "0.10"), (17700, "1770", "0.12"), (67450, "7740", "0.22"),
            (105700, "16155", "0.24"), (201750, "39207", "0.32"), (256200, "56631", "0.35"),
            (640600, "191171", "0.37")),
    "mfj": ((0, "0", "0.10"), (24800, "2480", "0.12"), (100800, "11600", "0.22"),
            (211400, "35932", "0.24"), (403550, "82048", "0.32"), (512450, "116896", "0.35"),
            (768700, "206583.50", "0.37")),
    "mfs": ((0, "0", "0.10"), (12400, "1240", "0.12"), (50400, "5800", "0.22"),
            (105700, "17966", "0.24"), (201775, "41024", "0.32"), (256225, "58448", "0.35"),
            (384350, "103291.75", "0.37")),
}


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing 2026 Estimated Tax Worksheet entry: {label}.")
    v = money(str(value))
    if v < 0 and not signed:
        raise ValueError(f"2026 Estimated Tax Worksheet {label} can't be negative.")
    return v


def _r(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def tax_2026(filing_status, amount):
    """Line 4 from the 2026 Tax Rate Schedules printed in the 2026 Form 1040-ES package."""
    if filing_status not in STATUS_KEY:
        raise ValueError(f"Unknown filing status {filing_status!r}.")
    if amount <= 0:
        return ZERO
    for over, base, rate in reversed(RATES_2026[STATUS_KEY[filing_status]]):
        if amount > over:
            return _r(money(base) + Decimal(rate) * (amount - over))
    return ZERO


def estimated_tax_2026(*, filing_status, expected_agi, deductions, qbi_deduction="0",
                       schedule1a_deduction="0", amt="0", other_line6_taxes="0", credits="0",
                       self_employment_tax="0", other_taxes="0", refundable_credits="0",
                       prior_year_tax=None, prior_year_agi=None, farmer_or_fisher=False,
                       withholding="0", overpayment_applied="0",
                       qualified_dividends_or_capital_gain=False, foreign_earned_income=False):
    """The 2026 Estimated Tax Worksheet, lines 1-15.

    prior_year_tax: the 2025 tax figured per the Line 12b instructions; None when no 2025 return
    was filed or the 2025 tax year was under 12 months. prior_year_agi: the 2025 AGI, for the
    110% rule. farmer_or_fisher: at least two-thirds of gross income from farming or fishing
    (66 2/3% on line 12a; no 110% rule).
    """
    if qualified_dividends_or_capital_gain or foreign_earned_income:
        raise ValueError("Line 4 with qualified dividends, net capital gain or foreign earned "
                         "income follows Pub. 505's worksheet, which isn't built; refused.")
    if type(farmer_or_fisher) is not bool:
        raise ValueError("farmer_or_fisher must be True or False.")
    w = {"1": _amt("line 1 (expected AGI)", expected_agi, signed=True),
         "2a": _amt("line 2a (deductions)", deductions),
         "2b": _amt("line 2b (QBI deduction)", qbi_deduction),
         "2c": _amt("line 2c (Schedule 1-A)", schedule1a_deduction)}
    w["2d"] = w["2a"] + w["2b"] + w["2c"]
    w["3"] = w["1"] - w["2d"]
    w["4"] = tax_2026(filing_status, w["3"])
    w["5"] = _amt("line 5 (AMT)", amt)
    w["6"] = w["4"] + w["5"] + _amt("other line 6 taxes", other_line6_taxes)
    w["7"] = _amt("line 7 (credits)", credits)
    w["8"] = max(w["6"] - w["7"], ZERO)
    w["9"] = _amt("line 9 (self-employment tax)", self_employment_tax)
    w["10"] = _amt("line 10 (other taxes)", other_taxes)
    w["11a"] = w["8"] + w["9"] + w["10"]
    w["11b"] = _amt("line 11b (refundable credits)", refundable_credits)
    w["11c"] = max(w["11a"] - w["11b"], ZERO)
    pct = Decimal(2) / Decimal(3) if farmer_or_fisher else Decimal("0.90")
    w["12a"] = _r(w["11c"] * pct)
    if prior_year_tax is None:
        w["12b"] = None
        w["12c"] = w["12a"]
    else:
        tax25 = _amt("2025 tax (line 12b)", prior_year_tax)
        high = False
        if not farmer_or_fisher:
            agi25 = _amt("2025 AGI", prior_year_agi, signed=True)
            limit = Decimal("75000") if filing_status == "mfs" else Decimal("150000")
            high = agi25 > limit
        w["12b"] = _r(tax25 * Decimal("1.10")) if high else tax25
        w["12b_110_percent"] = high
        w["12c"] = min(w["12a"], w["12b"])
    w["13"] = _amt("line 13 (withholding)", withholding)
    w["14a"] = w["12c"] - w["13"]
    if w["14a"] <= 0:
        w.update({"required": False, "reason": "line 14a is zero or less", "15": ZERO})
        return w
    w["14b"] = w["11c"] - w["13"]
    if w["14b"] < 1000:
        w.update({"required": False, "reason": "line 14b is less than $1,000", "15": ZERO})
        return w
    w["required"] = True
    w["15"] = max(_r(w["14a"] / 4) - _amt("2025 overpayment applied", overpayment_applied),
                  ZERO)
    return w
