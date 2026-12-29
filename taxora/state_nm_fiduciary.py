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
Entered, not computed: lump-sum tax, other-state credit, payments and withholding, penalty and interest,
  and line 13-14/19 allocable-income amounts.
FID-B, FID-CR and FID-D (added 2026-12-29; same pinned 2025 instructions, plus the pinned 2025 FID-CR PDF):
  compute_fid_b_schedule1 fills FID-B Schedule 1 lines 1-16: income rows 1-7 carry gross (column 1), related
  expenses (column 2), net (column 3) and allocation to New Mexico (column 4); column 4 cannot exceed net.
  Lines 1-2 and 7 allocate the net amount when the fiduciary is domiciled in New Mexico (0 otherwise);
  line 6 is net x FID-B Schedule 2 line 5 when the schedule 2 result is given. Line 8 = 1..7; line 8a =
  line 8 column 4 / column 3; lines 9-11 deductions (column 3 entered; column 4 = column 3 x line 8a);
  line 12 = 9..11; line 13 = 8 - 12; line 14 = lump-sum distribution (ordinary income, taxable portion,
  allocation); line 15 = 13 + 14; line 16 = line 15 column 4 / column 3 to four decimals (not below zero;
  capped at 100% when income was allocated out of New Mexico as a loss). Line 16 goes to FID-1 line 6.
  compute_fid_b_schedule2 fills the three-factor apportionment: property, payroll and sales factors each
  = inside New Mexico / everywhere x 100 to four decimals; line 4 = total of included factors; line 4a =
  count of factors; line 5 = line 4 / line 4a.
  compute_fid_cr fills FID-CR: up to five rows on the form plus supplemental rows, each with a credit type
  code from the official list, an optional approval number, column C (applied) and column D (refund).
  Only refundable codes (C03, C04, F01, F03, F04, G03, R03, S04, S05, T02) may use column D. Line A =
  sum of column C, limited to FID-1 line 9 minus line 10; line B = sum of column D. Line A goes to FID-1
  line 11 and line B to line 34.
  compute_fid_d fills FID-D: up to 50 beneficiary rows with residency (N/R), withholding required (Y/N, with
  a reason code 1-11 when N), beneficiary share of allocable net income (line 7), withholding (line 8) and
  composite tax (line 9); totals tie to FID-1 lines 13 and 21 when those amounts are given. 51 or more
  beneficiaries require electronic filing and are refused.
Refused: unreviewed input, bad or negative amounts, deductions above the line 8 allocation base, a row
  allocation above its net amount, percentage above 100% with losses allocated out of New Mexico, an
  unknown FID-CR code, a refund column on a non-refundable credit, and FID-CR line A above the tax available.
  Not built: Form RPD-41272, the lump-sum worksheet and FID-CR Supplemental page 2 beyond accepting the
  supplemental rows in compute_fid_cr.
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
        raw = "0" if value in (None, "") else value if isinstance(value, (str, int)) and not isinstance(value, bool) else str(value)
        amount = whole(money(raw))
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


FID_B_PERCENT = Decimal("0.0001")
FID_CR_NONREFUNDABLE = frozenset({"A01", "A02", "A04", "A05", "A07", "F02", "G01", "G05", "H02", "J01",
                                   "L01", "P01", "R01", "R02", "S01", "S02", "S03"})
FID_CR_REFUNDABLE = frozenset({"C03", "C04", "F01", "F03", "F04", "G03", "R03", "S04", "S05", "T02"})
FID_CR_CODES = FID_CR_NONREFUNDABLE | FID_CR_REFUNDABLE
FID_D_REASON_CODES = frozenset(range(1, 12))


