"""New Mexico 2025 Form FID-1 (New Mexico Fiduciary Income Tax Return): lines 1-35.

Official pinned sources (references/state-local/US-NM/2025/, SHA-256 in data/nm-2025-sources-sha256.json):
  2025fid-1.pdf (2025 FID-1, 6 pages) and 2025fid-ins.pdf (2025 FID-1, FID-B, FID-CR, FID-D instructions).

Rules from the 2025 FID-1 and instructions (round all dollar amounts to the nearest whole dollar; each
percentage is rounded to four decimal places):
  Line 1 = federal taxable income of the fiduciary (Form 1041 line 23, including the IRC 641(c) S portion of
  an ESBT). Line 2 = additions from page 2 line 4 (federal NOL carryover + non-New Mexico municipal bond
  interest + tax paid by a pass-through entity). Line 3 = deductions from page 2 line 9 (New Mexico NOL +
  U.S. government obligation interest + net capital gains deduction + licensed cannabis business deduction).
  Line 4 = 1 + 2 - 3. Line 5 = tax from the 2025 rate table on page 9 of the instructions: $0-$5,500 1.5%;
  $5,500-$16,500 $82.50 + 3.2%; $16,500-$33,500 $434.50 + 4.3%; $33,500-$66,500 $1,165.50 + 4.7%;
  $66,500-$210,000 $2,716.50 + 4.9%; over $210,000 $9,748 + 5.9%. Line 6 = New Mexico percentage from
  FID-B Schedule 1 line 16. Line 7 = line 5 x line 6 (or line 5 when no percentage is needed). Line 8 = tax
  on lump-sum distributions. Line 9 = 7 + 8. Line 10 = credit for taxes paid to another state. Line 11 =
  total credits from FID-CR line A. Line 12 = 9 - 10 - 11 (lines 10 and 11 cannot exceed line 9).
  Section 2: line 13 = total allocable net income; line 14 = distributions subject to withholding; line 15 =
  5.9%; line 16 = line 14 x 5.9%; line 17 = withholding passed to beneficiaries (not more than line 16);
  line 18 = 16 - 17. Section 3: line 19 = distributions subject to composite tax; line 20 = 5.9%; line 21 =
  line 19 x 5.9%; line 22 = 12 + 18 + 21. Section 4: line 23 = total payments; lines 24-26 = other New
  Mexico withholding; line 27 = lines 25 and 26 passed to beneficiaries (not more than 25 + 26); line 28 =
  23 + 24 + 25 + 26 - 27. Section 5: line 29 = tax due (22 - 28 when positive); line 30 = penalty;
  line 31 = interest; line 32 = 29 + 30 + 31; line 33 = overpayment (28 - 22 when positive); line 33a =
  applied to 2026 (not more than line 33); line 33b = 33 - 33a; line 34 = refundable credits from FID-CR
  line B; line 35 = 33b + 34.
Refused: unreviewed input, bad or negative amounts, deductions that make line 4 negative, credits above the
  tax, withholding passed to beneficiaries above lines 25-26, penalty or interest with no tax due, and both
  a direct addition/deduction total and its detail lines.
Entered, not computed: lump-sum tax, other-state credit, FID-CR credits, payments and withholding, penalty
  and interest, and line 13-14/19 allocable-income amounts. Not built: FID-B, FID-CR, FID-D, Form RPD-41272
  and the lump-sum worksheet.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form FID-1"
FORM_FILE = "2025fid-1.pdf"
FORM_SHA256 = "ce0878706a75c20660eff94eaf1fe6c9b521be5c9a406103234b1e57de739a09"
INSTRUCTIONS_FILE = "2025fid-ins.pdf"
INSTRUCTIONS_SHA256 = "99dca1ba816e83afdb2675590a81bed24cf1b5f6c8ad65d9a837443f2e5e56a0"
SOURCES = ("https://realfile.tax.newmexico.gov/2025fid-1.pdf",
           "https://realfile.tax.newmexico.gov/2025fid-ins.pdf")

RATE_TABLE = ((Decimal("5500"), Decimal("0"), Decimal("0.015")),
              (Decimal("16500"), Decimal("82.50"), Decimal("0.032")),
              (Decimal("33500"), Decimal("434.50"), Decimal("0.043")),
              (Decimal("66500"), Decimal("1165.50"), Decimal("0.047")),
              (Decimal("210000"), Decimal("2716.50"), Decimal("0.049")),
              (None, Decimal("9748"), Decimal("0.059")))
WITHHOLDING_RATE = Decimal("0.059")
COMPOSITE_RATE = Decimal("0.059")
PERCENT = Decimal("0.0001")

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income of fiduciary (Form 1041 line 23)",
    "nm_percentage": "Line 6: New Mexico percentage from FID-B Schedule 1 line 16 (leave blank if not required)",
    "additions": "Line 2: Total additions to federal income (entered amount)",
    "federal_nol_carryover": "Page 2 line 1: Federal net operating loss carryover",
    "non_nm_muni_bond_interest": "Page 2 line 2: Non-New Mexico municipal bond interest",
    "pte_tax_paid": "Page 2 line 3: Tax paid by a pass-through entity on allocable net income",
    "deductions": "Line 3: Total deductions from federal income (entered amount)",
    "nm_nol_deduction": "Page 2 line 5: New Mexico net operating loss",
    "us_obligation_interest": "Page 2 line 6: Interest from U.S. government obligations",
    "net_capital_gains_deduction": "Page 2 line 7: Net capital gains deduction",
    "cannabis_business_deduction": "Page 2 line 8: Deduction for expenses of a licensed cannabis business",
    "lump_sum_tax": "Line 8: Tax on lump-sum distributions",
    "other_state_credit": "Line 10: Credit for taxes paid to another state",
    "credits": "Line 11: Total credits applied against the income tax (FID-CR line A)",
    "total_allocable_net_income": "Line 13: Total allocable net income",
    "distributions_withholding": "Line 14: Distributions on which withholding tax is elected",
    "withholding_passed_to_beneficiaries": "Line 17: Withholding tax passed directly to beneficiaries",
    "composite_distributions": "Line 19: Distributions subject to composite income tax",
    "total_payments": "Line 23: Total payments (estimated, extension, applied from prior year)",
    "withholding_other": "Line 24: New Mexico income tax withheld (other)",
    "withholding_oil_gas": "Line 25: New Mexico income tax withheld from oil and gas proceeds",
    "withholding_pte": "Line 26: New Mexico income tax withheld from a pass-through entity",
    "passed_to_beneficiaries": "Line 27: Amount from lines 25 and 26 passed to beneficiaries",
    "penalty": "Line 30: Penalty",
    "interest": "Line 31: Interest",
    "apply_to_2026": "Line 33a: Amount of overpayment to apply to 2026 liability",
    "refundable_credits": "Line 34: Refundable tax credits (FID-CR line B)",
    "reviewed": "I reviewed these entries",
}


def _line(name, value, *, signed=False):
    try:
        amount = whole(money("0" if value in (None, "") else value))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, name, f"{FORM} line {name}: enter a dollar amount.",
                     f"Type the amount for line {name} as a number.") from None
    if not amount.is_finite():
        raise refuse(FORM, name, f"{FORM} line {name}: enter a limited amount.",
                     f"Type the amount for line {name} as a number.")
    if amount < 0 and not signed:
        raise refuse(FORM, name, f"{FORM} line {name} cannot be negative.",
                     f"Enter zero or a positive amount on line {name}.")
    return amount


def tax_on_income(taxable_income):
    """Line 5 tax from the 2025 New Mexico FID-1 rate table (instructions page 9)."""
    require_state_package("NM")
    if isinstance(taxable_income, float):
        raise refuse(FORM, "5", f"{FORM} line 5: enter the New Mexico taxable income as an exact amount.",
                     "Type the taxable income on line 4 as a number.")
    try:
        x = whole(taxable_income) if isinstance(taxable_income, Decimal) else whole(money(str(taxable_income)))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, "5", f"{FORM} line 5: enter the New Mexico taxable income as a number.",
                     "Type the taxable income on line 4 as a number.") from None
    if x <= 0:
        return ZERO
    for upper, base, rate in RATE_TABLE:
        if upper is None or x <= upper:
            previous = Decimal("0")
            for prior_upper, _prior_base, _prior_rate in RATE_TABLE:
                if prior_upper is not None and x > prior_upper:
                    previous = prior_upper
            if base == 0:
                return whole(x * rate)
            return whole(base + (x - previous) * rate)
    raise AssertionError("unreachable")


def _detail_total(line_no, direct, parts):
    """Total from a direct box or from all detail boxes; using both is refused."""
    used = any(value not in (None, "0", 0, "") for value in parts.values())
    if direct is not None:
        if used:
            raise refuse(FORM, line_no, f"{FORM} line {line_no}: give either the direct total or the detail lines, not both.",
                         "Clear one entry and reconcile the amounts.")
        return _line(line_no, direct)
    return sum((_line(line_no, value) for value in parts.values()), ZERO)


def compute_fid1(*, federal_taxable_income, nm_percentage=None, additions=None, federal_nol_carryover="0",
                 non_nm_muni_bond_interest="0", pte_tax_paid="0", deductions=None, nm_nol_deduction="0",
                 us_obligation_interest="0", net_capital_gains_deduction="0", cannabis_business_deduction="0",
                 lump_sum_tax="0", other_state_credit="0", credits="0", total_allocable_net_income="0",
                 distributions_withholding="0", withholding_passed_to_beneficiaries="0",
                 composite_distributions="0", total_payments="0", withholding_other="0", withholding_oil_gas="0",
                 withholding_pte="0", passed_to_beneficiaries="0", penalty="0", interest="0", apply_to_2026="0",
                 refundable_credits="0", reviewed=False):
    """New Mexico Form FID-1 lines 1-35 from reviewed whole-dollar entries."""
    require_state_package("NM")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    l = {"1": _line("1", federal_taxable_income, signed=True)}
    l["2"] = _detail_total("2", additions, {
        "1": federal_nol_carryover, "2": non_nm_muni_bond_interest, "3": pte_tax_paid})
    l["3"] = _detail_total("3", deductions, {
        "5": nm_nol_deduction, "6": us_obligation_interest, "7": net_capital_gains_deduction,
        "8": cannabis_business_deduction})
    l["4"] = l["1"] + l["2"] - l["3"]
    if l["4"] < 0:
        raise refuse(FORM, "4", f"{FORM} line 4: New Mexico taxable income cannot be negative; line 3 is larger than lines 1 and 2.",
                     "Reduce the deductions on line 3.")
    l["5"] = tax_on_income(l["4"])
    pct = None
    if nm_percentage not in (None, ""):
        try:
            pct = Decimal(str(nm_percentage).strip()).quantize(PERCENT, rounding=ROUND_HALF_UP)
        except (ArithmeticError, ValueError):
            raise refuse(FORM, "6", f"{FORM} line 6: enter the New Mexico percentage as a number.",
                         "Type the percentage from FID-B Schedule 1 line 16, for example 100.0000.") from None
        if not pct.is_finite() or pct < 0 or pct > 100:
            raise refuse(FORM, "6", f"{FORM} line 6: the New Mexico percentage must be between 0 and 100.",
                         "Enter the percentage from FID-B Schedule 1 line 16.")
    l["7"] = whole(l["5"] * pct / 100) if pct is not None else l["5"]
    l["8"] = _line("8", lump_sum_tax)
    l["9"] = l["7"] + l["8"]
    l["10"] = _line("10", other_state_credit)
    l["11"] = _line("11", credits)
    if l["10"] + l["11"] > l["9"]:
        raise refuse(FORM, "11", f"{FORM} lines 10-11: credits cannot be more than the total New Mexico tax on line 9.",
                     "Reduce the credits and carry any unused credit forward.")
    l["12"] = l["9"] - l["10"] - l["11"]
    l["13"] = _line("13", total_allocable_net_income)
    l["14"] = _line("14", distributions_withholding)
    l["16"] = whole(l["14"] * WITHHOLDING_RATE)
    l["17"] = _line("17", withholding_passed_to_beneficiaries)
    if l["17"] > l["16"]:
        raise refuse(FORM, "17", f"{FORM} line 17: withholding passed to beneficiaries cannot be more than line 16.",
                     "Enter no more than the withholding tax on line 16.")
    l["18"] = l["16"] - l["17"]
    l["19"] = _line("19", composite_distributions)
    l["21"] = whole(l["19"] * COMPOSITE_RATE)
    l["22"] = l["12"] + l["18"] + l["21"]
    l["23"] = _line("23", total_payments)
    l["24"] = _line("24", withholding_other)
    l["25"] = _line("25", withholding_oil_gas)
    l["26"] = _line("26", withholding_pte)
    l["27"] = _line("27", passed_to_beneficiaries)
    if l["27"] > l["25"] + l["26"]:
        raise refuse(FORM, "27", f"{FORM} line 27: the amount passed to beneficiaries cannot be more than lines 25 and 26.",
                     "Enter no more than the oil and gas plus pass-through withholding.")
    l["28"] = l["23"] + l["24"] + l["25"] + l["26"] - l["27"]
    l["29"] = l["22"] - l["28"] if l["22"] > l["28"] else ZERO
    l["30"] = _line("30", penalty)
    l["31"] = _line("31", interest)
    if l["29"] == 0 and (l["30"] or l["31"]):
        raise refuse(FORM, "30", f"{FORM} lines 30-31: penalty and interest apply only when there is tax due on line 29.",
                     "Enter zero penalty and interest, or check lines 22 and 28.")
    l["32"] = l["29"] + l["30"] + l["31"]
    l["33"] = l["28"] - l["22"] if l["28"] > l["22"] else ZERO
    carry = _line("33a", apply_to_2026)
    if carry > l["33"]:
        raise refuse(FORM, "33a", f"{FORM} line 33a: the amount applied to 2026 cannot be more than the overpayment on line 33.",
                     "Enter no more than line 33, or zero.")
    l["33a"] = carry
    l["33b"] = l["33"] - carry
    l["34"] = _line("34", refundable_credits)
    l["35"] = l["33b"] + l["34"]
    names = ["1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "13", "14", "16", "17", "18",
             "19", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33",
             "33a", "33b", "34", "35"]
    out = {name: l[name] for name in names}
    if pct is not None:
        out["6"] = pct
    return out
