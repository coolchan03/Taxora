"""Philadelphia 2025 Net Profits Tax (NPT) and Business Income & Receipts Tax (BIRT) on the official city forms.

Built from the official 2025 forms pinned in data/pa-2025-sources-sha256.json:
  2025-phila-npt.pdf   (2025 Net Profit Tax 08-13-2025, NPT Pages 1-4: return, Worksheets A-C,
                        Worksheets D/E/K and Extension, Worksheet NR-3)
  2025-phila-birt.pdf  (2025 BIRT Summary Page 07-02-2025 plus Schedules A, B, C-1, D, E and SC)
  2025-phila-birt-npt-general-instructions.pdf (general information, 2025 season, pinned)

Net Profits Tax (NPT page 1; corporations are not subject to NPT):
  Resident lines 1-5: line 2 = line 1 x .037400 (0 when line 1 is a loss); line 4 = line 3 x .01500
  (0 when line 3 is a loss); line 5 = lines 2 + 4. The form says filers not eligible for PA
  Schedule SP are not eligible for income-based taxation (lines 3-4 and 8-9), so a non-zero
  eligible line needs pa_schedule_sp_eligible.
  Non-resident lines 6-10: line 7 = line 6 x .034300 (0 when line 6 is a loss); line 9 = line 8 x
  .01500 (0 when line 8 is a loss); line 10 = lines 7 + 9. Line 11 = lines 5 + 10.
  Line 12 is the lesser of the 60% BIRT credit and line 11: Worksheet K line 1 is the BIRT page 1
  line 1 (income portion of tax), line 2 = 60% of line 1, line 3 = NPT line 11, line 4 = lesser of
  lines 2 and 3. With corporate members, Worksheet D applies the corporate member percentage
  (Worksheet D line 1 / line 2) to Worksheet K line 2: line 6 = line 4 minus line 5 and line 8 is
  the lesser of line 6 and line 11, entered on line 12. Line 13 = line 11 - line 12.
  Line 14a = KOZ credits; line 14b = Worksheet E lines 1-3 (2025 estimated payments, payments with
  an extension, and an overpayment of 2025 BIRT or 2024 NPT applied to this return); line 14c =
  14a + 14b. Line 15 = line 13 - line 14c when positive; line 18 = line 14c - line 13 when positive.
  Line 16 penalty and interest is entered (the form says refer to the web site for the current
  percentage); line 17 = line 15 + line 16. Line 19 = 50% of Worksheet C line 3 (line 11 - line 12,
  not below zero), and the Worksheet C note says no estimated payment is required when that base is
  $100 or less, so line 19 is zero then. Line 20 = line 18 - line 19 when positive, and lines
  21a-21c split line 20: refunded, applied up to the tax due to the 2025 BIRT return, and applied
  to the 2026 NPT.

BIRT (page 1 and Schedules A-E and SC):
  Schedule A (Method I, accounting-system net income): 5 = 1 - 2 - 3 - 4; 7 = 5 - 6; 9 = 7 x
  apportionment factor (Schedule C-1 line 3); 11 = 9 + 10; 14 = 11 - 12 - 13; 15 = 14 x .0571
  (zero when line 14 is a loss). Schedule B (Method II, federal net income): 2a is zero when
  negative; 2f = 1 - 2a - 2b - 2c - 2d - 2e; 2i = 2g / 2h; 2j = 2f x 2i; 3 = 2f - 2j; 5 = 3 - 4;
  7 = 5 x factor; 9 = 7 + 8; 12 = 9 - 10 - 11; 13 = 12 x .0571 (zero when line 12 is a loss).
  Schedule C-1: 3 = line 1 / line 2 (single sales/receipts factor, kept to six decimals).
  Schedule D (gross receipts): 4 = 1 + 2 + 3; 6 = 4 - 5a - 5b - 5c; 8 = 6 - 7a - 7b - 7c - 7d;
  10 = 8 - 9; 11 = 10 x .001410; 12 = Schedule E line 15; 13 = 11 + 12. No negative amounts on
  Schedule D.
  Schedule E (alternate method): manufacturers 3 = 1 - 2, 4 = 3 x .0234; wholesalers 7 = 6a + 6b,
  8 = 5 - 7, 9 = 8 x .0329; retailers 12 = 11a + 11b, 13 = 10 - 12, 14 = 13 x .0078; line 15 =
  lines 4 + 9 + 14. Each tax is zero when its tax base is a loss.
  Schedule SC (special credits): lines 1-7 are the listed credits; line 8 is the total of lines 1
  through 7 (the form text prints "Add Lines 1 through 8", an apparent misprint because line 8 is
  the total itself).
  Page 1: 1 = Schedule B line 13 or Schedule A line 15; 2 = Schedule D line 13; 3 = 1 + 2; 4 =
  Schedule SC line 8 (cannot exceed line 3); 5 = 3 - 4; 6 = mandatory 2026 estimated payment:
  100% of line 3 before credits for a business required to file BIRT in 2022, 2023 or 2024, and
  zero for a first-time filer (2025 general instructions); 7 = 5 + 6; 8 = 2025 estimated and
  extension payments plus an overpayment of 2024 BIRT or 2025 NPT applied here; 9 = 7 - 8 when
  positive; 10 = penalty and interest entered; 11 = 9 + 10. When line 8 is more than line 7, lines
  12a-12c split the overpayment: refunded, applied to the 2025 NPT return, or applied to the 2026
  BIRT.

Amounts are rounded half-up to cents. Refused: unreviewed input, a negative amount where the form
does not allow a loss, a non-zero income-based NPT line without pa_schedule_sp_eligible, a direct
BIRT credit combined with worksheet inputs, a credit above line 11 (NPT) or line 3 (BIRT), and an
overpayment split that does not add to the overpayment. Not built: BIRT-EZ, BIRT-HJ, the BIRT
Schedule LCF acquired-loss computation, the second-year quarterly installment election on BIRT
line 6 (a prior filer pays the full 100% of line 3 there), the NPT Extension worksheet
computation (payments with an extension are entered) and penalties/interest rates (the forms
refer to the city web site).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

NPT_RESIDENT_RATE = Decimal("0.037400")
NPT_NONRESIDENT_RATE = Decimal("0.034300")
NPT_INCOME_RATE = Decimal("0.01500")
NPT_BIRT_CREDIT_RATE = Decimal("0.60")

BIRT_NET_INCOME_RATE = Decimal("0.0571")
BIRT_GROSS_RECEIPTS_RATE = Decimal("0.001410")
BIRT_MANUFACTURER_RATE = Decimal("0.0234")
BIRT_WHOLESALER_RATE = Decimal("0.0329")
BIRT_RETAILER_RATE = Decimal("0.0078")

_NPT = "Philadelphia NPT"
_BIRT = "Philadelphia BIRT"


def _c(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _money(form, label, value, *, signed=False):
    if value in (None, ""):
        value = "0"
    if isinstance(value, Decimal):
        value = format(value, "f")
    try:
        amount = money(value)
    except ValueError as exc:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label}: {exc}",
                     "Enter a dollar amount with at most two decimal places.")
    if amount < 0 and not signed:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label} cannot be negative.",
                     "Enter zero or a positive amount.")
    return amount


def _flag(form, name, value):
    if type(value) is not bool:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form}: {name} must be true or false.",
                     f"{form}: {name} must be true or false.")
    return value


def _factor(form, label, value):
    """A fraction from 0 through 1; a Decimal, int, or decimal string."""
    if value in (None, ""):
        value = "1"
    text = format(value, "f") if isinstance(value, Decimal) else str(value)
    try:
        factor = Decimal(text)
    except Exception:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label}: enter a number from 0 to 1.",
                     "Enter the factor as a decimal fraction, such as 0.25 for 25%.")
    if not factor.is_finite() or factor < 0 or factor > 1:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label} must be from 0 to 1.",
                     "Enter the factor as a decimal fraction, such as 0.25 for 25%.")
    return factor


def _ratio(form, label, top, bottom, places=6):
    if bottom <= 0:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label}: the denominator must be greater than zero.",
                     "Enter a positive denominator.")
    if top < 0 or top > bottom:
        raise refuse("State PA Philadelphia Business", "n/a", f"{form} {label}: the numerator must be from zero to the denominator.",
                     "Check the numerator and denominator.")
    return (top / bottom).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _overpayment(form, over, refund_requested, first_applied, second_applied, first_name, second_name):
    """Split the overpayment between the refund and two carry-forward options, not above the overpayment."""
    first = _money(form, first_name, first_applied)
    second = _money(form, second_name, second_applied)
    given = refund_requested is not None and refund_requested != ""
    refund = _money(form, "refund", refund_requested) if given else None
    if over == 0:
        if (refund is not None and refund != 0) or first or second:
            raise refuse("State PA Philadelphia Business", "n/a",
                         f"{form}: there is no overpayment to refund or apply in {first_name}/{second_name}.",
                         "Clear the overpayment options or check the payments.")
        return ZERO, ZERO, ZERO
    if first + second > over:
        raise refuse("State PA Philadelphia Business", "n/a",
                     f"{form}: {first_name} plus {second_name} cannot be more than the overpayment ({over}).",
                     "Reduce the amounts applied to the next returns.")
    if refund is None:
        refund = over - first - second
    elif refund + first + second != over:
        raise refuse("State PA Philadelphia Business", "n/a",
                     f"{form}: the refund plus {first_name} plus {second_name} must equal the overpayment ({over}).",
                     "Make the three amounts add to the overpayment, or leave the refund blank to take the rest.")
    return refund, first, second


def compute_phila_npt(*, resident_income_not_eligible="0", resident_income_eligible="0",
                      nonresident_income_not_eligible="0", nonresident_income_eligible="0",
                      birt_income_tax_base=None, corporate_member_income=None, birt_paid_income=None,
                      birt_credit=None, koz_credits="0", estimated_payments="0", extension_payments="0",
                      prior_overpayment_applied="0", npt_penalty_interest="0", refund_21a=None,
                      applied_to_birt="0", applied_to_2026_npt="0", pa_schedule_sp_eligible=False,
                      reviewed=False):
    """2025 Philadelphia Net Profits Tax return, page 1 lines 1-21c, with Worksheets C, D, E and K."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_NPT, "n/a", f"{_NPT} input must be reviewed.", "Review the entries and tick Reviewed.")
    _flag(_NPT, "pa_schedule_sp_eligible", pa_schedule_sp_eligible)
    line_1 = _money(_NPT, "line 1 income", resident_income_not_eligible, signed=True)
    line_3 = _money(_NPT, "line 3 income", resident_income_eligible, signed=True)
    line_6 = _money(_NPT, "line 6 income", nonresident_income_not_eligible, signed=True)
    line_8 = _money(_NPT, "line 8 income", nonresident_income_eligible, signed=True)
    if (line_3 > 0 or line_8 > 0) and not pa_schedule_sp_eligible:
        raise refuse(_NPT, "n/a",
                     f"{_NPT}: lines 3 and 8 (income-based rate) are allowed only when eligible for PA Schedule SP.",
                     "Check pa_schedule_sp_eligible only with an approved PA Schedule SP, or move the income to lines 1/6.")
    line_2 = _c(max(line_1, ZERO) * NPT_RESIDENT_RATE)
    line_4 = _c(max(line_3, ZERO) * NPT_INCOME_RATE)
    line_5 = line_2 + line_4
    line_7 = _c(max(line_6, ZERO) * NPT_NONRESIDENT_RATE)
    line_9 = _c(max(line_8, ZERO) * NPT_INCOME_RATE)
    line_10 = line_7 + line_9
    line_11 = line_5 + line_10

    worksheet_inputs = (birt_income_tax_base, corporate_member_income, birt_paid_income)
    direct_credit = birt_credit not in (None, "", 0, "0", "0.00")
    if direct_credit and any(v not in (None, "", 0, "0", "0.00") for v in worksheet_inputs):
        raise refuse(_NPT, "12", f"{_NPT} line 12: give either birt_credit or the BIRT worksheet inputs, not both.",
                     "Clear the direct birt_credit or the BIRT worksheet boxes.")
    worksheet_k = worksheet_d = None
    if direct_credit:
        line_12 = _money(_NPT, "line 12 BIRT credit", birt_credit)
        if line_12 > line_11:
            raise refuse(_NPT, "12", f"{_NPT} line 12 BIRT credit cannot be more than line 11 ({line_11}).",
                         "Reduce the credit to line 11 or less.")
    elif any(v not in (None, "", 0, "0", "0.00") for v in worksheet_inputs):
        base = _money(_NPT, "Worksheet K line 1 BIRT income portion", birt_income_tax_base)
        k1 = base
        k2 = _c(k1 * NPT_BIRT_CREDIT_RATE)
        k3 = line_11
        if corporate_member_income not in (None, "", 0, "0", "0.00") or birt_paid_income not in (None, "", 0, "0", "0.00"):
            d1 = _money(_NPT, "Worksheet D line 1 corporate member income", corporate_member_income)
            d2 = _money(_NPT, "Worksheet D line 2 BIRT taxable income", birt_paid_income)
            if d2 <= 0:
                raise refuse(_NPT, "Worksheet D", f"{_NPT} Worksheet D line 2 must be greater than zero.",
                             "Enter the total taxable income on which 2025 BIRT was paid.")
            if d1 > d2:
                raise refuse(_NPT, "Worksheet D", f"{_NPT} Worksheet D line 1 cannot be more than line 2.",
                             "Check the corporate member share and the total BIRT taxable income.")
            d3 = (d1 / d2 * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            d4 = k2
            d5 = _c(d4 * d1 / d2)
            d6 = d4 - d5
            d7 = line_11
            d8 = min(d6, d7)
            worksheet_d = {"1": d1, "2": d2, "3": d3, "4": d4, "5": d5, "6": d6, "7": d7, "8": d8}
            line_12 = d8
            worksheet_k = {"1": k1, "2": k2, "3": k3, "4": min(k2, k3)}
        else:
            line_12 = min(k2, k3)
            worksheet_k = {"1": k1, "2": k2, "3": k3, "4": line_12}
    else:
        line_12 = ZERO
    line_13 = line_11 - line_12

    line_14a = _money(_NPT, "line 14a KOZ credits", koz_credits)
    est = _money(_NPT, "estimated payments", estimated_payments)
    ext = _money(_NPT, "extension payments", extension_payments)
    prior = _money(_NPT, "prior overpayment applied", prior_overpayment_applied)
    line_14b = est + ext + prior
    line_14c = line_14a + line_14b
    line_15 = max(ZERO, line_13 - line_14c)
    line_18 = max(ZERO, line_14c - line_13)
    line_16 = _money(_NPT, "line 16 penalty and interest", npt_penalty_interest)
    line_17 = line_15 + line_16

    # Worksheet C: base = NPT line 11 less BIRT credit (line 12); no estimate is required at $100 or less.
    wc_3 = max(ZERO, line_11 - line_12)
    line_19 = ZERO if wc_3 <= Decimal("100") else _c(wc_3 * Decimal("0.50"))
    line_20 = max(ZERO, line_18 - line_19)
    line_21a, line_21b, line_21c = _overpayment(
        _NPT, line_20, refund_21a, applied_to_birt, applied_to_2026_npt,
        "line 21b applied to 2025 BIRT", "line 21c applied to 2026 NPT")

    out = {"1": line_1, "2": line_2, "3": line_3, "4": line_4, "5": line_5, "6": line_6, "7": line_7,
           "8": line_8, "9": line_9, "10": line_10, "11": line_11, "12": line_12, "13": line_13,
           "14a": line_14a, "14b": line_14b, "14c": line_14c, "15": line_15, "16": line_16,
           "17": line_17, "18": line_18, "19": line_19, "20": line_20, "21a": line_21a,
           "21b": line_21b, "21c": line_21c}
    if worksheet_k is not None:
        out["worksheet_k"] = worksheet_k
    if worksheet_d is not None:
        out["worksheet_d"] = worksheet_d
    out["worksheet_c"] = {"1": line_11, "2": line_12, "3": wc_3}
    out["pa_schedule_sp_eligible"] = pa_schedule_sp_eligible
    return out


def compute_birt_schedule_d(*, tangible_receipts="0", services_receipts="0", rental_receipts="0",
                            port_related="0", puc_icc="0", other_adjustments="0",
                            delivered_outside_phila="0", services_outside_phila="0",
                            rentals_outside_phila="0", other_exclusions="0", alternate_receipts="0",
                            alternate_tax="0", reviewed=False):
    """2025 BIRT Schedule D, Computation of Tax on Gross Receipts, lines 1-13."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule D", f"{_BIRT} Schedule D input must be reviewed.", "Review the entries and tick Reviewed.")
    m = lambda label, v: _money(_BIRT, "Schedule D " + label, v)
    l1, l2, l3 = m("line 1 receipts", tangible_receipts), m("line 2 receipts", services_receipts), m("line 3 receipts", rental_receipts)
    l5a, l5b, l5c = m("line 5a", port_related), m("line 5b", puc_icc), m("line 5c", other_adjustments)
    l7a, l7b = m("line 7a", delivered_outside_phila), m("line 7b", services_outside_phila)
    l7c, l7d = m("line 7c", rentals_outside_phila), m("line 7d", other_exclusions)
    l9 = m("line 9 alternate-method receipts", alternate_receipts)
    l12 = m("line 12 alternate-method tax", alternate_tax)
    l4 = l1 + l2 + l3
    l6 = l4 - l5a - l5b - l5c
    if l6 < 0:
        raise refuse(_BIRT, "Schedule D", f"{_BIRT} Schedule D line 6 cannot be negative; adjustments exceed total receipts.",
                     "Check lines 5a-5c (Schedule D does not report negative receipts).")
    l7 = l7a + l7b + l7c + l7d
    l8 = l6 - l7
    if l8 < 0:
        raise refuse(_BIRT, "Schedule D", f"{_BIRT} Schedule D line 8 cannot be negative; exclusions exceed gross receipts.",
                     "Check lines 7a-7d (Schedule D does not report negative receipts).")
    if l9 > l8:
        raise refuse(_BIRT, "Schedule D", f"{_BIRT} Schedule D line 9 alternate-method receipts cannot be more than line 8 ({l8}).",
                     "Reduce line 9 or check Schedule E.")
    l10 = l8 - l9
    l11 = _c(l10 * BIRT_GROSS_RECEIPTS_RATE)
    l13 = l11 + l12
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5a": l5a, "5b": l5b, "5c": l5c, "6": l6,
            "7a": l7a, "7b": l7b, "7c": l7c, "7d": l7d, "8": l8, "9": l9, "10": l10, "11": l11,
            "12": l12, "13": l13}


def compute_birt_schedule_c1(*, philadelphia_receipts, gross_receipts_everywhere, reviewed=False):
    """2025 BIRT Schedule C-1: single sales/receipts factor, line 3 = line 1 / line 2 (six decimals)."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule C-1", f"{_BIRT} Schedule C-1 input must be reviewed.", "Review the entries and tick Reviewed.")
    l1 = _money(_BIRT, "Schedule C-1 line 1 receipts", philadelphia_receipts)
    l2 = _money(_BIRT, "Schedule C-1 line 2 receipts", gross_receipts_everywhere)
    if l2 <= 0:
        raise refuse(_BIRT, "Schedule C-1", f"{_BIRT} Schedule C-1 line 2 must be greater than zero.",
                     "Enter the gross sales/receipts everywhere.")
    if l1 > l2:
        raise refuse(_BIRT, "Schedule C-1", f"{_BIRT} Schedule C-1 line 1 cannot be more than line 2.",
                     "Philadelphia receipts cannot exceed gross receipts everywhere.")
    l3 = _ratio(_BIRT, "Schedule C-1 line 3", l1, l2)
    return {"1": l1, "2": l2, "3": l3}


