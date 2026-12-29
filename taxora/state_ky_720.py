"""Kentucky 2025 Form 720 (corporation income tax and LLET return): Parts I-III and Schedule L.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json;
revenue.ky.gov):
  720-2025.pdf (41A720 (10-25), pages 1-5 and 8-9), 720-instructions-2025.pdf.

Rules read from the form and instructions:
  Part I: 21 = lines 1 through 20; 40 = 21 less lines 22 through 39; 41 = 40 or the Schedule A apportioned
  amount (Part II, line 8); 42 = NOLD (zero when line 41 is negative, not more than line 41); 43 = 41 - 42,
  not below zero.
  Part II LLET: 3 = 1 + 2; 6 = greater of 3 - 4 - 5 or the $175 minimum; 17 = max(0, (6 + 15 + 16) minus
  lines 7 through 14); 18 = max(0, lines 7 through 14 minus (6 + 15 + 16)); 23 = 18 minus lines 19 through 22.
  Part II line 13 takes the Part III line 17 credit to LLET; Part III line 12 takes the Part II line 19
  credit to income tax.
  Part III income tax: 1 = 5% of Part I line 43; 4 = 1 + 2 + 3; 6 = Part II line 6 less $175; 8 = max(0,
  4 - 5 - 6 - 7); 15 = max(0, (8 + 14) minus lines 9 through 13); 16 = max(0, lines 9 through 13 minus
  (8 + 14)); 21 = 16 minus lines 17 through 20.
  Schedule L: Section A 2 = 1(a) - 1(b), 4 = 3(a) - 3(b), 5 = 2 - 4; Section B 3 = 1 - 2. When Section B
  line 1 or line 3 is $3,000,000 or less, Section E is the $175 minimum. Otherwise Section C uses
  (A2 x 0.00095) less [2,850 x (6,000,000 - A2) / 3,000,000] (not below zero) between $3M and $6M and
  A2 x 0.00095 from $6M; Section D uses (A5 x 0.0075) less [22,500 x (6,000,000 - A5) / 3,000,000] (not below
  zero) between $3M and $6M and A5 x 0.0075 from $6M; Section E line 1 is the lesser of C3 and D3, at least $175.
  Whole dollars, half-up. Reserved lines (I-17, I-24, I-35, II-7, II-10) are refused when given a nonzero amount.
  Entered, not computed: addition and subtraction lines, Schedule A apportioned income, NOLD, credits,
  payments, estimated tax penalty (Form 2220-K). Not built: Schedule A apportionment, Schedule TCS, Schedule
  L-C continuation, Form 2220-K, amended-return Part V details.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
RATE = Decimal("0.05")
LLET_MIN = Decimal(175)
LLET_LOW = Decimal(3000000)
LLET_HIGH = Decimal(6000000)
LLET_RECEIPT_RATE = Decimal("0.00095")
LLET_PROFIT_RATE = Decimal("0.0075")
LLET_RECEIPT_ADJ = Decimal(2850)
LLET_PROFIT_ADJ = Decimal(22500)
RESERVED = {"17", "24", "35"}
ADDITIONS = {str(n) for n in range(2, 21)} - RESERVED
SUBTRACTIONS = {str(n) for n in range(22, 40)} - RESERVED
SOURCES = (
    "https://revenue.ky.gov/Forms/Form%20720%20(2025).pdf",
    "https://revenue.ky.gov/Forms/INSTR_41A720(I)%20(2025).pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form 720 and instructions (revenue.ky.gov)."
_FORM = "Form 720"
ENTRY_CAPTIONS = {
    "federal_taxable_income": "Part I line 1: federal taxable income",
    "additions": "Part I additions lines 2-20, as line=amount pairs separated by commas (for example 3=5000, 4=0)",
    "subtractions": "Part I subtractions lines 22-39, as line=amount pairs separated by commas (for example 22=1000)",
    "apportioned_income": "Part I line 41: Schedule A apportioned income (blank uses line 40)",
    "nold": "Part I line 42: net operating loss deduction",
    "recapture": "Part III line 2: tax credit recapture",
    "lifo_installment": "Part III line 3: tax installment on LIFO recapture",
    "llet_credit_corp": "Part III line 5: nonrefundable LLET credit from corporation worksheets",
    "nonrefundable_credits": "Part III line 7: nonrefundable tax credits",
    "estimated_tax": "Part III line 9: estimated tax payments",
    "extension_payment": "Part III line 10: extension payment",
    "prior_year_credit": "Part III line 11: prior year's tax credit",
    "tax_paid_original": "Part III line 13: income tax paid on original return",
    "tax_overpayment_original": "Part III line 14: income tax overpayment on original return",
    "credit_to_llet": "Part III line 17: overpayment credited to 2025 LLET (also Part II line 13)",
    "credit_to_interest": "Part III line 18: overpayment credited to 2025 interest",
    "credit_to_penalty": "Part III line 19: overpayment credited to 2025 late file/pay penalty",
    "credit_to_2026": "Part III line 20: overpayment credited to 2026 income tax",
    "schedule_l": "Schedule L result (computed by compute_ky_schedule_l; blank uses the $175 minimum)",
    "llet_recapture": "Part II line 2: LLET tax credit recapture",
    "llet_k1_credit": "Part II line 4: nonrefundable LLET credit from K-1s",
    "llet_nonrefundable_credits": "Part II line 5: nonrefundable tax credits",
    "llet_estimated": "Part II line 8: estimated LLET payments",
    "llet_refundable_credits": "Part II line 9: refundable tax credits",
    "llet_extension": "Part II line 11: LLET extension payment",
    "llet_prior_year_credit": "Part II line 12: prior year's LLET credit",
    "llet_paid_original": "Part II line 14: LLET paid on original return",
    "llet_overpayment_original": "Part II line 15: LLET overpayment on original return",
    "llet_penalty": "Part II line 16: estimated tax penalty (Form 2220-K)",
    "llet_credit_to_income": "Part II line 19: LLET overpayment credited to 2025 income tax (also Part III line 12)",
    "llet_credit_to_interest": "Part II line 20: LLET overpayment credited to 2025 interest",
    "llet_credit_to_penalty": "Part II line 21: LLET overpayment credited to 2025 late file/pay penalty",
    "llet_credit_to_2026": "Part II line 22: LLET overpayment credited to 2026 LLET",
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
            if line in RESERVED:
                raise refuse(_FORM, f"Part {part} line {line}", f"{_FORM} Part {part} line {line} is reserved for future use.",
                             f"Leave Part {part} line {line} blank.")
            raise refuse(_FORM, f"Part {part} line {line}", f"{_FORM} Part {part} has no line {line}.",
                         f"Use a line listed on Part {part}.")
        out[line] = _a(f"Part {part} line {line}", value)
    return out


def compute_ky_schedule_l(*, gross_receipts="0", gross_receipts_reductions="0", cogs="0", cogs_reductions="0",
                          total_gross_receipts="0", total_cogs="0"):
    """Form 720 Schedule L (and Form PTE Schedule L): Sections A-E LLET computation, whole dollars."""
    require_state_package("KY")
    a1a = _a("Schedule L line 1(a) gross receipts", gross_receipts)
    a1b = _a("Schedule L line 1(b) Kentucky gross receipts reductions", gross_receipts_reductions)
    if a1b > a1a:
        raise refuse(_FORM, "Schedule L 1(b)", f"{_FORM} Schedule L line 1(b) cannot be more than line 1(a).",
                     "Check the Kentucky statutory gross receipts reductions.")
    a2 = a1a - a1b
    a3a = _a("Schedule L line 3(a) cost of goods sold", cogs)
    a3b = _a("Schedule L line 3(b) Kentucky cost of goods sold reductions", cogs_reductions)
    if a3b > a3a:
        raise refuse(_FORM, "Schedule L 3(b)", f"{_FORM} Schedule L line 3(b) cannot be more than line 3(a).",
                     "Check the Kentucky statutory cost of goods sold reductions.")
    a4 = a3a - a3b
    a5 = a2 - a4
    b1 = _a("Schedule L line B1 total adjusted gross receipts", total_gross_receipts)
    b2 = _a("Schedule L line B2 total cost of goods sold", total_cogs)
    b3 = b1 - b2
    c1 = c2 = c3 = d1 = d2 = d3 = ZERO
    if b1 <= LLET_LOW or b3 <= LLET_LOW:
        e1 = LLET_MIN
    else:
        if b1 < LLET_HIGH:
            c1 = _w(max(ZERO, a2 * LLET_RECEIPT_RATE - LLET_RECEIPT_ADJ * (LLET_HIGH - a2) / LLET_LOW))
            c3 = c1
        else:
            c2 = _w(a2 * LLET_RECEIPT_RATE)
            c3 = c2
        if b3 < LLET_HIGH:
            d1 = _w(max(ZERO, a5 * LLET_PROFIT_RATE - LLET_PROFIT_ADJ * (LLET_HIGH - a5) / LLET_LOW))
            d3 = d1
        else:
            d2 = _w(a5 * LLET_PROFIT_RATE)
            d3 = d2
        e1 = max(LLET_MIN, min(c3, d3))
    return {"sl_a1a": a1a, "sl_a1b": a1b, "sl_a2": a2, "sl_a3a": a3a, "sl_a3b": a3b, "sl_a4": a4, "sl_a5": a5,
            "sl_b1": b1, "sl_b2": b2, "sl_b3": b3, "sl_c1": c1, "sl_c2": c2, "sl_c3": c3,
            "sl_d1": d1, "sl_d2": d2, "sl_d3": d3, "sl_e1": e1,
            "sources": SOURCES, "verification": VERIFICATION}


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


def compute_ky_720(*, federal_taxable_income="0", additions=None, subtractions=None, apportioned_income=None,
                   nold="0", recapture="0", lifo_installment="0", llet_credit_corp="0",
                   nonrefundable_credits="0", estimated_tax="0", extension_payment="0", prior_year_credit="0",
                   tax_paid_original="0", tax_overpayment_original="0", credit_to_llet="0",
                   credit_to_interest="0", credit_to_penalty="0", credit_to_2026="0",
                   schedule_l=None, llet_recapture="0", llet_k1_credit="0", llet_nonrefundable_credits="0",
                   llet_estimated="0", llet_refundable_credits="0", llet_extension="0",
                   llet_prior_year_credit="0", llet_paid_original="0", llet_overpayment_original="0",
                   llet_penalty="0", llet_credit_to_income="0", llet_credit_to_interest="0",
                   llet_credit_to_penalty="0", llet_credit_to_2026="0", reviewed=False):
    """Kentucky 2025 Form 720: Part I lines 1-43, Part II LLET lines 1-23 and Part III income tax lines 1-21."""
    require_state_package("KY")
    if reviewed is not True:
        raise refuse(_FORM, "n/a", f"{_FORM} input must be reviewed.", "Review the federal Form 1120 and tick Reviewed.")
    add = _lines(additions, ADDITIONS, "I")
    sub = _lines(subtractions, SUBTRACTIONS, "I")
    l1 = _a("Part I line 1 federal taxable income", federal_taxable_income, signed=True)
    l21 = l1 + sum(add.values(), ZERO)
    l40 = l21 - sum(sub.values(), ZERO)
    l41 = l40 if apportioned_income is None else _a("Part I line 41 apportioned income", apportioned_income, signed=True)
    l42 = _a("Part I line 42 NOLD", nold)
    if l41 < 0 and l42 > 0:
        raise refuse(_FORM, "42", f"{_FORM} Part I line 42 must be zero when line 41 is negative.",
                     "Enter zero NOLD on line 42.")
    if l42 > max(ZERO, l41):
        raise refuse(_FORM, "42", f"{_FORM} Part I line 42 NOLD cannot be more than the taxable income on line 41.",
                     "Limit the NOLD to line 41.")
    l43 = max(ZERO, l41 - l42)
    p1 = {"p1_1": l1, "p1_21": l21, "p1_40": l40, "p1_41": l41, "p1_42": l42, "p1_43": l43}
    for line in range(2, 21):
        p1[f"p1_{line}"] = add.get(str(line), ZERO)
    for line in range(22, 40):
        p1[f"p1_{line}"] = sub.get(str(line), ZERO)

    e1 = _schedule_e1(schedule_l)
    p2_1, p2_2 = e1, _a("Part II line 2 tax credit recapture", llet_recapture)
    p2_3 = p2_1 + p2_2
    p2_4, p2_5 = _a("Part II line 4 LLET credit from K-1s", llet_k1_credit), _a("Part II line 5 nonrefundable credits", llet_nonrefundable_credits)
    p2_6 = max(LLET_MIN, p2_3 - p2_4 - p2_5)

    p3_1 = _w(l43 * RATE)
    p3_2 = _a("Part III line 2 tax credit recapture", recapture)
    p3_3 = _a("Part III line 3 LIFO recapture installment", lifo_installment)
    p3_4 = p3_1 + p3_2 + p3_3
    p3_5 = _a("Part III line 5 LLET credit from corporation worksheets", llet_credit_corp)
    p3_6 = p2_6 - LLET_MIN
    p3_7 = _a("Part III line 7 nonrefundable tax credits", nonrefundable_credits)
    p3_8 = max(ZERO, p3_4 - p3_5 - p3_6 - p3_7)
    p3_9 = _a("Part III line 9 estimated tax payments", estimated_tax)
    p3_10 = _a("Part III line 10 extension payment", extension_payment)
    p3_11 = _a("Part III line 11 prior year's tax credit", prior_year_credit)
    p3_12 = _a("Part III line 12 LLET overpayment credited to income tax", llet_credit_to_income)
    p3_13 = _a("Part III line 13 income tax paid on original return", tax_paid_original)
    p3_14 = _a("Part III line 14 income tax overpayment on original return", tax_overpayment_original)
    paid3 = p3_9 + p3_10 + p3_11 + p3_12 + p3_13
    p3_15 = max(ZERO, p3_8 + p3_14 - paid3)
    p3_16 = max(ZERO, paid3 - (p3_8 + p3_14))
    p3_17 = _a("Part III line 17 credited to 2025 LLET", credit_to_llet)
    p3_18 = _a("Part III line 18 credited to 2025 interest", credit_to_interest)
    p3_19 = _a("Part III line 19 credited to 2025 late file/pay penalty", credit_to_penalty)
    p3_20 = _a("Part III line 20 credited to 2026 income tax", credit_to_2026)
    if p3_17 > p3_16 or p3_17 + p3_18 + p3_19 + p3_20 > p3_16:
        raise refuse(_FORM, "17", f"{_FORM} Part III lines 17-20 credits cannot be more than the overpayment on line 16 ({p3_16}).",
                     "Reduce the credits on lines 17 through 20.")
    p3_21 = p3_16 - (p3_17 + p3_18 + p3_19 + p3_20)

    p2_8 = _a("Part II line 8 estimated LLET payments", llet_estimated)
    p2_9 = _a("Part II line 9 refundable tax credits", llet_refundable_credits)
    p2_11 = _a("Part II line 11 LLET extension payment", llet_extension)
    p2_12 = _a("Part II line 12 prior year's LLET credit", llet_prior_year_credit)
    p2_13 = p3_17
    p2_14 = _a("Part II line 14 LLET paid on original return", llet_paid_original)
    p2_15 = _a("Part II line 15 LLET overpayment on original return", llet_overpayment_original)
    p2_16 = _a("Part II line 16 estimated tax penalty", llet_penalty)
    paid2 = p2_8 + p2_9 + p2_11 + p2_12 + p2_13 + p2_14
    p2_17 = max(ZERO, p2_6 + p2_15 + p2_16 - paid2)
    p2_18 = max(ZERO, paid2 - (p2_6 + p2_15 + p2_16))
    p2_19 = _a("Part II line 19 credited to 2025 income tax", llet_credit_to_income)
    p2_20 = _a("Part II line 20 credited to 2025 interest", llet_credit_to_interest)
    p2_21 = _a("Part II line 21 credited to 2025 late file/pay penalty", llet_credit_to_penalty)
    p2_22 = _a("Part II line 22 credited to 2026 LLET", llet_credit_to_2026)
    if p2_19 > p2_18 or p2_19 + p2_20 + p2_21 + p2_22 > p2_18:
        raise refuse(_FORM, "19", f"{_FORM} Part II lines 19-22 credits cannot be more than the overpayment on line 18 ({p2_18}).",
                     "Reduce the credits on lines 19 through 22.")
    p2_23 = p2_18 - (p2_19 + p2_20 + p2_21 + p2_22)

    result = {**p1,
              "p2_1": p2_1, "p2_2": p2_2, "p2_3": p2_3, "p2_4": p2_4, "p2_5": p2_5, "p2_6": p2_6,
              "p2_7": ZERO, "p2_8": p2_8, "p2_9": p2_9, "p2_10": ZERO, "p2_11": p2_11, "p2_12": p2_12,
              "p2_13": p2_13, "p2_14": p2_14, "p2_15": p2_15, "p2_16": p2_16, "p2_17": p2_17, "p2_18": p2_18,
              "p2_19": p2_19, "p2_20": p2_20, "p2_21": p2_21, "p2_22": p2_22, "p2_23": p2_23,
              "p3_1": p3_1, "p3_2": p3_2, "p3_3": p3_3, "p3_4": p3_4, "p3_5": p3_5, "p3_6": p3_6, "p3_7": p3_7,
              "p3_8": p3_8, "p3_9": p3_9, "p3_10": p3_10, "p3_11": p3_11, "p3_12": p3_12, "p3_13": p3_13,
              "p3_14": p3_14, "p3_15": p3_15, "p3_16": p3_16, "p3_17": p3_17, "p3_18": p3_18, "p3_19": p3_19,
              "p3_20": p3_20, "p3_21": p3_21,
              "sources": SOURCES, "verification": VERIFICATION}
    return result