def _bl(form, name, value, *, signed=False):
    """Whole-dollar amount for the FID-B/FID-CR/FID-D schedules (Form FID-1 family)."""
    try:
        raw = "0" if value in (None, "") else value if isinstance(value, (str, int)) and not isinstance(value, bool) else str(value)
        amount = whole(money(raw))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(form, name, f"{form} {name}: enter a dollar amount.",
                     f"Type the amount for {name} as a number.") from None
    if not amount.is_finite():
        raise refuse(form, name, f"{form} {name}: enter a limited amount.",
                     f"Type the amount for {name} as a number.")
    if amount < 0 and not signed:
        raise refuse(form, name, f"{form} {name} cannot be negative.",
                     f"Enter zero or a positive amount on {name}.")
    return amount


def _percent4(num, den):
    if den == 0:
        return Decimal("0.0000")
    return (num / den * 100).quantize(FID_B_PERCENT, rounding=ROUND_HALF_UP)


def compute_fid_b_schedule2(*, property_everywhere="0", property_new_mexico="0", payroll_everywhere="0",
                            payroll_new_mexico="0", sales_everywhere="0", sales_new_mexico="0",
                            factors=None, election=False, reviewed=False):
    """2025 FID-B Schedule 2: business income apportionment (property, payroll and sales factors).

    Each factor percentage = inside New Mexico / everywhere x 100, rounded to four decimals. By default the
    factors with a positive everywhere amount are included. Dropping a factor that has a positive everywhere
    amount requires election=True (the caller confirms the single-factor election or insignificant-factor
    basis under the 2025 instructions); otherwise the function refuses. Line 4 = total of the included factor
    percentages; line 4a = count of factors; line 5 = line 4 / line 4a (four decimals).
    """
    require_state_package("NM")
    if not reviewed:
        raise refuse("FID-B", "FID-B Schedule 2", f"{FORM} FID-B Schedule 2: mark the input reviewed before calculating.",
                     "Review the apportionment figures and tick Reviewed.")
    names = ("property", "payroll", "sales")
    pairs = {"property": (property_everywhere, property_new_mexico),
             "payroll": (payroll_everywhere, payroll_new_mexico),
             "sales": (sales_everywhere, sales_new_mexico)}
    parsed = {}
    for name in names:
        ev = _bl("FID-B Schedule 2", f"{name} everywhere", pairs[name][0])
        nm = _bl("FID-B Schedule 2", f"{name} inside New Mexico", pairs[name][1])
        if nm > ev:
            raise refuse("FID-B Schedule 2", name, f"FID-B Schedule 2 {name}: inside New Mexico cannot exceed everywhere.",
                         "Check the everywhere and inside New Mexico amounts.")
        parsed[name] = (ev, nm, _percent4(nm, ev) if ev > 0 else Decimal("0.0000"))
    if factors is None:
        included = [name for name in names if parsed[name][0] > 0]
    else:
        if not isinstance(factors, (list, tuple)) or not factors or set(factors) - set(names) or len(set(factors)) != len(factors):
            raise refuse("FID-B Schedule 2", "factors", "FID-B Schedule 2: factors must be a non-empty subset of property, payroll and sales.",
                         "Enter property, payroll, sales or a subset such as ('sales',).")
        included = list(factors)
    if not included:
        raise refuse("FID-B Schedule 2", "line 4a", "FID-B Schedule 2: at least one factor needs a positive everywhere amount.",
                     "Enter the property, payroll or sales factor amounts.")
    for name in included:
        if parsed[name][0] <= 0:
            raise refuse("FID-B Schedule 2", name, f"FID-B Schedule 2 {name}: the everywhere amount must be greater than zero for an included factor.",
                         "Enter the everywhere amount or leave that factor out.")
    if not election:
        for name in names:
            if name not in included and parsed[name][0] > 0:
                raise refuse("FID-B Schedule 2", name, f"FID-B Schedule 2 {name}: dropping this factor with a positive everywhere amount needs a single-factor election or insignificant-factor basis under the 2025 instructions; pass election=True only when that basis applies.",
                             "Include every factor with a positive everywhere amount, or pass election=True with the documented basis.")
    out = {"kind": "fid_b_schedule2", "included": included, "election": bool(election), "factors": {}}
    for index, name in enumerate(names, start=1):
        ev, nm, pct = parsed[name]
        out["factors"][name] = {"everywhere": ev, "new_mexico": nm, "percent": pct}
        out[str(index)] = pct
    out["4"] = sum((out[str(index)] for index, name in enumerate(names, start=1) if name in included), ZERO)
    out["4a"] = len(included)
    out["5"] = (out["4"] / out["4a"]).quantize(FID_B_PERCENT, rounding=ROUND_HALF_UP)
    return out


