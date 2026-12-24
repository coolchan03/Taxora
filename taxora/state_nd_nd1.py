"""North Dakota 2025 Form ND-1, lines 1-36, for residents and (with Schedule ND-1NR) nonresidents and part-year residents.

Sources (pinned in data/nd-2025-sources-sha256.json): 28702-form-nd-1-2025.pdf (SFN 28702, 12-2025) and
2025-individual-income-tax-booklet.pdf.
  4a = 2 + 3; 4b = 1b + 4a; 6 = 40% of (smaller of Schedule D lines 15 and 16, less the part already on line 7
  or 16); 12 = College SAVE contributions up to $5,000 ($10,000 joint); 13 = 40% of qualified dividends;
  18 = 4b - (5..16), not below zero; 20 = tax table below $100,000 ($50 rows, rate schedule at the middle of the
  row), rate schedules (page 28: 0%, 1.95%, 2.50%) at $100,000 and over; 22 = marriage penalty worksheet
  (joint, line 18 above $81,036, lower qualified income above $47,550, maximum $312); 25 = 20 - 24, not below
  zero; 29/33 = difference of 28 and 25, zero when less than $5; 36 = 33 + 34 + 35 + 37. Whole dollars.
Refused: unreviewed input, part-year or nonresident without Schedule ND-1NR, an amount typed for a line a schedule computes, unknown filing status, negative amounts other
than line 1b, line 30 plus 31 above line 29, lines 34 and 35 with an overpayment (line 37 then reduces the refund, and
any part more than the refund is due on line 36).
Entered, not computed: lines 2, 3, 5, 7-11, 14-16, 21, 23, 26, 27, 34, 35, 37 (unless Schedule ND-1UT is given as nd1ut), each spouse's qualified income for
line 22 (booklet "What's included in qualified income"). Schedules ND-1NR, ND-1SA, ND-1CR and ND-1TC are in state_nd_schedules.py.
With Schedule ND-1NR line 22 is also multiplied by its line 20. Schedule ND-1FA (farm averaging) replaces line 20 when given as nd1fa (state_nd_nd1fa).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_nd_schedules import ENTRY_TABLES, nd1cr, nd1nr, nd1sa, nd1tc

_P = "North Dakota Form ND-1"
ENTRY_CAPTIONS = {"schedule_nr": "Schedule ND-1NR", "scra_adjustment": "Line 10: nonresident servicemember pay (SCRA)",
                  "part_year_or_nonresident": "Part-year resident or nonresident (fill in Schedule ND-1NR)",
                  "full_year_nonresident": "Nonresident all year (no credit for other states)"}
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_BRACKETS = {"single": (48475, 244825), "mfj": (80975, 298075), "mfs": (40475, 149025), "hoh": (64950, 271450)}
_BRACKETS["widowed"] = _BRACKETS["mfj"]
_BASE_TOP = {"single": "3828.83", "mfj": "4233.45", "mfs": "2116.73", "hoh": "4026.75", "widowed": "4233.45"}


def rate_schedule_tax(*, filing_status, taxable_income):
    require_state_package("ND")
    status(_P, filing_status, STATUSES)
    t = Decimal(str(nonneg(_P, "taxable income", taxable_income)))
    low, high = _BRACKETS[filing_status]
    if t <= low:
        return ZERO
    if t <= high:
        return whole((t - low) * Decimal("0.0195"))
    return whole(Decimal(_BASE_TOP[filing_status]) + (t - high) * Decimal("0.025"))


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("ND")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 19", taxable_income)
    if t >= 100000:
        return rate_schedule_tax(filing_status=filing_status, taxable_income=str(t))
    low = _BRACKETS[filing_status][0]
    middle = Decimal(int(t) // 50 * 50 + 25)
    return whole(max(ZERO, middle - low) * Decimal("0.0195"))


def marriage_penalty_credit(*, taxable_income, qualified_income, spouse_qualified_income):
    require_state_package("ND")
    t = nonneg(_P, "line 18", taxable_income)
    lower = min(nonneg(_P, "qualified income", qualified_income),
                nonneg(_P, "spouse qualified income", spouse_qualified_income))
    if t <= 81036 or lower <= 47550:
        return ZERO
    part = max(ZERO, lower - 15750)
    split = rate_schedule_tax(filing_status="single", taxable_income=str(part)) \
        + rate_schedule_tax(filing_status="single", taxable_income=str(max(ZERO, t - part)))
    joint = rate_schedule_tax(filing_status="mfj", taxable_income=str(t))
    return min(Decimal(312), max(ZERO, joint - split))


def compute_nd1(*, filing_status, federal_agi, federal_taxable_income, planned_gift_addition="0",
                other_additions="0", us_interest="0", schedule_d_line15="0", schedule_d_line16="0",
                gain_already_excluded="0", native_american_income="0", railroad_benefits="0",
                peace_officer_benefit="0", military_pay="0", college_save="0", qualified_dividends="0",
                military_retirement="0", social_security="0", other_subtractions="0", other_state_credit="0",
                qualified_income="0", spouse_qualified_income="0", other_credits="0", withholding="0",
                estimated_payments="0", apply_to_estimates="0", refund_contributions="0", penalty_interest="0",
                due_contributions="0", estimate_interest="0", scra_adjustment="0", schedule_nr=None, schedule_sa=None,
                schedule_cr=None, schedule_tc=None, full_year_nonresident=False, part_year_or_nonresident=False, nd1ut=None, nd1fa=None, reviewed=False):
    require_state_package("ND")
    gate_inputs(_P, reviewed, (part_year_or_nonresident or full_year_nonresident) and not schedule_nr)
    if schedule_nr and not (part_year_or_nonresident or full_year_nonresident):
        raise ValueError(f"{_P}: mark part-year resident or nonresident to use Schedule ND-1NR.")
    out = {}

    def one(line, typed, schedule):
        """A line comes from its schedule or is typed, never both."""
        if schedule is None:
            return n(line, typed)
        if n(line, typed):
            raise ValueError(f"{_P} line {line} comes from its schedule; leave the box blank.")
        return schedule

    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1a": signed(federal_agi), "1b": signed(federal_taxable_income)}
    sa = out["schedule_sa"] = nd1sa(schedule_sa) if schedule_sa else None
    l["2"], l["3"] = n("2", planned_gift_addition), one("3", other_additions, sa and sa["3"])
    l["4a"] = l["2"] + l["3"]
    l["4b"] = l["1b"] + l["4a"]
    gain = min(signed(schedule_d_line15), signed(schedule_d_line16))
    l["5"] = n("5", us_interest)
    l["6"] = whole(max(ZERO, gain - n("6", gain_already_excluded)) * Decimal("0.4"))
    for line, value in (("7", native_american_income), ("8", railroad_benefits), ("9", peace_officer_benefit),
                        ("11", military_pay), ("14", military_retirement), ("15", social_security),
                        ("10", scra_adjustment)):
        l[line] = n(line, value)
    l["16"] = one("16", other_subtractions, sa and sa["11"])
    l["12"] = min(n("12", college_save), Decimal(10000 if filing_status == "mfj" else 5000))
    l["13"] = whole(n("13", qualified_dividends) * Decimal("0.4"))
    l["17"] = sum((l[str(i)] for i in range(5, 17)), ZERO)
    l["18"] = max(ZERO, l["4b"] - l["17"])
    l["19"] = l["18"]
    l["20"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["19"]))
    if nd1fa is not None:
        # Schedule ND-1FA line 23 replaces line 20 (and is the tax that Schedule ND-1NR line 22 takes).
        from taxora.state_nd_nd1fa import compute_nd1fa
        given = dict(nd1fa)
        if {"filing_status", "nd1_line18", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Schedule ND-1FA takes the filing status and line 18 from Form ND-1.")
        fa = out["schedule_nd1fa"] = compute_nd1fa(filing_status=filing_status, nd1_line18=str(l["18"]), reviewed=True, **given)
        l["20"] = fa["23"]
    ratio, base = Decimal(1), l["1a"] - l["5"]
    if schedule_nr:
        nr = out["schedule_nr"] = nd1nr(schedule_nr, exempt_interest=l["5"] + l["10"], taxable_income=l["19"], tax=l["20"])
        if nr["16"] != l["1a"]:
            raise ValueError(f"{_P}: Schedule ND-1NR line 16 must agree with line 1a, federal adjusted gross income.")
        l["20"], ratio, base = nr["23"], nr["20"], nr["18"]
    crs = [row for row in schedule_cr or [] if row]
    if crs and full_year_nonresident or len(crs) > 3:
        raise ValueError(f"{_P}: Schedule ND-1CR is for residents and part-year residents, three states at most here.")
    for i, row in enumerate(crs, 1):
        out[f"schedule_cr_{i}"] = nd1cr(row, federal_agi=l["1a"], resident_base=base, tax=l["20"], part_year=bool(schedule_nr))
    credit = sum((c.get("7", ZERO) + c.get("11", ZERO) for k, c in out.items() if k.startswith("schedule_cr")), ZERO)
    l["21"] = one("21", other_state_credit, credit if crs else None)
    l["22"] = ZERO
    if filing_status == "mfj":
        l["22"] = marriage_penalty_credit(taxable_income=str(l["18"]), qualified_income=qualified_income,
                                          spouse_qualified_income=spouse_qualified_income)
        l["22"] = whole(l["22"] * ratio)
    tc = out["schedule_tc"] = nd1tc(schedule_tc) if schedule_tc else None
    l["23"] = one("23", other_credits, tc and tc["26"])
    l["24"] = l["21"] + l["22"] + l["23"]
    l["25"] = max(ZERO, l["20"] - l["24"])
    l["26"], l["27"] = n("26", withholding), n("27", estimated_payments)
    l["28"] = l["26"] + l["27"]
    over, due = l["28"] - l["25"], l["25"] - l["28"]
    l["29"] = over if over >= 5 else ZERO
    l["30"], l["31"] = n("30", apply_to_estimates), n("31", refund_contributions)
    if l["30"] + l["31"] > l["29"]:
        raise ValueError(f"{_P} lines 30 and 31 cannot exceed the line 29 overpayment.")
    refund = l["29"] - l["30"] - l["31"]
    l["32"] = refund if refund >= 5 else ZERO
    l["33"] = due if due >= 5 else ZERO
    l["34"], l["35"], l["37"] = n("34", penalty_interest), n("35", due_contributions), n("37", estimate_interest)
    if nd1ut is not None:
        from taxora.state_nd_nd1ut import compute_nd1ut
        given = {**nd1ut}
        if set(given) & {"line1", "line3", "estimated_payments_total"}:
            raise ValueError("North Dakota Schedule ND-1UT takes its tax, withholding and estimates from this ND-1.")
        if l["37"]:
            raise ValueError(f"{_P} line 37: enter the interest or Schedule ND-1UT, not both.")
        out["nd1ut"] = form = compute_nd1ut(line1=l["25"], line3=l["26"], estimated_payments_total=l["27"], **given)
        l["37"] = form["penalty"]
    if l["29"] and (l["34"] or l["35"]):
        raise ValueError(f"{_P} lines 34 and 35 with an overpayment are not supported.")
    if l["29"] and l["37"]:
        # Schedule ND-1UT line 17 instructions: with an overpayment on line 29, the interest reduces the refund.
        left = refund - l["37"]
        l["32"] = left if left >= 5 else ZERO
        l["36"] = max(ZERO, -left)
        return {**l, **{k: v for k, v in out.items() if v}}
    l["36"] = l["33"] + l["34"] + l["35"] + l["37"]
    return {**l, **{k: v for k, v in out.items() if v}}


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_Q = _record(("a", "1st quarter (April 15)"), ("b", "2nd quarter (June 15)"), ("c", "3rd quarter (September 15)"), ("d", "4th quarter (January 15)"))
_BASE = _record(("y2022", "2022"), ("y2023", "2023"), ("y2024", "2024"))
ENTRY_TABLES = {**ENTRY_TABLES, "nd1fa": _record(
    ("elected_farm_income", "ND-1FA line 2: elected farm income (Schedule J line 2a)"),
    ("base_taxable_income", "Lines 5, 9, 13: base-year North Dakota taxable income", _BASE),
    ("base_tax", "Lines 19-21: base-year North Dakota tax", _BASE)), "nd1ut": _record(
    ("prior_year_tax", "Line 5: 2024 net tax liability (0 if no return was required)"),
    ("federal_estimates_required", "Required to pay estimated federal income tax for 2025", "bool"),
    ("moved_in_2024", "Moved into North Dakota during 2024", "bool"),
    ("exception", "Part 1 exception (A, B, C or D)"),
    ("nd_income_began", "Exception D: quarter North Dakota income began (2, 3 or 4)"),
    ("annualized_installments", "Exception B: annualized installments", _Q),
    ("estimated_payments", "Line 8: estimated tax paid for each quarter", _Q),
    ("withheld", "Line 8: tax withheld in each quarter, if not equal", _Q),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))}