def compute_birt_schedule_a(*, net_income="0", port_related="0", puc_icc="0", pl86_272="0",
                            nonbusiness_income="0", apportionment_factor="1",
                            nonbusiness_allocated_phila="0", loss_carryforward="0", acquired_lcf="0",
                            reviewed=False):
    """2025 BIRT Schedule A (Method I), Computation of Tax on Net Income, lines 1-15."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule A", f"{_BIRT} Schedule A input must be reviewed.", "Review the entries and tick Reviewed.")
    s = lambda label, v: _money(_BIRT, "Schedule A " + label, v, signed=True)
    n = lambda label, v: _money(_BIRT, "Schedule A " + label, v)
    l1 = s("line 1 net income", net_income)
    l2, l3, l4 = s("line 2 port related income", port_related), s("line 3 PUC/ICC income", puc_icc), s("line 4 PL 86-272 income", pl86_272)
    factor = _factor(_BIRT, "Schedule A apportionment factor", apportionment_factor)
    l6, l10 = s("line 6 non-business income", nonbusiness_income), s("line 10 non-business income allocated", nonbusiness_allocated_phila)
    l12, l13 = n("line 12 loss carryforward", loss_carryforward), n("line 13 acquired loss carryforward", acquired_lcf)
    l5 = l1 - l2 - l3 - l4
    l7 = l5 - l6
    l8 = factor
    l9 = _c(l7 * factor)
    l11 = l9 + l10
    l14 = l11 - l12 - l13
    l15 = _c(max(l14, ZERO) * BIRT_NET_INCOME_RATE)
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9,
            "10": l10, "11": l11, "12": l12, "13": l13, "14": l14, "15": l15}


def compute_birt_schedule_b(*, federal_net_income="0", federal_interest_expense="0", port_related="0",
                            puc_icc="0", pl86_272="0", affiliated_dividends="0",
                            other_affiliated_receipts="0", gross_receipts_base="0", intercompany_ratio=None,
                            nonbusiness_income="0", apportionment_factor="1",
                            nonbusiness_allocated_phila="0", loss_carryforward="0", acquired_lcf="0",
                            reviewed=False):
    """2025 BIRT Schedule B (Method II), Computation of Tax on Net Income, lines 1-13."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule B", f"{_BIRT} Schedule B input must be reviewed.", "Review the entries and tick Reviewed.")
    s = lambda label, v: _money(_BIRT, "Schedule B " + label, v, signed=True)
    n = lambda label, v: _money(_BIRT, "Schedule B " + label, v)
    l1 = s("line 1 federal net income", federal_net_income)
    raw_2a = s("line 2a federal interest income", federal_interest_expense)
    l2a = max(ZERO, raw_2a)          # form: if less than zero, enter zero on this line
    l2b, l2c, l2d = s("line 2b port related", port_related), s("line 2c PUC/ICC", puc_icc), s("line 2d PL 86-272", pl86_272)
    l2e = s("line 2e affiliated dividends", affiliated_dividends)
    l2g, l2h = n("line 2g other affiliated receipts", other_affiliated_receipts), n("line 2h gross receipts base", gross_receipts_base)
    factor = _factor(_BIRT, "Schedule B apportionment factor", apportionment_factor)
    l4 = s("line 4 non-business income", nonbusiness_income)
    l8 = s("line 8 non-business income allocated", nonbusiness_allocated_phila)
    l10, l11 = n("line 10 loss carryforward", loss_carryforward), n("line 11 acquired loss carryforward", acquired_lcf)
    if intercompany_ratio is not None and intercompany_ratio != "" and (l2g or l2h):
        raise refuse(_BIRT, "Schedule B", f"{_BIRT} Schedule B line 2i: give either the ratio or lines 2g/2h, not both.",
                     "Clear line 2i or lines 2g and 2h.")
    if intercompany_ratio is not None and intercompany_ratio != "":
        l2i = _factor(_BIRT, "Schedule B line 2i ratio", intercompany_ratio)
    elif l2h == 0:
        if l2g != 0:
            raise refuse(_BIRT, "Schedule B", f"{_BIRT} Schedule B line 2h must be greater than zero when line 2g has an amount.",
                         "Enter the gross receipts base on line 2h.")
        l2i = ZERO
    else:
        l2i = _ratio(_BIRT, "Schedule B line 2i ratio", l2g, l2h)
    l2f = l1 - l2a - l2b - l2c - l2d - l2e
    l2j = _c(l2f * l2i)
    l3 = l2f - l2j
    l5 = l3 - l4
    l6 = factor
    l7 = _c(l5 * factor)
    l9 = l7 + l8
    l12 = l9 - l10 - l11
    l13 = _c(max(l12, ZERO) * BIRT_NET_INCOME_RATE)
    return {"1": l1, "2a": l2a, "2b": l2b, "2c": l2c, "2d": l2d, "2e": l2e, "2f": l2f, "2g": l2g,
            "2h": l2h, "2i": l2i, "2j": l2j, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8,
            "9": l9, "10": l10, "11": l11, "12": l12, "13": l13}


