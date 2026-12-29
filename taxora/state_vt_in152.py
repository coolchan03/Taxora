"""Vermont 2025 Worksheet IN-152, underpayment of estimated individual income tax.

Official pinned sources (references/state-local/US-VT/2025/, SHA-256 in data/vt-2025-sources-sha256.json;
tax.vermont.gov): IN-152-2025.pdf (Rev. 10/25), IN-111-Instr-2025.pdf line 31, and 32 V.S.A. 5851, 5852 and 5854.

Worksheet lines (four quarterly columns: due April 15, June 15 and Sept. 15, 2025 and Jan. 15, 2026):
  1  = 90% of 2025 Vermont tax minus credits (IN-111 line 20 minus line 26c)
  2  = 100% of 2024 Vermont tax minus credits (only when the prior year return meets 32 V.S.A. 5851(2)(B):
       a 12-month year and a return was filed)
  3  = lesser of line 1 or line 2 (line 1 when no 2024 amount is supplied)
  4  = line 3 x 25% each quarter
  5a = (IN-111 lines 26a + 26d + 26e) x 25% each quarter
  5b = 2024 carryforward and 2025 estimated payments made by the due date
  5c = line 5a + line 5b, not more than line 4; any excess carries to the next quarter
  6  = line 4 - line 5c, not below zero
  7  = date full payment was made or April 15, 2026, whichever is earlier
  8a = days after the due date to line 7, or Jan. 1, 2026, whichever is earlier
  8b = days from Jan. 1, 2026 to line 7, or April 15, 2026 (4th quarter: from Jan. 15, 2026)
  9a = 8a / 365 x 8.50% x line 6;  9b = 8b / 365 x 7.75% x line 6;  10 = 9a + 9b
  11 = total interest
  12 = months from the due date to line 7 (a portion of a month counts as a whole month)
  13 = 12 x 1% x line 6
  14 = total penalty;  15 = total interest and penalty

De minimis: 32 V.S.A. 5854(b)(1) gives no interest or penalty when the tax shown on the return, reduced by the
amount withheld for the year, is less than $500 (and 5854(b)(2) when the prior 12-month year had no tax liability).
Amounts are rounded half-up to the cent. Farmers and fishers are excepted by 32 V.S.A. 5852(a); do not use this
worksheet for them. Worksheet IN-152A (federal annualized income installment method) is not built.
Refused: unreviewed input, negative amounts, bad dates, an estimated payment or date list that is not four items,
unknown quarter names, and a payment date before April 15, 2025.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.entry_state_tables import record
from taxora.money import CENT, arithmetic_context, money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
_DUE = (date(2025, 4, 15), date(2025, 6, 15), date(2025, 9, 15), date(2026, 1, 15))
_QUARTERS = ("q1", "q2", "q3", "q4")
_DEFAULT_DATE = date(2026, 4, 15)
_RATE_2025 = Decimal("0.085")
_RATE_2026 = Decimal("0.0775")

VERIFICATION = "Official pinned 2025 Vermont Worksheet IN-152 and IN-111 instructions (tax.vermont.gov); 32 V.S.A. 5851, 5852, 5854."
SOURCES = ("https://tax.vermont.gov/sites/tax/files/documents/IN-152-2025.pdf",
           "https://tax.vermont.gov/sites/tax/files/documents/IN-111-Instr-2025.pdf")

ENTRY_TABLES = {
    "estimated_payments": record(("q1", "Quarter 1: paid by April 15, 2025"),
                                 ("q2", "Quarter 2: paid by June 15, 2025"),
                                 ("q3", "Quarter 3: paid by Sept. 15, 2025"),
                                 ("q4", "Quarter 4: paid by Jan. 15, 2026")),
    "payment_dates": record(("q1", "Quarter 1: date full payment was made (YYYY-MM-DD)"),
                            ("q2", "Quarter 2: date full payment was made (YYYY-MM-DD)"),
                            ("q3", "Quarter 3: date full payment was made (YYYY-MM-DD)"),
                            ("q4", "Quarter 4: date full payment was made (YYYY-MM-DD)")),
}
ENTRY_CAPTIONS = {
    "tax_minus_credits": "Line 1 basis: 2025 Form IN-111 line 20 minus line 26c",
    "withholding_total": "Lines 5a basis: IN-111 line 26a + 26d + 26e",
    "prior_year_tax_minus_credits": "Line 2: 2024 Form IN-111 line 20 minus line 26c (leave blank if no 2024 return)",
    "estimated_payments": "Line 5b: 2025 estimated payments made by each due date",
    "carryforward": "Line 5b: 2024 overpayment credited to 2025 (first quarter)",
    "payment_dates": "Line 7: date the full balance was paid (blank means April 15, 2026)",
}


def _cents(label, value):
    """Exact cents rounded half-up from text, int or Decimal; finite and not negative."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise refuse("State VT IN-152", label, f"Vermont IN-152 {label} must be finite.", "Enter a finite amount.")
        out = value.quantize(CENT, rounding=ROUND_HALF_UP)
    else:
        out = money(value)
    if out < 0:
        raise refuse("State VT IN-152", label, f"Vermont IN-152 {label} cannot be negative.", "Enter zero or a positive amount.")
    return ZERO if out == 0 else out