def compute_fid_b_schedule1(income_rows=None, *, deductions=None, lump_sum=None, schedule2=None,
                            domiciled=None, reviewed=False):
    """2025 FID-B Schedule 1 lines 1-16: computation of the New Mexico percentage.

    income_rows: {line 1-7: {"gross": column 1, "expenses": column 2, "nm": column 4 (optional)}}.
    Column 3 = column 1 - column 2. Column 4 cannot exceed column 3; when column 3 is negative, column 4
    must be zero or a loss. Lines 1, 2 and 7 take the net amount when domiciled is true and 0 when false if
    nm is omitted; line 6 takes net x Schedule 2 line 5 when the schedule 2 result is given (otherwise enter
    nm). Lines 3-5 require nm.
    deductions: {"9", "10", "11": column 3 amount} (column 4 = column 3 x line 8 column 4 / column 3).
    lump_sum: optional {"gross": ordinary income (column 1), "taxable": taxable portion earned in New
    Mexico (column 2), "nm": allocation (defaults to taxable)}.
    Line 8 = 1..7; line 8a = line 8 column 4 / column 3 (percent, four decimals); line 12 = 9..11;
    line 13 = 8 - 12; line 15 = 13 + 14; line 16 = line 15 column 4 / column 3 to four decimals (not below
    zero; capped at 100% when a loss was allocated out of New Mexico). Line 16 goes to FID-1 line 6.
    """
    require_state_package("NM")
    if not reviewed:
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    income_rows = {} if income_rows is None else income_rows
    deductions = {} if deductions is None else deductions
    if not isinstance(income_rows, dict) or not isinstance(deductions, dict):
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1: income_rows and deductions must be mappings of line numbers.",
                     "Use {'1': {'gross': ..., 'expenses': ..., 'nm': ...}} for each line.")
    if domiciled not in (None, True, False):
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1: domiciled must be true or false.",
                     "Set domiciled to true for a New Mexico domiciled estate or trust and false otherwise.")
    unknown = sorted(set(income_rows) - {str(i) for i in range(1, 8)})
    if unknown:
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1 has no income line {unknown[0]}.",
                     "Enter only lines 1-7.")
    unknown = sorted(set(deductions) - {"9", "10", "11"})
    if unknown:
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1 has no deduction line {unknown[0]}.",
                     "Enter only lines 9-11.")
    if schedule2 is not None and (not isinstance(schedule2, dict) or schedule2.get("kind") != "fid_b_schedule2"):
        raise refuse("FID-B", "FID-B Schedule 1", f"{FORM} FID-B Schedule 1 line 6: schedule2 must be the result of compute_fid_b_schedule2.",
                     "Calculate FID-B Schedule 2 first.")
    rows, any_nm_negative = [], False
    for line in range(1, 8):
        present = str(line) in income_rows
        raw = income_rows.get(str(line), {})
        if not isinstance(raw, dict) or set(raw) - {"gross", "expenses", "nm"}:
            raise refuse("FID-B", f"FID-B Schedule 1 line {line}", f"{FORM} FID-B Schedule 1 line {line}: give gross, expenses and optional nm only.",
                         "Use {'gross': ..., 'expenses': ..., 'nm': ...} for that income line.")
        gross = _bl("FID-B Schedule 1", f"line {line} column 1", raw.get("gross", "0"), signed=True)
        expenses = _bl("FID-B Schedule 1", f"line {line} column 2", raw.get("expenses", "0"))
        net = gross - expenses
        nm_given = "nm" in raw and raw["nm"] not in (None, "")
        if line == 6 and schedule2 is not None:
            if nm_given:
                raise refuse("FID-B", "FID-B Schedule 1 line 6", f"{FORM} FID-B Schedule 1 line 6: give either the allocation to New Mexico or the Schedule 2 result, not both.",
                             "Clear column 4 on line 6 or omit the schedule2 result.")
            nm = whole(net * schedule2["5"] / 100)
        elif nm_given:
            nm = _bl("FID-B Schedule 1", f"line {line} column 4", raw["nm"], signed=True)
        elif line in (1, 2, 7):
            if not present and net == 0:
                nm = ZERO
            elif domiciled is None:
                raise refuse("FID-B", f"FID-B Schedule 1 line {line}", f"{FORM} FID-B Schedule 1 line {line}: give the allocation to New Mexico or say whether the fiduciary is domiciled in New Mexico.",
                             "Enter nm for that line, or pass domiciled=true or false.")
            else:
                nm = net if domiciled else ZERO
        elif present:
            raise refuse("FID-B", f"FID-B Schedule 1 line {line}", f"{FORM} FID-B Schedule 1 line {line}: enter the allocation to New Mexico in column 4.",
                         "Enter nm for that income line.")
        else:
            nm = ZERO
        if net >= 0 and (nm < 0 or nm > net):
            raise refuse("FID-B", f"FID-B Schedule 1 line {line}", f"{FORM} FID-B Schedule 1 line {line}: column 4 cannot be negative or exceed column 3 (net).",
                         "Enter an allocation from 0 to the net amount in column 3.")
        if net < 0 and nm > 0:
            raise refuse("FID-B", f"FID-B Schedule 1 line {line}", f"{FORM} FID-B Schedule 1 line {line}: a positive allocation is not allowed when column 3 is a loss.",
                         "Enter zero or a loss (not more than zero) in column 4.")
        if nm < 0:
            any_nm_negative = True
        rows.append({"line": str(line), "1": gross, "2": expenses, "3": net, "4": nm})
    l8 = {key: sum((r[key] for r in rows), ZERO) for key in ("1", "2", "3", "4")}
    pct8a = _percent4(l8["4"], l8["3"]) if l8["3"] > 0 else Decimal("0.0000")
    if l8["3"] <= 0 and l8["4"] < 0:
        any_nm_negative = True
    ded_rows = []
    for key in ("9", "10", "11"):
        raw = deductions.get(key, "0")
        if isinstance(raw, dict):
            if set(raw) != {"col3"}:
                raise refuse("FID-B", f"FID-B Schedule 1 line {key}", f"{FORM} FID-B Schedule 1 line {key}: give col3 only; column 4 is computed from line 8a.",
                             "Enter the column 3 deduction amount.")
            raw = raw["col3"]
        c3 = _bl("FID-B Schedule 1", f"line {key} column 3", raw)
        if c3 == 0:
            c4 = ZERO
        elif l8["3"] <= 0 or l8["4"] < 0:
            raise refuse("FID-B", f"FID-B Schedule 1 line {key}", f"{FORM} FID-B Schedule 1 line {key}: line 8 column 3 must be greater than zero and column 4 cannot be negative to allocate deductions on lines 9-11.",
                         "Check the allocations on lines 1-7, or leave lines 9-11 at zero.")
        else:
            c4 = whole(c3 * l8["4"] / l8["3"])
        ded_rows.append({"line": key, "3": c3, "4": c4})
    l12 = {key: sum((r[key] for r in ded_rows), ZERO) for key in ("3", "4")}
    l13 = {"3": l8["3"] - l12["3"], "4": l8["4"] - l12["4"]}
    if lump_sum is None:
        l14 = {"1": ZERO, "2": ZERO, "4": ZERO}
    else:
        if not isinstance(lump_sum, dict) or set(lump_sum) - {"gross", "taxable", "nm"} or "gross" not in lump_sum or "taxable" not in lump_sum:
            raise refuse("FID-B", "FID-B Schedule 1 line 14", f"{FORM} FID-B Schedule 1 line 14: give gross, taxable and optional nm.",
                         "Use {'gross': ..., 'taxable': ..., 'nm': ...}.")
        gross14 = _bl("FID-B Schedule 1", "line 14 column 1", lump_sum["gross"])
        taxable14 = _bl("FID-B Schedule 1", "line 14 column 2", lump_sum["taxable"])
        nm14 = _bl("FID-B Schedule 1", "line 14 column 4", lump_sum.get("nm", taxable14), signed=True)
        l14 = {"1": gross14, "2": taxable14, "4": nm14}
        if nm14 < 0:
            any_nm_negative = True
    l15 = {"3": l13["3"] + l14["2"], "4": l13["4"] + l14["4"]}
    if l15["3"] == 0:
        if l15["4"] != 0:
            raise refuse("FID-B", "FID-B Schedule 1 line 16", f"{FORM} FID-B Schedule 1 line 16: line 15 column 3 must be greater than zero to compute the New Mexico percentage.",
                         "Check the income and deduction amounts.")
        pct16 = Decimal("0.0000")
    else:
        pct16 = _percent4(l15["4"], l15["3"])
        if pct16 < 0:
            pct16 = Decimal("0.0000")
        elif pct16 > 100:
            pct16 = Decimal("100.0000")  # cap when a loss was allocated outside New Mexico
    out = {"kind": "fid_b_schedule1", "rows": rows, "domiciled": domiciled, "deductions": ded_rows,
           "line_14": l14, "8a": pct8a, "16": pct16}
    out.update({f"8_{k}": v for k, v in l8.items()})
    out.update({f"12_{k}": v for k, v in l12.items()})
    out.update({f"13_{k}": v for k, v in l13.items()})
    out.update({f"15_{k}": v for k, v in l15.items()})
    return out