def compute_birt_schedule_e(*, manufacturer_receipts="0", manufacturer_cogs="0", wholesaler_receipts="0",
                            wholesaler_material="0", wholesaler_labor="0", retailer_receipts="0",
                            retailer_material="0", retailer_labor="0", reviewed=False):
    """2025 BIRT Schedule E, alternate method of computing tax on gross receipts, lines 1-15."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule E", f"{_BIRT} Schedule E input must be reviewed.", "Review the entries and tick Reviewed.")
    m = lambda label, v: _money(_BIRT, "Schedule E " + label, v)
    l1, l2 = m("line 1 manufacturer receipts", manufacturer_receipts), m("line 2 manufacturer cost of goods sold", manufacturer_cogs)
    l5, l6a, l6b = m("line 5 wholesaler receipts", wholesaler_receipts), m("line 6a material", wholesaler_material), m("line 6b labor", wholesaler_labor)
    l10, l11a, l11b = m("line 10 retailer receipts", retailer_receipts), m("line 11a material", retailer_material), m("line 11b labor", retailer_labor)
    l3 = l1 - l2
    l4 = _c(max(l3, ZERO) * BIRT_MANUFACTURER_RATE)
    l7 = l6a + l6b
    l8 = l5 - l7
    l9 = _c(max(l8, ZERO) * BIRT_WHOLESALER_RATE)
    l12 = l11a + l11b
    l13 = l10 - l12
    l14 = _c(max(l13, ZERO) * BIRT_RETAILER_RATE)
    l15 = l4 + l9 + l14
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6a": l6a, "6b": l6b, "7": l7, "8": l8,
            "9": l9, "10": l10, "11a": l11a, "11b": l11b, "12": l12, "13": l13, "14": l14, "15": l15}


def compute_birt_schedule_sc(*, community_development="0", new_job_creation="0", green_roof="0",
                             life_partner="0", distressed_business="0", koz="0",
                             healthy_beverage="0", reviewed=False):
    """2025 BIRT Schedule SC, special credits: lines 1-7 and the line 8 total."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "Schedule SC", f"{_BIRT} Schedule SC input must be reviewed.", "Review the entries and tick Reviewed.")
    m = lambda label, v: _money(_BIRT, "Schedule SC " + label, v)
    lines = {"1": m("line 1 community development", community_development),
             "2": m("line 2 new job creation", new_job_creation),
             "3": m("line 3 green roof", green_roof),
             "4": m("line 4 life partner benefits", life_partner),
             "5": m("line 5 distressed business", distressed_business),
             "6": m("line 6 KOZ", koz),
             "7": m("line 7 healthy beverage", healthy_beverage)}
    lines["8"] = sum(lines.values(), ZERO)
    return lines


