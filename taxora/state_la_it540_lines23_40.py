"""Louisiana IT-540 (2025) Lines 23A through 47: use tax, payments, overpayment, penalties and amount due.

Pinned to the printed 2025 sources (sha256 in data/la-2025-sources-sha256.json):
- IT-540 form IT540WEB-BC-2025-F.pdf: line labels for Lines 22-47.
- IT-540 instructions IT540i-WEB-2025-Revised-7-26.pdf, pages 2-3 (Lines 22-38, Consumer Use Tax Worksheet)
  and page 14 (Lines 33, 39, 43-46 and the Interest and Delinquent penalty worksheets).

Built:
- Line 23A worksheet: taxable out-of-state purchases x 9 percent (La. R.S. 47:302(K), printed on the
  Consumer Use Tax Worksheet), rounded half-up to the cent. Line 23A is the worksheet result.
- Line 24 = Line 22 + Line 23A + Line 23B.
- Line 25 = Line 20 (entered from the settlement module, not recomputed).
- Line 31 = Lines 25 through 30.
- Line 32 (overpayment): if Line 31 > Line 24, Line 31 - Line 24; otherwise zero.
- Line 34: if Line 32 > Line 33, Line 32 - Line 33; otherwise zero.
- Line 36 = Line 34 - Line 35; Line 38 = Line 36 - Line 37.
- Line 39 (amount owed): if Line 24 > Line 31, Line 24 - Line 31. If Line 33 > Line 32 (the underpayment
  penalty exceeds the overpayment), Line 33 - Line 32. Otherwise zero.
- Line 47 = Lines 39 through 46 added.

Reading chosen, where the instructions are not explicit:
- The printed Line 32 text says "Otherwise, go to Line 39" and the Line 33 instruction says to enter zero on
  Lines 32 through 38 when Line 31 is less than Line 24. A nonzero Line 33 is therefore refused unless Line 31
  is greater than Line 24 (the penalty only applies to an overpayment on this form; a balance due is penalized
  on Line 46).
- Line 39 and Lines 40-42 are added by Line 47 ("Add Lines 39 through 46"), so the donations on Lines 40-42
  increase the amount due.

Entered, not computed (reviewed amounts from their own worksheets or schedules):
- Line 23B: road usage fee from Form R-19000A, Schedule A (not pinned in this workspace). Entry only.
- Line 33 and Line 46: underpayment penalty from Form R-210R, Line 19 (not pinned). Entry only.
- Line 35: total donations from Schedule D, Line 14 (Schedule D not built). Capped at Line 34.
- Lines 40-42: additional donations (entry only, no worksheet).
- Line 43: interest from the Interest Calculation Worksheet, Line 5. The daily rate comes from Form R-1111, which
  is not pinned, so the worksheet is not computed.
- Line 44: delinquent filing penalty from the Delinquent Filing Penalty Calculation Worksheet, Line 3. Entry only.
  The worksheet needs the number of 30-day periods late and the LDR receipt date. Not computed.
- Line 45: delinquent payment penalty from the Delinquent Payment Penalty Calculation Worksheet, Line 7. Entry only.
  Not computed for the same reason.
- Line 37: amount of Line 36 credited to 2026. Entry, capped at Line 36.

Not built: Form R-19000A (Line 23B), Form R-210R (Lines 33 and 46), Form R-1111 interest, the delinquent filing
and payment worksheets, Schedule D, the refund direct-deposit boxes (Line 38 box), Form R-5629 for alcoholic
beverages and tobacco, and Form R-1035.

Refused: negative or non-cent amounts, Line 35 above Line 34, Line 37 above Line 36, nonzero Line 33 when Line 31
is not greater than Line 24, and any call without reviewed=True. Every public function requires the LA release
gate (`require_state_package("LA")`).
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

YEAR = 2025
USE_TAX_RATE = Decimal("0.09")
CENT = Decimal("0.01")
IT540_LINES_23_47_SOURCES = (
    "IT-540 form 2025 (IT540WEB-BC-2025-F.pdf), Lines 22-47",
    "IT-540 instructions 2025 (IT540i-WEB-2025-Revised-7-26.pdf), pages 2-3 and 14",
)


class LaLinesInvalidInput(DiagnosticError):
    """An input is missing, malformed, negative or outside the printed domain."""
    default_form = 'Louisiana IT-540'
    default_fix = 'Enter the Louisiana IT-540 line named in the message as dollars and cents, then recalculate.'


def _amount(line, value):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise LaLinesInvalidInput(f"Louisiana IT-540 {line} must be a dollar amount (int or Decimal).")
    dec = Decimal(value)
    if dec != dec.quantize(CENT):
        raise LaLinesInvalidInput(f"Louisiana IT-540 {line} must be an amount to the cent.")
    if dec < 0:
        raise LaLinesInvalidInput(f"Louisiana IT-540 {line} cannot be negative; enter reviewed amounts only.")
    return dec.quantize(CENT)


def _require_reviewed(reviewed):
    if reviewed is not True:
        raise LaLinesInvalidInput("Louisiana IT-540 Lines 23-47 inputs must be reviewed (reviewed=True).")


def use_tax_worksheet(*, taxable_purchases, reviewed=False):
    """Consumer Use Tax Worksheet (IT-540 instructions, Line 23A): taxable purchases x 9 percent.

    Returns Line 23A. Rounded half-up to the cent. A zero-purchase worksheet returns 0.00.
    The 9 percent rate is printed on the worksheet under La. R.S. 47:302(K) and includes the 4 percent
    distributed to local governments. Purchases reported on Form R-1035 or for a business are excluded by
    the caller, as the instructions require.
    """
    require_state_package("LA")
    _require_reviewed(reviewed)
    purchases = _amount("Line 23A worksheet line 1 (taxable purchases)", taxable_purchases)
    return (purchases * USE_TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)


def it540_lines_23_to_47(*, line20, line22, line23a, line23b=0, line26=0, line27=0, line28=0, line29=0,
                         line30=0, line33=0, line35=0, line37=0, line40=0, line41=0, line42=0,
                         line43=0, line44=0, line45=0, line46=0, reviewed=False):
    """Compute IT-540 Lines 24 through 47 (2025) from reviewed line amounts.

    Inputs: Line 20 (from the settlement module, Line 25), Line 22 (settlement module), Line 23A (use tax
    worksheet result), and the entered amounts listed in the module docstring. Returns a dict keyed by
    line number (strings), plus "sources" and "refused".
    Lines 23B, 26-30, 33, 35, 37, 40-46 are reviewed inputs and are not recomputed here.
    """
    require_state_package("LA")
    _require_reviewed(reviewed)
    l20 = _amount("Line 20", line20)
    l22 = _amount("Line 22", line22)
    l23a = _amount("Line 23A", line23a)
    l23b = _amount("Line 23B (entered from Form R-19000A)", line23b)
    l26 = _amount("Line 26 (Schedule I line 6)", line26)
    l27 = _amount("Line 27 (withholding)", line27)
    l28 = _amount("Line 28 (credit carried forward from 2024)", line28)
    l29 = _amount("Line 29 (estimated payments)", line29)
    l30 = _amount("Line 30 (extension payment)", line30)
    l33 = _amount("Line 33 (underpayment penalty, Form R-210R)", line33)
    l35 = _amount("Line 35 (total donations from Schedule D line 14)", line35)
    l37 = _amount("Line 37 (credit to 2026)", line37)
    l40 = _amount("Line 40 (additional donation)", line40)
    l41 = _amount("Line 41 (additional donation)", line41)
    l42 = _amount("Line 42 (additional donation)", line42)
    l43 = _amount("Line 43 (interest, Interest Calculation Worksheet line 5)", line43)
    l44 = _amount("Line 44 (delinquent filing penalty, worksheet line 3)", line44)
    l45 = _amount("Line 45 (delinquent payment penalty, worksheet line 7)", line45)
    l46 = _amount("Line 46 (underpayment penalty, Form R-210R)", line46)

    l24 = l22 + l23a + l23b
    l25 = l20
    l31 = l25 + l26 + l27 + l28 + l29 + l30

    zero = Decimal("0.00")
    if l31 > l24:
        l32 = l31 - l24
    else:
        l32 = zero
        if l33 != zero:
            raise LaLinesInvalidInput(
                "Louisiana IT-540 Line 33 must be zero unless Line 31 is greater than Line 24 "
                "(instructions: zeros on Lines 32 through 38 otherwise).")

    if l32 > l33:
        l34 = l32 - l33
    else:
        l34 = zero

    if l35 > l34:
        raise LaLinesInvalidInput("Louisiana IT-540 Line 35 (donations) cannot be greater than Line 34.")
    l36 = l34 - l35
    if l37 > l36:
        raise LaLinesInvalidInput("Louisiana IT-540 Line 37 (credit to 2026) cannot be greater than Line 36.")
    l38 = l36 - l37

    if l24 > l31:
        l39 = l24 - l31
    elif l33 > l32:
        l39 = l33 - l32
    else:
        l39 = zero

    l47 = l39 + l40 + l41 + l42 + l43 + l44 + l45 + l46

    return {
        "23A": l23a, "23B": l23b, "24": l24, "25": l25, "26": l26, "27": l27, "28": l28, "29": l29,
        "30": l30, "31": l31, "32": l32, "33": l33, "34": l34, "35": l35, "36": l36, "37": l37,
        "38": l38, "39": l39, "40": l40, "41": l41, "42": l42, "43": l43, "44": l44, "45": l45,
        "46": l46, "47": l47,
        "refused": (
            "Line 23B road usage fee computation (Form R-19000A not pinned)",
            "Line 33 and Line 46 underpayment penalty (Form R-210R not pinned)",
            "Line 43 interest worksheet (Form R-1111 not pinned)",
            "Lines 44 and 45 delinquent penalty worksheets (dates and 30-day periods not entered)",
            "Line 35 Schedule D (not built)",
        ),
        "sources": IT540_LINES_23_47_SOURCES,
    }