def compute_fid_b(*, income_rows=None, deductions=None, lump_sum=None, schedule2=None, schedule2_inputs=None,
                  domiciled=None, reviewed=False):
    """FID-B Schedules 1 and 2 together; returns the percentage (line 16) for FID-1 line 6."""
    require_state_package("NM")
    if not reviewed:
        raise refuse("FID-B", "FID-B", f"{FORM} FID-B: mark the input reviewed before calculating.",
                     "Review the figures and tick Reviewed.")
    if schedule2 is not None and schedule2_inputs is not None:
        raise refuse("FID-B", "FID-B", f"{FORM} FID-B: give either schedule2 or schedule2_inputs, not both.",
                     "Keep one and clear the other.")
    if schedule2 is None and schedule2_inputs is not None:
        if not isinstance(schedule2_inputs, dict):
            raise refuse("FID-B", "FID-B", f"{FORM} FID-B: schedule2_inputs must be a mapping of Schedule 2 factor amounts.",
                         "Use {'property_everywhere': ..., 'property_new_mexico': ..., ...}.")
        schedule2 = compute_fid_b_schedule2(**schedule2_inputs, reviewed=True)
    s1 = compute_fid_b_schedule1(income_rows=income_rows, deductions=deductions, lump_sum=lump_sum,
                                 schedule2=schedule2, domiciled=domiciled, reviewed=True)
    return {"kind": "fid_b", "schedule_2": schedule2, "schedule_1": s1, "percentage": s1["16"]}