def compute_phila_birt(*, prior_birt_filer=False, net_income_tax=None, gross_receipts_tax=None,
                       schedule_a=None, schedule_b=None, schedule_d=None, schedule_sc=None,
                       special_credits="0", estimated_and_other_payments="0", birt_penalty_interest="0",
                       refund_12a=None, applied_to_npt="0", applied_to_2026_birt="0", reviewed=False):
    """2025 Philadelphia BIRT return, page 1 lines 1-12c, with Schedules A-E and SC inputs."""
    require_state_package("PA")
    if reviewed is not True:
        raise refuse(_BIRT, "n/a", f"{_BIRT} input must be reviewed.", "Review the entries and tick Reviewed.")
    _flag(_BIRT, "prior_birt_filer", prior_birt_filer)

    def scheduled(result, name, line):
        if not isinstance(result, dict) or line not in result:
            raise refuse(_BIRT, name, f"{_BIRT} {name} must be the result of its schedule function (missing line {line}).",
                         f"Calculate {name} first and pass its result.")
        return _money(_BIRT, f"{name} line {line}", result[line])

    if schedule_a is not None and schedule_b is not None:
        raise refuse(_BIRT, "1", f"{_BIRT} line 1: give either Schedule A or Schedule B, not both.",
                     "Use the same method (Method I or Method II) elected on the first BIRT return.")
    if (schedule_a is not None or schedule_b is not None) and net_income_tax not in (None, ""):
        raise refuse(_BIRT, "1", f"{_BIRT} line 1: give either the schedule or net_income_tax, not both.",
                     "Clear one entry and reconcile the amount.")
    if schedule_a is not None:
        line_1 = scheduled(schedule_a, "Schedule A", "15")
    elif schedule_b is not None:
        line_1 = scheduled(schedule_b, "Schedule B", "13")
    else:
        line_1 = _money(_BIRT, "line 1 net income portion of tax", net_income_tax)
    if schedule_d is not None and gross_receipts_tax not in (None, ""):
        raise refuse(_BIRT, "2", f"{_BIRT} line 2: give either Schedule D or gross_receipts_tax, not both.",
                     "Clear one entry and reconcile the amount.")
    line_2 = scheduled(schedule_d, "Schedule D", "13") if schedule_d is not None else _money(_BIRT, "line 2 gross receipts portion of tax", gross_receipts_tax)
    line_3 = line_1 + line_2

    if schedule_sc is not None and special_credits not in (None, "", 0, "0", "0.00"):
        raise refuse(_BIRT, "4", f"{_BIRT} line 4: give either Schedule SC or special_credits, not both.",
                     "Clear one entry and reconcile the amount.")
    line_4 = scheduled(schedule_sc, "Schedule SC", "8") if schedule_sc is not None else _money(_BIRT, "line 4 special credits", special_credits)
    if line_4 > line_3:
        raise refuse(_BIRT, "4", f"{_BIRT} line 4 credits cannot exceed line 3 ({line_3}).",
                     "Reduce the credits to line 3 or less.")
    line_5 = line_3 - line_4
    line_6 = line_3 if prior_birt_filer else ZERO
    line_7 = line_5 + line_6
    line_8 = _money(_BIRT, "line 8 estimated payments and other credits", estimated_and_other_payments)
    line_9 = max(ZERO, line_7 - line_8)
    line_10 = _money(_BIRT, "line 10 penalty and interest", birt_penalty_interest)
    line_11 = line_9 + line_10
    over = max(ZERO, line_8 - line_7)
    line_12a, line_12b, line_12c = _overpayment(
        _BIRT, over, refund_12a, applied_to_npt, applied_to_2026_birt,
        "line 12b applied to the 2025 NPT", "line 12c applied to the 2026 BIRT")
    return {"1": line_1, "2": line_2, "3": line_3, "4": line_4, "5": line_5, "6": line_6, "7": line_7,
            "8": line_8, "9": line_9, "10": line_10, "11": line_11, "12a": line_12a, "12b": line_12b,
            "12c": line_12c, "prior_birt_filer": prior_birt_filer}