def _quarters(value, label, *, amounts):
    """Four values as a list; None means zero (amounts) or the default date."""
    if value is None:
        return [ZERO] * 4 if amounts else [_DEFAULT_DATE] * 4
    if isinstance(value, dict):
        unknown = sorted(set(value) - set(_QUARTERS))
        if unknown:
            raise refuse("State VT IN-152", label, f"Vermont IN-152 {label} has no quarter {unknown[0]!r}.", "Use q1, q2, q3 and q4.")
        raw = [value.get(q, "") for q in _QUARTERS]
    elif isinstance(value, (list, tuple)):
        if len(value) != 4:
            raise refuse("State VT IN-152", label, f"Vermont IN-152 {label} needs four quarterly amounts.", "Enter all four quarters.")
        raw = list(value)
    else:
        raise refuse("State VT IN-152", label, f"Vermont IN-152 {label} must be a list of four amounts.", "Enter all four quarters.")
    if amounts:
        return [_cents(label, item or "0") for item in raw]
    out = []
    for item in raw:
        if item in (None, ""):
            out.append(_DEFAULT_DATE)
            continue
        if isinstance(item, date):
            day = item
        elif isinstance(item, str):
            try:
                day = date.fromisoformat(item.strip())
            except ValueError:
                raise refuse("State VT IN-152", label, f"Vermont IN-152 {label}: {item!r} is not a date (YYYY-MM-DD).",
                             "Enter the date as YYYY-MM-DD.") from None
        else:
            raise refuse("State VT IN-152", label, f"Vermont IN-152 {label}: use a date (YYYY-MM-DD).", "Enter the date as YYYY-MM-DD.")
        if day < _DUE[0]:
            raise refuse("State VT IN-152", label, f"Vermont IN-152 {label}: {day.isoformat()} is before April 15, 2025.",
                         "Enter a 2025 or 2026 payment date.")
        out.append(min(day, _DEFAULT_DATE))          # the worksheet uses April 15, 2026 or earlier
    return out


def _months(due, paid):
    """Whole or partial calendar months from the due date to the payment date."""
    if paid <= due:
        return 0
    months = (paid.year - due.year) * 12 + (paid.month - due.month)
    if paid.day > due.day:
        months += 1
    return max(1, months)


def compute_in152(*, tax_minus_credits, withholding_total="0", prior_year_tax_minus_credits=None,
                  estimated_payments=None, carryforward="0", payment_dates=None, reviewed=False):
    """Worksheet IN-152 lines 1-15 and the four quarterly columns."""
    require_state_package("VT")
    if not reviewed:
        raise refuse("State VT IN-152", "n/a", "Vermont IN-152 input must be reviewed.", "Review the worksheet inputs first.")
    tax = _cents("2025 tax minus credits", tax_minus_credits)
    withheld = _cents("withholding, real estate withholding and entity payments", withholding_total)
    carry = _cents("2024 carryforward", carryforward)
    line1 = (tax * Decimal("0.90")).quantize(CENT, rounding=ROUND_HALF_UP)
    if prior_year_tax_minus_credits is None:
        line2, line3 = None, line1
    else:
        line2 = _cents("2024 tax minus credits", prior_year_tax_minus_credits)
        line3 = min(line1, line2)
    line4 = (line3 * Decimal("0.25")).quantize(CENT, rounding=ROUND_HALF_UP)
    line5a = (withheld * Decimal("0.25")).quantize(CENT, rounding=ROUND_HALF_UP)
    paid = _quarters(estimated_payments, "estimated payments", amounts=True)
    paid[0] += carry
    dates = _quarters(payment_dates, "payment dates", amounts=False)
    de_minimis = (tax - withheld) < Decimal("500")
    excess = ZERO
    columns, total_interest, total_penalty = [], ZERO, ZERO
    for i, due in enumerate(_DUE):
        with localcontext(arithmetic_context()):
            line5b = paid[i]
            available = line5a + line5b + excess
            line5c = min(line4, available)
            excess = available - line5c
            line6 = max(ZERO, line4 - line5c)
            paid_date = dates[i]
            end_2025 = min(paid_date, date(2026, 1, 1))
            days_8a = max(0, (end_2025 - due).days)
            start_2026 = date(2026, 1, 15) if i == 3 else date(2026, 1, 1)
            end_2026 = min(paid_date, _DEFAULT_DATE)
            days_8b = max(0, (end_2026 - start_2026).days)
            months = _months(due, paid_date)
            if de_minimis:
                int_a = int_b = interest = penalty = ZERO
            else:
                int_a = (Decimal(days_8a) / Decimal(365) * _RATE_2025 * line6).quantize(CENT, rounding=ROUND_HALF_UP)
                int_b = (Decimal(days_8b) / Decimal(365) * _RATE_2026 * line6).quantize(CENT, rounding=ROUND_HALF_UP)
                interest = int_a + int_b
                penalty = (Decimal(months) * Decimal("0.01") * line6).quantize(CENT, rounding=ROUND_HALF_UP)
            total_interest += interest
            total_penalty += penalty
            columns.append({
                "due_date": due.isoformat(), "line4": line4, "line5a": line5a, "line5b": line5b,
                "line5c": line5c, "line6": line6, "line7": paid_date.isoformat(),
                "line8a": days_8a, "line8b": days_8b, "line9a": int_a, "line9b": int_b, "line10": interest,
                "line12": months, "line13": penalty,
            })
    result = {
        "1": line1, "3": line3, "4": line4, "5a": line5a,
        "columns": columns, "11": total_interest, "14": total_penalty, "15": total_interest + total_penalty,
        "de_minimis": de_minimis, "verification": VERIFICATION, "sources": SOURCES,
    }
    if line2 is not None:
        result["2"] = line2
    return result