def compute_fid_cr(credits=None, *, tax_available, supplemental=None, reviewed=False):
    """2025 Schedule FID-CR: New Mexico fiduciary tax credit schedule.

    credits: up to five rows on the form; supplemental: optional list of additional rows (FID-CR Supplemental
    page 2). Each row is {"code": credit type code, "approval": optional credit approval number, "applied":
    column C amount, "refundable": column D amount}. Only refundable credit codes (C03, C04, F01, F03, F04,
    G03, R03, S04, S05, T02) may use column D. Line A = sum of column C and cannot exceed tax_available
    (FID-1 line 9 minus line 10); line B = sum of column D. Line A goes to FID-1 line 11 and line B to
    FID-1 line 34.
    """
    require_state_package("NM")
    if not reviewed:
        raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR: mark the input reviewed before calculating.",
                     "Review the credit backup and tick Reviewed.")
    credits = [] if credits is None else credits
    supplemental = [] if supplemental is None else supplemental
    if not isinstance(credits, list) or not isinstance(supplemental, list):
        raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR: credits and supplemental must be lists of credit rows.",
                     "Enter one row per credit with code, approval number, applied and refundable amounts.")
    if len(credits) > 5:
        raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR has five rows on the form.",
                     "Put the first five credits on FID-CR and the rest in supplemental (FID-CR Supplemental page 2).")
    allowed = {"code", "approval", "applied", "refundable"}
    rows, total_applied, total_refund = [], ZERO, ZERO
    for number, item in enumerate(list(credits) + list(supplemental), start=1):
        if not isinstance(item, dict) or not {"code"} <= set(item) <= allowed:
            raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR row {number}: give code, approval number, applied and refundable amounts.",
                         "Use {'code': 'A01', 'approval': '...', 'applied': ..., 'refundable': ...}.")
        code = item["code"].strip().upper() if isinstance(item["code"], str) else ""
        if code not in FID_CR_CODES:
            raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR row {number}: credit type code {item['code']!r} is not on the 2025 list.",
                         "Use a credit type code printed on the 2025 FID-CR, such as A01, F01 or S04.")
        approval = item.get("approval", "")
        if approval is None:
            approval = ""
        if not isinstance(approval, str) or len(approval.strip()) > 40:
            raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR row {number}: the credit approval number must be text of 40 characters or less.",
                         "Enter the approval number from the approval letter, or leave it blank.")
        applied = _bl("FID-CR", f"row {number} column C", item.get("applied", "0"))
        refundable = _bl("FID-CR", f"row {number} column D", item.get("refundable", "0"))
        if code in FID_CR_NONREFUNDABLE and refundable > 0:
            raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR row {number}: code {code} is non-refundable and may be claimed in column C only.",
                         "Move the amount to column C or remove column D for that credit.")
        if applied == 0 and refundable == 0:
            raise refuse("FID-CR", "FID-CR", f"{FORM} FID-CR row {number}: enter an amount applied or refunded.",
                         "Enter the column C or column D amount for that credit, or remove the row.")
        rows.append({"code": code, "approval": approval.strip(), "applied": applied, "refundable": refundable})
        total_applied += applied
        total_refund += refundable
    available = _bl("FID-CR", "tax available (FID-1 line 9 minus line 10)", tax_available)
    if total_applied > available:
        raise refuse("FID-CR", "FID-CR line A", f"{FORM} FID-CR line A: credits applied ({total_applied}) exceed the income tax available ({available}).",
                     "Reduce column C so line A is not more than FID-1 line 9 minus line 10.")
    return {"kind": "fid_cr", "rows": rows, "rows_on_form": min(len(credits), 5),
            "supplemental_rows": len(supplemental), "A": total_applied, "B": total_refund,
            "tax_available": available}


