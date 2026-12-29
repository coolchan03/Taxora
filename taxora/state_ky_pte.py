"""Kentucky 2025 Form PTE (pass-through entity income and LLET return): Parts I-III and worksheets.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json;
revenue.ky.gov):
  PTE-2025.pdf (41APTE (10-25), pages 1-4 and 10-11), PTE-instructions-2025.pdf (including the Excess Net
  Passive Income Tax Worksheet and Built-in Gains Tax Worksheet, page 19).

Rules read from the form and instructions:
  Part I ordinary income: 11 = line 1 plus lines 2 through 10; 20 = lines 12 through 19 (line 12 reserved);
  21 = 11 - 20 (may be a loss).
  Part II LLET: 3 = 1 + 2; 6 = greater of 3 - 4 - 5 or the $175 minimum; 7 = estimated LLET payments;
  16 = max(0, (6 + 14 + 15) minus lines 7 through 13); 17 = max(0, lines 7 through 13 minus (6 + 14 + 15));
  22 = 17 minus lines 18 through 21. Line 12 takes the Part III line 13 credit to LLET and line 18 is the
  Part III line 8 LLET overpayment credited to income tax.
  Part III income tax: S corporation 4 = 1 + 2 + 3 (not below zero); partnership electing to pay tax for its
  partners after an IRS audit (KRS 141.211(4)) skips to line 4 and enters that tax on line 4. Then line 8 =
  Part II line 18; 11 = max(0, (4 + 10) minus lines 5 through 9); 12 = max(0, lines 5 through 9 minus
  (4 + 10)); 17 = 12 minus lines 13 through 16.
  Excess Net Passive Income Tax Worksheet: 3 = 25% of line 1 (if line 2 is less, no tax); 4 = line 2 - 3;
  6 = line 2 - line 5; 7 = line 4 / line 2; 8 = line 6 x line 7; 10 = lesser of line 8 or line 9; 12 = line 10
  x line 11 percentage; 13 = 5% of line 12.
  Built-in Gains Tax Worksheet: 3 = lesser of line 1 or line 2; 5 = max(0, line 3 - line 4); 7 = line 5 x
  line 6 percentage; 8 = 5% of line 7.
  Whole dollars, half-up. Refused: unreviewed input, reserved line 12 in Part I, negative amounts other than
  line 1/line 21, partners' entries on an S corporation return and S corporation entries on a partnership
  return, credits above the overpayment, a partnership or corporate income tax rate claim outside the form.
  Entered, not computed: addition/subtraction lines, Schedule L amounts, credits, payments, Schedule K,
  composite and nonresident withholding returns.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse
from .state_ky_720 import compute_ky_schedule_l

ZERO = Decimal(0)
RATE = Decimal("0.05")
LLET_MIN = Decimal(175)
ADDITIONS = {str(n) for n in range(2, 11)}
SUBTRACTIONS = {str(n) for n in range(13, 20)}
SOURCES = (
    "https://revenue.ky.gov/Forms/Form%20PTE%20%2810-25%29.pdf",
    "https://revenue.ky.gov/Forms/INSTR-41APTE%28I%29%20%282025%29.pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form PTE and instructions (revenue.ky.gov)."
_FORM = "Form PTE"
ENTRY_CAPTIONS = {
    "entity_type": "Part III entity type: s_corp or partnership",
    "federal_ordinary_income": "Part I line 1: federal ordinary income (loss)",
    "additions": "Part I additions lines 2-10, as line=amount pairs separated by commas",
    "subtractions": "Part I subtractions lines 13-19, as line=amount pairs separated by commas",
    "schedule_l": "Schedule L result (computed by compute_ky_schedule_l; blank uses the $175 minimum)",
    "llet_recapture": "Part II line 2: LLET tax credit recapture",
    "llet_k1_credit": "Part II line 4: nonrefundable LLET credit from K-1s",
    "llet_nonrefundable_credits": "Part II line 5: nonrefundable tax credits",
    "llet_estimated": "Part II line 7: estimated LLET payments",
    "llet_refundable_credits": "Part II line 8: refundable tax credits",
    "llet_extension": "Part II line 10: LLET extension payment",
    "llet_prior_year_credit": "Part II line 11: prior year's LLET credit",
    "llet_paid_original": "Part II line 13: LLET paid on original return",
    "llet_overpayment_original": "Part II line 14: LLET overpayment on original return",
    "llet_penalty": "Part II line 15: estimated tax penalty",
    "llet_credit_to_income": "Part II line 18: LLET overpayment credited to 2025 income tax (also Part III line 8)",
    "llet_credit_to_interest": "Part II line 19: overpayment credited to 2025 interest",
    "llet_credit_to_penalty": "Part II line 20: overpayment credited to 2025 late file/pay penalty",
    "llet_credit_to_2026": "Part II line 21: overpayment credited to 2026 LLET",
    "excess_net_passive_income_tax": "Part III line 1: excess net passive income tax (S corporation)",
    "built_in_gains_tax": "Part III line 2: built-in gains tax (S corporation)",
    "lifo_installment": "Part III line 3: LIFO recapture installment (S corporation)",
    "partnership_audit_tax": "Part III line 4: partnership tax elected after an IRS audit (partnership only)",
    "income_estimated": "Part III line 5: estimated income tax payments",
    "income_extension": "Part III line 6: extension payment",
    "income_prior_year_credit": "Part III line 7: prior year's credit",
    "income_paid_original": "Part III line 9: income tax paid on original return",
    "income_overpayment_original": "Part III line 10: income tax overpayment on original return",
    "credit_to_llet": "Part III line 13: overpayment credited to 2025 LLET (also Part II line 12)",
    "income_credit_to_interest": "Part III line 14: overpayment credited to 2025 interest",
    "income_credit_to_penalty": "Part III line 15: overpayment credited to 2025 late file/pay penalty",
    "income_credit_to_2026": "Part III line 16: overpayment credited to 2026 income tax",
}


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, value, *, signed=False):
    if value in (None, ""):
        value = "0"
    try:
        m = _w(money(value) if not isinstance(value, Decimal) else value)
    except Exception as exc:
        raise refuse(_FORM, "n/a", f"{_FORM} {label}: {exc}", f"Enter a dollar amount for {label}.")
    if m < 0 and not signed:
        raise refuse(_FORM, "n/a", f"{_FORM} {label} cannot be negative.", f"Enter zero or a positive amount for {label}.")
    return m


def _lines(table, allowed, part):
    out = {}
    for key, value in (table or {}).items():
        line = str(key).strip()
        if line not in allowed:
            if line == "12":
                raise refuse(_FORM, f"Part {part} line 12", f"{_FORM} Part {part} line 12 is reserved for future use.",
                             f"Leave Part {part} line 12 blank.")
            raise refuse(_FORM, f"Part {part} line {line}", f"{_FORM} Part {part} has no line {line}.",
                         f"Use a line listed on Part {part}.")
        out[line] = _a(f"Part {part} line {line}", value)
    return out


def _schedule_e1(schedule_l):
    if schedule_l is None:
        return LLET_MIN
    if not isinstance(schedule_l, dict):
        raise refuse(_FORM, "Schedule L", f"{_FORM} schedule_l must be the result of compute_ky_schedule_l.",
                     "Calculate Schedule L first.")
    e1 = schedule_l.get("sl_e1", schedule_l.get("e1"))
    if e1 is None:
        raise refuse(_FORM, "Schedule L", f"{_FORM} schedule_l has no Section E line 1 amount.",
                     "Pass the result of compute_ky_schedule_l.")
    e1 = _a("Schedule L Section E line 1", e1)
    if e1 < LLET_MIN:
        raise refuse(_FORM, "Schedule L", f"{_FORM} Schedule L Section E line 1 cannot be less than the $175 minimum.",
                     "Use $175 or more on Schedule L Section E line 1.")
    return e1


def compute_ky_pte_built_in_gains_tax(*, built_in_gains="0", built_in_losses="0", taxable_income="0",
                                      deduction_1374b2="0", apportionment_percent="100"):
    """Built-in Gains Tax Worksheet (Form PTE instructions page 19): lines 1-8, whole dollars."""
    require_state_package("KY")
    gains = _a("Built-in gains worksheet line 1 built-in gains", built_in_gains)
    losses = _a("Built-in gains worksheet line 1 built-in losses", built_in_losses)
    l1 = max(ZERO, gains - losses)
    l2 = _a("Built-in gains worksheet line 2 taxable income", taxable_income, signed=True)
    l3 = min(l1, l2)
    l4 = _a("Built-in gains worksheet line 4 IRC 1374(b)(2) deduction", deduction_1374b2)
    l5 = max(ZERO, l3 - l4)
    l6 = _a("Built-in gains worksheet line 6 apportionment percentage", apportionment_percent)
    if l6 > 100:
        raise refuse(_FORM, "Built-in gains worksheet 6", f"{_FORM} Built-in Gains Tax Worksheet line 6 percentage cannot be more than 100.",
                     "Enter 100 or the last C corporation Schedule A apportionment percentage.")
    l7 = _w(l5 * l6 / 100)
    l8 = _w(l7 * RATE)
    return {"big_1": l1, "big_2": l2, "big_3": l3, "big_4": l4, "big_5": l5, "big_6": l6, "big_7": l7, "big_8": l8,
            "sources": SOURCES, "verification": VERIFICATION}


def compute_ky_pte_excess_net_passive_income_tax(*, gross_receipts="0", passive_investment_income="0",
                                                  deductions_directly_connected="0", taxable_income="0",
                                                  apportionment_percent="100"):
    """Excess Net Passive Income Tax Worksheet (Form PTE instructions page 19): lines 1-13, whole dollars."""
    require_state_package("KY")
    l1 = _a("Excess net passive income worksheet line 1 gross receipts", gross_receipts)
    l2 = _a("Excess net passive income worksheet line 2 passive investment income", passive_investment_income)
    l3 = _w(l1 * Decimal("0.25"))
    out = {"enpi_1": l1, "enpi_2": l2, "enpi_3": l3, "liable": False}
    if l2 < l3:
        out.update({f"enpi_{n}": ZERO for n in range(4, 14)})
        return {**out, "sources": SOURCES, "verification": VERIFICATION}
    l4 = l2 - l3
    l5 = _a("Excess net passive income worksheet line 5 deductions", deductions_directly_connected)
    l6 = l2 - l5
    if l6 <= 0:
        raise refuse(_FORM, "Excess net passive income worksheet 6", f"{_FORM} Excess Net Passive Income Tax Worksheet line 6 net passive income must be positive.",
                     "Check lines 2 and 5.")
    l7 = l4 / l2
    l8 = _w(l6 * l7)
    l9 = _a("Excess net passive income worksheet line 9 taxable income", taxable_income, signed=True)
    l10 = max(ZERO, min(l8, l9))
    l11 = _a("Excess net passive income worksheet line 11 apportionment percentage", apportionment_percent)
    if l11 > 100:
        raise refuse(_FORM, "Excess net passive income worksheet 11", f"{_FORM} Excess Net Passive Income Tax Worksheet line 11 percentage cannot be more than 100.",
                     "Enter 100 or the Schedule A apportionment percentage.")
    l12 = _w(l10 * l11 / 100)
    l13 = _w(l12 * RATE)
    out.update({"enpi_4": l4, "enpi_5": l5, "enpi_6": l6, "enpi_7": l7, "enpi_8": l8, "enpi_9": l9, "enpi_10": l10,
                "enpi_11": l11, "enpi_12": l12, "enpi_13": l13, "liable": True})
    return {**out, "sources": SOURCES, "verification": VERIFICATION}


def compute_ky_pte(*, entity_type="s_corp", federal_ordinary_income="0", additions=None, subtractions=None,
                   schedule_l=None, llet_recapture="0", llet_k1_credit="0", llet_nonrefundable_credits="0",
                   llet_estimated="0", llet_refundable_credits="0", llet_extension="0",
                   llet_prior_year_credit="0", llet_paid_original="0", llet_overpayment_original="0",
                   llet_penalty="0", llet_credit_to_income="0", llet_credit_to_interest="0",
                   llet_credit_to_penalty="0", llet_credit_to_2026="0",
                   excess_net_passive_income_tax="0", built_in_gains_tax="0", lifo_installment="0",
                   partnership_audit_tax="0", income_estimated="0", income_extension="0",
                   income_prior_year_credit="0", income_paid_original="0", income_overpayment_original="0",
                   credit_to_llet="0", income_credit_to_interest="0", income_credit_to_penalty="0",
                   income_credit_to_2026="0", reviewed=False):
    """Kentucky 2025 Form PTE: Part I lines 1-21, Part II LLET lines 1-22 and Part III lines 1-17."""
    require_state_package("KY")
    if reviewed is not True:
        raise refuse(_FORM, "n/a", f"{_FORM} input must be reviewed.", "Review the federal Form 1120-S or 1065 and tick Reviewed.")
    if entity_type not in ("s_corp", "partnership"):
        raise refuse(_FORM, "Entity type", f"{_FORM} entity_type must be s_corp or partnership.",
                     "Choose S corporation or partnership.")
    add = _lines(additions, ADDITIONS, "I")
    sub = _lines(subtractions, SUBTRACTIONS, "I")
    l1 = _a("Part I line 1 federal ordinary income", federal_ordinary_income, signed=True)
    l11 = l1 + sum(add.values(), ZERO)
    l20 = sum(sub.values(), ZERO)
    l21 = l11 - l20
    p1 = {"p1_1": l1, "p1_11": l11, "p1_20": l20, "p1_21": l21}
    for line in range(2, 11):
        p1[f"p1_{line}"] = add.get(str(line), ZERO)
    for line in range(12, 20):
        p1[f"p1_{line}"] = sub.get(str(line), ZERO)

    enpi = _a("Part III line 1 excess net passive income tax", excess_net_passive_income_tax)
    big = _a("Part III line 2 built-in gains tax", built_in_gains_tax)
    lifo = _a("Part III line 3 LIFO recapture installment", lifo_installment)
    audit_tax = _a("Part III line 4 partnership audit tax", partnership_audit_tax)
    if entity_type == "partnership":
        if enpi or big or lifo:
            raise refuse(_FORM, "4", f"{_FORM} Part III lines 1-3 apply to S corporations only; a partnership skips to line 4.",
                         "Clear lines 1 through 3 for a partnership.")
        p3_1 = p3_2 = p3_3 = ZERO
        p3_4 = audit_tax
    else:
        if audit_tax:
            raise refuse(_FORM, "4", f"{_FORM} Part III line 4 partnership audit tax applies to partnerships only.",
                         "Clear line 4 for an S corporation.")
        p3_1, p3_2, p3_3 = enpi, big, lifo
        p3_4 = max(ZERO, p3_1 + p3_2 + p3_3)
    p3_5 = _a("Part III line 5 estimated income tax payments", income_estimated)
    p3_6 = _a("Part III line 6 extension payment", income_extension)
    p3_7 = _a("Part III line 7 prior year's credit", income_prior_year_credit)
    p3_8 = _a("Part III line 8 LLET overpayment from Part II line 18", llet_credit_to_income)
    p3_9 = _a("Part III line 9 income tax paid on original return", income_paid_original)
    p3_10 = _a("Part III line 10 income tax overpayment on original return", income_overpayment_original)
    paid3 = p3_5 + p3_6 + p3_7 + p3_8 + p3_9
    p3_11 = max(ZERO, p3_4 + p3_10 - paid3)
    p3_12 = max(ZERO, paid3 - (p3_4 + p3_10))
    p3_13 = _a("Part III line 13 credited to 2025 LLET", credit_to_llet)
    p3_14 = _a("Part III line 14 credited to 2025 interest", income_credit_to_interest)
    p3_15 = _a("Part III line 15 credited to 2025 late file/pay penalty", income_credit_to_penalty)
    p3_16 = _a("Part III line 16 credited to 2026 income tax", income_credit_to_2026)
    if p3_13 > p3_12 or p3_13 + p3_14 + p3_15 + p3_16 > p3_12:
        raise refuse(_FORM, "13", f"{_FORM} Part III lines 13-16 credits cannot be more than the overpayment on line 12 ({p3_12}).",
                     "Reduce the credits on lines 13 through 16.")
    p3_17 = p3_12 - (p3_13 + p3_14 + p3_15 + p3_16)

    p2_1 = _schedule_e1(schedule_l)
    p2_2 = _a("Part II line 2 tax credit recapture", llet_recapture)
    p2_3 = p2_1 + p2_2
    p2_4 = _a("Part II line 4 LLET credit from K-1s", llet_k1_credit)
    p2_5 = _a("Part II line 5 nonrefundable credits", llet_nonrefundable_credits)
    p2_6 = max(LLET_MIN, p2_3 - p2_4 - p2_5)
    p2_7 = _a("Part II line 7 estimated LLET payments", llet_estimated)
    p2_8 = _a("Part II line 8 refundable tax credits", llet_refundable_credits)
    p2_10 = _a("Part II line 10 LLET extension payment", llet_extension)
    p2_11 = _a("Part II line 11 prior year's LLET credit", llet_prior_year_credit)
    p2_12 = p3_13
    p2_13 = _a("Part II line 13 LLET paid on original return", llet_paid_original)
    p2_14 = _a("Part II line 14 LLET overpayment on original return", llet_overpayment_original)
    p2_15 = _a("Part II line 15 estimated tax penalty", llet_penalty)
    paid2 = p2_7 + p2_8 + p2_10 + p2_11 + p2_12 + p2_13
    p2_16 = max(ZERO, p2_6 + p2_14 + p2_15 - paid2)
    p2_17 = max(ZERO, paid2 - (p2_6 + p2_14 + p2_15))
    p2_18 = p3_8
    p2_19 = _a("Part II line 19 credited to 2025 interest", llet_credit_to_interest)
    p2_20 = _a("Part II line 20 credited to 2025 late file/pay penalty", llet_credit_to_penalty)
    p2_21 = _a("Part II line 21 credited to 2026 LLET", llet_credit_to_2026)
    if p2_18 > p2_17 or p2_18 + p2_19 + p2_20 + p2_21 > p2_17:
        raise refuse(_FORM, "18", f"{_FORM} Part II lines 18-21 credits cannot be more than the overpayment on line 17 ({p2_17}).",
                     "Reduce the credits on lines 18 through 21.")
    p2_22 = p2_17 - (p2_18 + p2_19 + p2_20 + p2_21)

    return {**p1,
            "p2_1": p2_1, "p2_2": p2_2, "p2_3": p2_3, "p2_4": p2_4, "p2_5": p2_5, "p2_6": p2_6, "p2_7": p2_7,
            "p2_8": p2_8, "p2_9": ZERO, "p2_10": p2_10, "p2_11": p2_11, "p2_12": p2_12, "p2_13": p2_13,
            "p2_14": p2_14, "p2_15": p2_15, "p2_16": p2_16, "p2_17": p2_17, "p2_18": p2_18, "p2_19": p2_19,
            "p2_20": p2_20, "p2_21": p2_21, "p2_22": p2_22,
            "p3_1": p3_1, "p3_2": p3_2, "p3_3": p3_3, "p3_4": p3_4, "p3_5": p3_5, "p3_6": p3_6, "p3_7": p3_7,
            "p3_8": p3_8, "p3_9": p3_9, "p3_10": p3_10, "p3_11": p3_11, "p3_12": p3_12, "p3_13": p3_13,
            "p3_14": p3_14, "p3_15": p3_15, "p3_16": p3_16, "p3_17": p3_17,
            "sources": SOURCES, "verification": VERIFICATION}
