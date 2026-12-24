"""Colorado 2025 DR 0104 (resident, and part-year or nonresident with the DR 0104PN percentage): lines 1-47.

Sources (pinned in data/co-2025-sources-sha256.json): DR0104_2025.pdf (DR 0104, 10/03/25) and Book104_2025.pdf
(2025 filing guide).
  4 (booklet "Line 4"): when federal AGI exceeds $300,000, Form 1040 line 12e above $12,000 ($16,000 joint), less the
  state income tax already on line 2. 3 (booklet "Line 3"): the whole QBI deduction when AGI exceeds $500,000
  ($1,000,000 joint) and the taxpayer does not file Schedule F, or the SALT parity amount (entered).
  10 = 1 through 7 plus 9; 12 = 10 - 11, not below zero; 13 = the 2025 tax table (4.4% at the middle of each row,
  rows $0-10, 10-30, 30-50, 50-75, 75-100, then $100 wide to $50,000; above $50,000 line 12 x 4.4%);
  16 = 13 + 14 + 15; 17-20 together cannot exceed 16; 23 = 16 - (17..20) + 22; 33 = 24 through 32;
  37 = 34 + 35 + 36; 38 = TABOR table on page 6; 39 = 33 + 38; 40/43 = difference of 23 and 39; 42 = 40 - 41;
  47 = 43 + 44 + 45 + 46. Rounding: nearest dollar (form "Round To The Nearest Dollar").
Refused: unreviewed input, a part-year or nonresident return without DR 0104PN line 34, filing statuses other than single/mfj/mfs/hoh,
negative amounts other than lines 1 and 34, credits above line 16, line 41 above line 40, penalty or interest
with an overpayment.
Entered, not computed: line 2, 5-7, 9, 11 (DR 0104AD), 14, 15, 17-20, 22, 24-32, 35, 36, 44, 45, 46 (unless the DR 0204 is given as dr0204), and whether the
taxpayer meets the line 38 TABOR eligibility conditions (booklet "Line 38"). DR 0104AD, PN, CR and AMT are in state_co_schedules.py.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Colorado DR 0104"
STATUSES = ("single", "mfj", "mfs", "hoh")
RATE = Decimal("0.044")
_TABOR = ((52000, 19), (105000, 25), (168000, 29), (233000, 35), (299000, 37))


def tax_on_taxable_income(taxable_income):
    require_state_package("CO")
    t = nonneg(_P, "line 12", taxable_income)
    if t == 0:
        return ZERO
    if t > 50000:
        return whole(t * RATE)
    for low, high in ((0, 10), (10, 30), (30, 50), (50, 75), (75, 100)):
        if t <= high:
            break
    else:
        low = (int(t) - 1) // 100 * 100
        high = low + 100
    return whole(Decimal(low + high) / 2 * RATE)


def tabor_refund(*, modified_agi, joint):
    require_state_package("CO")
    agi = signed(modified_agi)
    for limit, amount in _TABOR:
        if agi <= limit:
            return Decimal(amount * (2 if joint else 1))
    return Decimal(118 if joint else 59)


def compute_dr0104(*, filing_status, federal_taxable_income, federal_agi, deduction_12e="0",
                   state_income_tax_addback="0", pte_state_tax_addback="0", qbi_deduction="0", files_schedule_f=False,
                   salt_parity_qbi="0", business_meals="0", collegeinvest_addback="0", able_addback="0",
                   other_additions="0", subtractions="0", amt="0", recapture="0", credits_cr="0", credits_ez="0",
                   credits_chips="0", credits_strategic="0", credit_repayment="0", withholding="0",
                   prior_year_carryforward="0", estimated_payments="0", extension_payment="0",
                   other_prepayments="0", conservation_credit="0", vehicle_credit="0", refundable_credits="0",
                   dr0619_credit="0", nontaxable_social_security="0", tax_exempt_interest="0", tabor_eligible=False,
                   apply_to_estimates="0", penalty="0", interest="0", estimated_tax_penalty="0",
                   part_year_or_nonresident=False, dr0104pn_percentage_line_34=None, dr0204=None, reviewed=False):
    require_state_package("CO")
    share = Decimal(100)
    if part_year_or_nonresident:
        if dr0104pn_percentage_line_34 in (None, ""):
            raise ValueError(f"{_P} part-year resident or nonresident returns need the percentage on line 34 of the DR 0104PN.")
        share = Decimal(str(dr0104pn_percentage_line_34))
        if tabor_eligible:
            raise ValueError(f"{_P} line 38 TABOR refund is only for a full-year Colorado resident.")
        if share < 0:
            raise ValueError(f"{_P} DR 0104PN line 34 cannot be negative.")
    elif dr0104pn_percentage_line_34 not in (None, ""):
        raise ValueError(f"{_P} the DR 0104PN percentage is only for a part-year resident or nonresident.")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    joint = filing_status == "mfj"
    agi = signed(federal_agi)
    l = {"1": signed(federal_taxable_income)}
    own_tax = n("2", state_income_tax_addback)
    l["2"] = own_tax + n("2", pte_state_tax_addback)
    qbi = n("3", qbi_deduction)
    l["3"] = n("3", salt_parity_qbi)
    if not l["3"] and agi > (1000000 if joint else 500000) and not files_schedule_f:
        l["3"] = qbi
    l["4"] = ZERO
    if agi > 300000:
        l["4"] = max(ZERO, n("4", deduction_12e) - (16000 if joint else 12000) - own_tax)
    for line, value in (("5", business_meals), ("6", collegeinvest_addback), ("7", able_addback),
                        ("9", other_additions), ("11", subtractions), ("14", amt), ("15", recapture)):
        l[line] = n(line, value)
    l["10"] = sum((l[k] for k in ("1", "2", "3", "4", "5", "6", "7", "9")), ZERO)
    l["12"] = max(ZERO, l["10"] - l["11"])
    l["13"] = whole(tax_on_taxable_income(str(l["12"])) * share / 100)
    l["16"] = l["13"] + l["14"] + l["15"]
    for line, value in (("17", credits_cr), ("18", credits_ez), ("19", credits_chips), ("20", credits_strategic),
                        ("22", credit_repayment)):
        l[line] = n(line, value)
    credits = l["17"] + l["18"] + l["19"] + l["20"]
    if credits > l["16"]:
        raise ValueError(f"{_P} lines 17-20 cannot exceed line 16.")
    l["21"] = l["16"] - credits
    l["23"] = l["21"] + l["22"]
    for line, value in (("24", withholding), ("25", prior_year_carryforward), ("26", estimated_payments),
                        ("27", extension_payment), ("28", other_prepayments), ("29", conservation_credit),
                        ("30", vehicle_credit), ("31", refundable_credits), ("32", dr0619_credit)):
        l[line] = n(line, value)
    l["33"] = sum((l[str(i)] for i in range(24, 33)), ZERO)
    l["34"] = agi
    l["35"], l["36"] = n("35", nontaxable_social_security), n("36", tax_exempt_interest)
    l["37"] = l["34"] + l["35"] + l["36"]
    l["38"] = tabor_refund(modified_agi=str(l["37"]), joint=joint) if tabor_eligible else ZERO
    l["39"] = l["33"] + l["38"]
    l["40"], l["43"] = max(ZERO, l["39"] - l["23"]), max(ZERO, l["23"] - l["39"])
    l["41"] = n("41", apply_to_estimates)
    if l["41"] > l["40"]:
        raise ValueError(f"{_P} line 41 cannot exceed the line 40 overpayment.")
    l["42"] = l["40"] - l["41"]
    l["44"], l["45"], l["46"] = n("44", penalty), n("45", interest), n("46", estimated_tax_penalty)
    if dr0204 is not None:
        from taxora.state_co_dr0204 import compute_dr0204
        given = {**dr0204}
        if set(given) & {"line1", "withholding", "sales_tax_refund"}:
            raise ValueError(f"{_P}: DR 0204 takes its tax, withholding and sales tax refund from this return.")
        if l["46"]:
            raise ValueError(f"{_P} line 46 cannot be both entered and computed from the DR 0204.")
        form = l["dr0204"] = compute_dr0204(
            line1=max(ZERO, l["23"] - l["29"] - l["30"] - l["31"] - l["32"]), withholding=l["24"] + l["28"],
            sales_tax_refund=l["38"], **given)
        l["46"] = form["penalty"]
    extra = l["44"] + l["45"] + l["46"]
    if l["40"] and extra:
        raise ValueError(f"{_P} lines 44-46 with an overpayment are not supported.")
    l["47"] = l["43"] + extra
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "April 15"), ("b", "June 15"), ("c", "September 15"), ("d", "January 15"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "dr0204": _record(
    ("prior_year_tax", "DR 0204 line 5(a): 2024 net Colorado tax (blank with no 12-month 2024 return)"),
    ("prior_agi_over_limit", "2024 federal AGI over $150,000 ($75,000 separate)", "bool"),
    ("farmer", "Exception 1 box: farmer or fisherman not filed and paid by March 1", "bool"),
    ("farmer_filed_by_march_1", "Farmer or fisherman who filed and paid in full by March 1", "bool"),
    ("no_2024_liability", "Full-year 2024 resident with no 2024 net Colorado tax", "bool"),
    ("paid_by_january_31", "Return filed and tax paid by January 31, 2026", "bool"),
    ("estimated_payments", "Line 8: estimated tax paid for each due date", _COLS4),
    ("withheld", "Line 9: withholding actually withheld for each due date", _COLS4),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("annualized_line21", "Part 4 line 21: Colorado taxable income through each period", _COLS4))}