def _reason_code(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    return value if type(value) is int and value in FID_D_REASON_CODES else None


def compute_fid_d(beneficiaries=None, *, allocable_net_income=None, composite_tax=None, reviewed=False):
    """2025 Schedule FID-D: detail of beneficiary withholding and composite tax.

    beneficiaries: up to 50 dicts {"resident": "N" or "R", "withholding_required": "Y" or "N",
    "reason_code" (required 1-11 when withholding_required is N), "net_income" (line 7), "withholding"
    (line 8, optional) and "composite" (line 9, optional)}. Withholding applies to non-resident beneficiaries
    and composite tax is paid for non-resident beneficiaries who elect it. Line 7 total ties to FID-1 line 13
    when allocable_net_income is given; line 9 total ties to FID-1 line 21 when composite_tax is given.
    51 or more beneficiaries require electronic filing and are refused here.
    """
    require_state_package("NM")
    if not reviewed:
        raise refuse("FID-D", "FID-D", f"{FORM} FID-D: mark the input reviewed before calculating.",
                     "Review the beneficiary list and tick Reviewed.")
    beneficiaries = [] if beneficiaries is None else beneficiaries
    if not isinstance(beneficiaries, list):
        raise refuse("FID-D", "FID-D", f"{FORM} FID-D: give a list of beneficiary rows.",
                     "Enter one row per beneficiary.")
    if len(beneficiaries) > 50:
        raise refuse("FID-D", "FID-D", f"{FORM} FID-D: 51 or more beneficiaries require electronic filing.",
                     "This workpaper holds up to 50 beneficiary rows.")
    allowed = {"resident", "withholding_required", "reason_code", "net_income", "withholding", "composite"}
    rows, total7, total8, total9 = [], ZERO, ZERO, ZERO
    for index, item in enumerate(beneficiaries, start=1):
        if not isinstance(item, dict) or not {"resident", "withholding_required", "net_income"} <= set(item) <= allowed:
            raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: give resident, withholding_required and net_income (optional reason_code, withholding, composite).",
                         "Use {'resident': 'N', 'withholding_required': 'Y', 'net_income': ...}.")
        resident = item["resident"].strip().upper() if isinstance(item["resident"], str) else ""
        required = item["withholding_required"].strip().upper() if isinstance(item["withholding_required"], str) else ""
        if resident not in ("N", "R"):
            raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: resident must be N or R.",
                         "Use N for a non-resident beneficiary and R for a resident beneficiary.")
        if required not in ("Y", "N"):
            raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: withholding_required must be Y or N.",
                         "Use Y when withholding is required and N when a reason code applies.")
        raw_reason = item.get("reason_code")
        if required == "N":
            code = _reason_code(raw_reason)
            if code is None:
                raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: withholding_required is N, so give a reason code from 1 to 11.",
                             "Enter the Table T2 reason code (1-11) from the FID-D instructions.")
            reason = code
        else:
            if raw_reason not in (None, ""):
                raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: omit reason_code when withholding_required is Y.",
                             "Clear the reason code or change withholding_required to N.")
            if resident == "R":
                raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: withholding applies to non-resident beneficiaries.",
                             "Use N for a non-resident beneficiary or set withholding_required to N with a reason code.")
            reason = None
        net = _bl("FID-D", f"row {index} line 7", item["net_income"])
        withholding = _bl("FID-D", f"row {index} line 8", item.get("withholding", "0"))
        composite = _bl("FID-D", f"row {index} line 9", item.get("composite", "0"))
        if resident == "R" and composite > 0:
            raise refuse("FID-D", "FID-D", f"{FORM} FID-D row {index}: composite tax applies to non-resident beneficiaries.",
                         "Set composite to zero for a resident beneficiary.")
        rows.append({"resident": resident, "withholding_required": required, "reason_code": reason,
                     "net_income": net, "withholding": withholding, "composite": composite})
        total7 += net
        total8 += withholding
        total9 += composite
    if allocable_net_income is not None:
        expected7 = _bl("FID-D", "FID-1 line 13 allocable net income", allocable_net_income)
        if total7 != expected7:
            raise refuse("FID-D", "FID-D line 7", f"{FORM} FID-D: the line 7 total ({total7}) must equal FID-1 line 13 ({expected7}).",
                         "Adjust the beneficiary shares of allocable net income so the total equals FID-1 line 13.")
    if composite_tax is not None:
        expected9 = _bl("FID-D", "FID-1 line 21 composite tax", composite_tax)
        if total9 != expected9:
            raise refuse("FID-D", "FID-D line 9", f"{FORM} FID-D: the line 9 total ({total9}) must equal FID-1 line 21 ({expected9}).",
                         "Adjust the beneficiary composite tax amounts so the total equals FID-1 line 21.")
    return {"kind": "fid_d", "rows": rows, "line7_total": total7, "line8_total": total8, "line9_total": total9}
