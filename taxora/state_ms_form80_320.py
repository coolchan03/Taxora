"""Mississippi 2025 Form 80-320, Individual Income Tax Interest and Penalty Worksheet for Forms 80-105 and 80-205.

Source (pinned in data/ms-2025-sources-sha256.json, file 80320258.pdf, Form 80-320-25-8-1-000, Rev. 09/25):
  SHA-256 9c2c621d0a9f8927f0fd71d954a12998f6420af1e1b0f49e3e308d2bdf9ddc78. The worksheet and its
  instructions (80-320-25-8-2-000 and 8-3-000) are in the same pinned PDF.

Computed here (printed line numbers):
  Underestimate of estimated tax, lines 1-11, four installment columns A-D (Apr 15, Jun 15, Sep 15, Jan 15):
    line 1 = entered 2025 Mississippi net income tax liability (Form 80-105 line 20).
    line 2 = line 1 x 80%, rounded to the cent (ROUND_HALF_UP).
    line 3 = entered 2024 Mississippi net income tax liability (Form 80-105 line 21).
    line 4 = lesser of line 2 and line 3.
    line 5 = line 4 / 4 in each column. The instructions do not state a cent-rounding rule, so a
             line 4 that does not divide into four whole-cent installments is refused, not rounded.
    line 6 = entered income tax withheld (column A) and estimated tax paid as of each due date.
    line 7 = carryforward of line 8 from the previous column (column A has none).
    line 8 = line 5 - line 6 + line 7.
    line 9 = months from the due date until paid or the next due date, x 0.5% (1/2% per month). The caller
             enters the months per column; the printed example uses 2, 3, 4 and 3 months (0.010, 0.015,
             0.020, 0.015).
    line 10 = line 8 x line 9 when line 8 is positive, otherwise 0, rounded to the cent.
    line 11 = total of line 10 (columns A-D).
  Liability of $200 or less: the instructions say no underestimate interest is due, so lines 1-11 are zero.
  Line 12 = first-time home buyer penalty = 10% of the entered unqualified withdrawal (Form 80-108 Part V,
             Schedule N line 2, which is not pinned here and is therefore entered, not computed).
  Late filing, lines 13-14: line 13 = entered balance due (Form 80-105 line 35). Line 14 = line 13 x the lesser
             of 5% per month (entered months late, counted from October 15) or 25%.
  Late payment, lines 15-18: line 15 = the same balance due. Line 16 = line 15 x 0.5% per month (entered months
             from April 15). Line 17 = line 15 x the lesser of 0.5% per month or 25%. Line 18 = lines 16 + 17.
  Line 19 = line 11 + line 12 + line 14 + line 18.

Readings chosen (review before relying on them):
  * Line 14 says both "not to exceed 25%" and "minimum $100". When the 25% cap is below $100 (a balance due
    under $400 with late months) the two rules conflict, so the request is refused rather than picked silently.
  * Penalties on lines 12-18 are computed independently of the $200 underestimate threshold. The instructions
    say "do not complete the remainder of this form" at that threshold; that wording is read as limited to the
    underestimate lines. Reviewer to confirm.
  * Simple (not compounded) monthly rates, as the printed lines state.

Refused (fail closed), each with an explicit message:
  * The farming or fishing exception (gross income two-thirds from farming or fishing).
  * The "filing requirements met after due date" exception (its computation is not built).
  * Line 3 equal to zero with line 1 above $200 (the instructions switch line 4 to line 2 only when no estimated
    payments were made, which requires explicit confirmation).
  * Negative money amounts, non-integer or negative month counts, and line 4 that does not split into whole
    cents.
  * Any money field that is missing.

Form 80-108 Schedule N line 2 remains reviewed input. The resident and nonresident
entry engines now supply current liability and balance and route the charges during settlement.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal("0")
CENT = Decimal("0.01")
ONE_HUNDRED = Decimal("100")
TWO_HUNDRED = Decimal("200")
EIGHTY_PERCENT = Decimal("0.80")
HOME_BUYER_RATE = Decimal("0.10")
UNDERESTIMATE_MONTHLY = Decimal("0.005")
LATE_FILING_MONTHLY = Decimal("0.05")
LATE_PAYMENT_MONTHLY = Decimal("0.005")
PENALTY_CAP = Decimal("0.25")
MINIMUM_LATE_FILING = ONE_HUNDRED
FORM_SHA256 = "9c2c621d0a9f8927f0fd71d954a12998f6420af1e1b0f49e3e308d2bdf9ddc78"
COLUMNS = ("A", "B", "C", "D")
DUE_DATES = {"A": "Apr. 15, 2025", "B": "June 15, 2025", "C": "Sept. 15, 2025", "D": "Jan. 15, 2026"}


class MississippiForm80320Error(DiagnosticError):
    default_form = 'Mississippi Form 80-320'
    default_fix = 'Supply the Mississippi Form 80-320 input named in the message, then recalculate.'
    pass


def _cents(value, label, *, nonnegative=True):
    if value is None:
        raise MississippiForm80320Error(f"Missing Form 80-320 input: {label}.")
    try:
        amount = money(str(value))
    except ValueError as exc:
        raise MississippiForm80320Error(f"Invalid Form 80-320 {label}: {exc}") from None
    if nonnegative and amount < ZERO:
        raise MississippiForm80320Error(f"Form 80-320 {label} cannot be negative.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _months(value, label):
    if value is None:
        raise MississippiForm80320Error(f"Missing Form 80-320 input: {label}.")
    if type(value) is not int or value < 0:
        raise MississippiForm80320Error(f"Form 80-320 {label} must be a whole number of months, zero or more.")
    return value


def _round_cent(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _capped_monthly(base, monthly_rate, months):
    """base x min(rate x months, 25%), rounded to the cent. Zero base or zero months gives zero."""
    if base <= ZERO or months == 0:
        return ZERO
    rate = min(monthly_rate * months, PENALTY_CAP)
    return _round_cent(base * rate)


def compute_80_320(*, liability_2025, liability_2024, installments, balance_due,
                   late_filing_months, late_payment_months, unqualified_home_withdrawal=None,
                   farming_or_fishing_exception=False, filed_after_due_exception=False, no_estimates_paid=None):
    """Compute Form 80-320 lines 1-19 using the supplied net tax and balance.

    installments: mapping of columns "A".."D" to {"withheld_or_paid": money, "months": int}.
    Column A's withheld_or_paid is withholding plus any prior-year overpayment credited, as the form says.
    """
    require_state_package("MS")
    if no_estimates_paid is not None and type(no_estimates_paid) is not bool:
        raise MississippiForm80320Error("Confirm whether no 2025 estimate payments were made.")
    if farming_or_fishing_exception:
        raise MississippiForm80320Error("Form 80-320 farming or fishing exception is not built; refused.")
    if filed_after_due_exception:
        raise MississippiForm80320Error("Form 80-320 'filing requirements met after due date' exception is not built; refused.")
    if not isinstance(installments, dict) or set(installments) != set(COLUMNS):
        raise MississippiForm80320Error("Form 80-320 requires installment entries for columns A, B, C and D.")

    line1 = _cents(liability_2025, "line 1 (2025 liability)")
    line3 = _cents(liability_2024, "line 3 (2024 liability)")
    line12_base = _cents(unqualified_home_withdrawal, "unqualified home withdrawal (Schedule N line 2)") \
        if unqualified_home_withdrawal is not None else ZERO
    balance = _cents(balance_due, "balance due (Form 80-105 line 35)")
    late_filing_months = _months(late_filing_months, "late filing months")
    late_payment_months = _months(late_payment_months, "late payment months")

    underestimate = {}
    if line1 <= TWO_HUNDRED:
        for col in COLUMNS:
            underestimate[col] = {"line5": ZERO, "line6": ZERO, "line7": ZERO, "line8": ZERO, "line9": ZERO,
                                  "line10": ZERO, "months": 0}
        line2 = line4 = line11 = ZERO
        threshold_note = "2025 liability is $200 or less; no underestimate interest (lines 1-11 zero)."
    else:
        threshold_note = ""
        line2 = _round_cent(line1 * EIGHTY_PERCENT)
        line4 = min(line2, line3)
        if line3 == ZERO:
            if no_estimates_paid is None:
                raise MississippiForm80320Error("Form 80-320 line 3 is zero. Confirm the no-estimated-payments rule.")
            if no_estimates_paid and line2 > TWO_HUNDRED:
                line4 = line2
        quarter_raw = line4 / Decimal(4)
        if quarter_raw != quarter_raw.quantize(CENT):
            raise MississippiForm80320Error(
                "Form 80-320 line 4 does not split into whole-cent installments (line 5). The instructions give no "
                "rounding rule, so this is refused rather than rounded.")
        quarter = quarter_raw.quantize(CENT)
        line7 = ZERO
        line11 = ZERO
        for col in COLUMNS:
            entry = installments[col]
            if not isinstance(entry, dict) or set(entry) != {"withheld_or_paid", "months"}:
                raise MississippiForm80320Error(f"Form 80-320 column {col} must provide withheld_or_paid and months.")
            paid = _cents(entry["withheld_or_paid"], f"column {col} line 6")
            if no_estimates_paid and col != "A" and paid:
                raise MississippiForm80320Error("Column payment conflicts with no estimated payments.")
            months = _months(entry["months"], f"column {col} months")
            line8 = quarter - paid + line7
            rate = UNDERESTIMATE_MONTHLY * months
            line10 = ZERO if line8 <= ZERO else _round_cent(line8 * rate)
            underestimate[col] = {"line5": quarter, "line6": paid, "line7": line7, "line8": line8,
                                  "line9": rate, "line10": line10, "months": months}
            line11 += line10
            line7 = line8

    line12 = _round_cent(line12_base * HOME_BUYER_RATE)

    if balance <= ZERO or late_filing_months == 0:
        line14 = ZERO
    else:
        pct = min(LATE_FILING_MONTHLY * late_filing_months, PENALTY_CAP)
        if balance * PENALTY_CAP < MINIMUM_LATE_FILING:
            raise MississippiForm80320Error(
                "Form 80-320 line 14: the $100 minimum and the 25% cap conflict for this balance (a balance under "
                "$400 with late months). The instructions do not settle which applies; refused for reviewer decision.")
        line14 = max(MINIMUM_LATE_FILING, _round_cent(balance * pct))

    line16 = ZERO if balance <= ZERO else _round_cent(balance * LATE_PAYMENT_MONTHLY * late_payment_months)
    line17 = _capped_monthly(balance, LATE_PAYMENT_MONTHLY, late_payment_months)
    line18 = line16 + line17
    line19 = line11 + line12 + line14 + line18

    return {
        "form": "Mississippi Form 80-320 (resident line set)",
        "tax_year": 2025,
        "threshold_note": threshold_note,
        "line1": line1,
        "line2": line2,
        "line3": line3,
        "line4": line4 if line1 > TWO_HUNDRED else ZERO,
        "installments": underestimate,
        "line11": line11,
        "line12": line12,
        "line13": balance,
        "line14": line14,
        "line15": balance,
        "line16": line16,
        "line17": line17,
        "line18": line18,
        "line19": line19,
        "due_dates": DUE_DATES,
        "source_hashes": {"form_80_320_2025": FORM_SHA256},
    }