ENTRY_CAPTIONS = {
    "resident_income_not_eligible": "Line 1: resident pro rata income (loss), not eligible for income-based rate (Worksheet A line 5)",
    "resident_income_eligible": "Line 3: resident pro rata income (loss), income-based rate eligible (Worksheet A line 6)",
    "nonresident_income_not_eligible": "Line 6: non-resident pro rata income (loss), not eligible for income-based rate (Worksheet B line 7)",
    "nonresident_income_eligible": "Line 8: non-resident pro rata income (loss), income-based rate eligible (Worksheet B line 8)",
    "birt_income_tax_base": "Worksheet K line 1: BIRT page 1 line 1 (income portion of tax)",
    "corporate_member_income": "Worksheet D line 1: income attributable to corporate members (only with corporate members)",
    "birt_paid_income": "Worksheet D line 2: total taxable income on which 2025 BIRT was paid",
    "birt_credit": "Line 12: BIRT credit entered directly (instead of Worksheets K and D)",
    "koz_credits": "Line 14a: KOZ credits",
    "estimated_payments": "Line 14b Worksheet E line 1: 2025 estimated NPT payments",
    "extension_payments": "Line 14b Worksheet E line 2: payments with an extension",
    "prior_overpayment_applied": "Line 14b Worksheet E line 3: 2025 BIRT or 2024 NPT overpayment applied here",
    "npt_penalty_interest": "Line 16: penalty and interest (from the city's current rates)",
    "refund_21a": "Line 21a: refunded (blank takes the rest of line 20)",
    "applied_to_birt": "Line 21b: applied to the 2025 BIRT return",
    "applied_to_2026_npt": "Line 21c: applied to the 2026 NPT",
    "pa_schedule_sp_eligible": "Eligible for PA Schedule SP (needed for lines 3-4 and 8-9)",
    "prior_birt_filer": "Required to file BIRT in 2022, 2023 or 2024 (100% 2026 estimate on line 6)",
    "net_income_tax": "Line 1: net income portion of tax (Schedule A line 15 or Schedule B line 13)",
    "gross_receipts_tax": "Line 2: gross receipts portion of tax (Schedule D line 13)",
    "schedule_a": "Schedule A result (optional; leave blank when entering line 1 directly)",
    "schedule_b": "Schedule B result (optional; leave blank when entering line 1 directly)",
    "schedule_d": "Schedule D result (optional; leave blank when entering line 2 directly)",
    "schedule_sc": "Schedule SC result (optional; leave blank when entering line 4 directly)",
    "special_credits": "Line 4: special credits (Schedule SC line 8)",
    "estimated_and_other_payments": "Line 8: 2025 estimated/extension payments and 2024 BIRT or 2025 NPT overpayment applied",
    "birt_penalty_interest": "Line 10: penalty and interest (from the city's current rates)",
    "refund_12a": "Line 12a: refunded (blank takes the rest of the overpayment)",
    "applied_to_npt": "Line 12b: applied to the 2025 NPT return",
    "applied_to_2026_birt": "Line 12c: applied to the 2026 BIRT",
}
