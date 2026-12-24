"""Oregon 2025 Form OR-40 (full-year resident): lines 6e-53.

Sources (pinned in data/or-2025-sources-sha256.json): 2025 Form OR-40 (Rev. 09-18-25) and instructions
150-101-040-1 (Rev. 01-29-26).
  7-9, 14-15; 10 = federal tax worksheet line 10 capped by Table 4 ($8,500, $4,250 MFS, phased by federal AGI);
  17 = $2,835 single/MFS, $5,670 joint or surviving spouse, $4,560 HOH, plus $1,200 (single/HOH) or $1,000 per
  age-65/blind box, with the single-dependent worksheet (earned income + $450, $1,350 floor); 18, 19;
  20 = tax tables under $50,000 (the middle of each $100 row) and rate charts from $50,000 (page 32);
  25 = $256 per exemption within the AGI limits; 26 = up to $50/$100; 29-31; 37 = 9% of federal EITC (12% with a
  child under 3); 38 = Oregon Kids Credit worksheet; 40-42, 45-48, 52, 53. Whole dollars, 50 cents up.
The tables below the rate charts are derived from the chart amounts and table rows (bases 209/661 and 418/1,323).
Refused: unreviewed input, part-year/nonresident (OR-40-P/N), unknown status, negative amounts, a claimed
dependent who is not single, Kids Credit on MFS, line 30 above line 29, line 52 above line 47.
Entered, not computed: 7, 8, 11-13, 16, 21, 22, 27, 30, 32 (kicker: 9.863% of 2024 liability), 33-36, 39, 43, 44 (unless
Form OR-10 is given as or10),
49-51. Not built: alternative tax methods (20a-c). Kids Credit worksheet lines 2 and 3 (enter their total, compute_kids_addback in
state_or_schedules.py). Schedules OR-A and OR-ASC are in state_or_schedules.py; Forms OR-40-N and OR-40-P in state_or_form40np.py.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Oregon Form OR-40"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")


def tax_on_taxable_income(*, filing_status, taxable_income, rate_chart_only=False):
    """rate_chart_only: Forms OR-40-N and OR-40-P have no tables below $50,000 (their instructions, page 21)."""
    require_state_package("OR")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 19", taxable_income)
    if t < 50000 and not rate_chart_only:
        if t < 20:
            return ZERO
        x = Decimal(35 if t < 50 else 75) if t < 100 else Decimal(int(t) // 100 * 100 + 50)
    else:
        x = t
    joint = filing_status not in ("single", "mfs")
    low, high = (8800, 22200) if joint else (4400, 11100)
    mid, top = (418, 1323) if joint else (209, 661)
    cap = 250000 if joint else 125000
    if x > cap:
        return whole(Decimal(21256 if joint else 10627) + (x - cap) * Decimal("0.099"))
    if x > high:
        return whole(top + (x - high) * Decimal("0.0875"))
    if x > low:
        return whole(mid + (x - low) * Decimal("0.0675"))
    return whole(x * Decimal("0.0475"))


def federal_tax_subtraction(*, filing_status, federal_agi, federal_tax_liability):
    require_state_package("OR")
    status(_P, filing_status, STATUSES)
    agi = nonneg(_P, "federal AGI", federal_agi)
    liability = nonneg(_P, "federal tax liability", federal_tax_liability)
    mfs = filing_status == "mfs"
    start = 125000 if filing_status in ("single", "mfs") else 250000
    step = 5000 if start == 125000 else 10000
    limit = 4250 if mfs else 8500
    if agi >= start:
        k = int((agi - start) // step) + 1
        limit = max(0, limit - k * limit // 5)
    return min(liability, Decimal(limit))


def kids_credit(*, qualifying_income, children_under_6):
    require_state_package("OR")
    income = nonneg(_P, "Kids Credit line 4", qualifying_income)
    kids = min(count(_P, "children under 6", children_under_6), 5)
    if income >= 31550:
        return ZERO
    credit = Decimal(1050 * kids)
    ratio = (max(ZERO, income - 26550) / Decimal(5000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return credit - whole(ratio * credit)


def standard_deduction(*, filing_status, age_blind_boxes=0, claimed_dependent=False, earned_income="0", spouse_itemizes=False):
    require_state_package("OR")
    status(_P, filing_status, STATUSES)
    boxes = count(_P, "age/blind boxes", age_blind_boxes, 4 if filing_status == "mfj" else 2)
    add = Decimal((1200 if filing_status in ("single", "hoh") else 1000) * boxes)
    basic = Decimal({"single": 2835, "mfs": 2835, "mfj": 5670, "widowed": 5670, "hoh": 4560}[filing_status])
    if claimed_dependent:
        if filing_status != "single":
            raise ValueError(f"{_P} standard deduction for a married or other dependent is not supported.")
        basic = min(basic, max(nonneg(_P, "earned income", earned_income) + 450, Decimal(1350)))
    return ZERO if filing_status == "mfs" and spouse_itemizes else basic + add


def exemption_credit(*, filing_status, federal_agi, claimed_dependent=False, regular_exemptions=1, severe_disability_exemptions=0,
                     dependents=0, disabled_children=0):
    """(line 6e, $256 for each exemption inside the income limits)."""
    require_state_package("OR")
    status(_P, filing_status, STATUSES)
    people = 2 if filing_status == "mfj" else 1
    regular = count(_P, "regular exemptions", regular_exemptions, people)
    severe = count(_P, "severe disability exemptions", severe_disability_exemptions, people)
    deps = count(_P, "line 6c", dependents)
    disabled = count(_P, "line 6d", disabled_children, deps)
    if claimed_dependent and regular:
        raise ValueError(f"{_P} a claimed dependent has no regular exemption.")
    agi = signed(federal_agi)
    credited = (regular + deps if agi <= (100000 if filing_status in ("single", "mfs") else 200000) else 0) + (
        severe + disabled if agi <= 100000 else 0)
    return Decimal(regular + severe + deps + disabled), Decimal(256 * credited)


def compute_or40(*, filing_status, federal_agi, additions="0", federal_tax_liability="0", social_security="0",
                 state_refund="0", other_subtractions="0", itemized="0", age_blind_boxes=0, claimed_dependent=False,
                 earned_income="0", spouse_itemizes=False, installment_interest="0", recapture="0",
                 regular_exemptions=1, severe_disability_exemptions=0, dependents=0, disabled_children=0,
                 political_contributions="0", other_standard_credits="0", carryforward_credits="0", kicker="0",
                 withholding="0", prior_refund="0", estimated_payments="0", pte_payments="0", federal_eitc="0",
                 child_under_3=False, children_under_6=0, kids_addback="0", other_refundable="0",
                 penalty_interest="0", underpayment_interest="0", apply_to_estimates="0", donations="0",
                 part_year_or_nonresident=False, or10=None, reviewed=False):
    require_state_package("OR")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    joint = filing_status == "mfj"
    l = {"7": n("7", federal_agi), "8": n("8", additions)}
    l["9"] = l["7"] + l["8"]
    l["10"] = federal_tax_subtraction(filing_status=filing_status, federal_agi=federal_agi,
                                      federal_tax_liability=federal_tax_liability)
    l["11"], l["12"], l["13"] = n("11", social_security), n("12", state_refund), n("13", other_subtractions)
    l["14"] = l["10"] + l["11"] + l["12"] + l["13"]
    l["15"] = max(ZERO, l["9"] - l["14"])
    l["16"] = n("16", itemized)
    l["17"] = standard_deduction(filing_status=filing_status, age_blind_boxes=age_blind_boxes, claimed_dependent=claimed_dependent,
                                 earned_income=earned_income, spouse_itemizes=spouse_itemizes)
    l["18"] = max(l["16"], l["17"])
    l["19"] = max(ZERO, l["15"] - l["18"])
    l["20"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["19"]))
    l["21"], l["22"] = n("21", installment_interest), n("22", recapture)
    l["23"] = l["21"] + l["22"]
    l["24"] = l["20"] + l["23"]
    deps = count(_P, "line 6c", dependents)
    l["6e"], l["25"] = exemption_credit(filing_status=filing_status, federal_agi=str(l["7"]), claimed_dependent=claimed_dependent,
                                        regular_exemptions=regular_exemptions, severe_disability_exemptions=severe_disability_exemptions,
                                        dependents=dependents, disabled_children=disabled_children)
    agi = l["7"]
    political = n("26", political_contributions)
    l["26"] = min(political, Decimal(100 if joint else 50)) if agi <= (150000 if joint else 75000) else ZERO
    l["27"] = n("27", other_standard_credits)
    l["28"] = l["25"] + l["26"] + l["27"]
    l["29"] = max(ZERO, l["24"] - l["28"])
    l["30"] = n("30", carryforward_credits)
    if l["30"] > l["29"]:
        raise ValueError(f"{_P} line 30 cannot exceed line 29.")
    l["31"] = l["29"] - l["30"]
    for line, value in (("32", kicker), ("33", withholding), ("34", prior_refund), ("35", estimated_payments),
                        ("36", pte_payments), ("39", other_refundable)):
        l[line] = n(line, value)
    l["37"] = whole(n("37 federal EITC", federal_eitc) * Decimal("0.12" if child_under_3 else "0.09"))
    young = count(_P, "children under 6", children_under_6, deps)
    if young and filing_status == "mfs":
        raise ValueError(f"{_P} the Kids Credit is not allowed for married filing separately.")
    l["38"] = kids_credit(qualifying_income=str(l["15"] + n("38 add-back", kids_addback)),
                          children_under_6=young)
    l["40"] = sum((l[k] for k in ("32", "33", "34", "35", "36", "37", "38", "39")), ZERO)
    l["41"], l["42"] = max(ZERO, l["40"] - l["31"]), max(ZERO, l["31"] - l["40"])
    l["43"], l["44"] = n("43", penalty_interest), n("44", underpayment_interest)
    if or10 is not None:
        from taxora.state_or_or10 import compute_or10
        given = {**or10}
        if set(given) & {"line1", "line2", "line4"}:
            raise ValueError(f"{_P}: Form OR-10 takes its tax, credits and withholding from this return.")
        if l["44"]:
            raise ValueError(f"{_P} line 44 cannot be both entered and computed from Form OR-10.")
        l["or10"] = compute_or10(line1=l["31"], line2=l["32"] + l["37"] + l["38"] + l["39"], line4=l["33"], **given)
        l["44"] = l["or10"]["penalty"]
        if "1" in l["or10"]:
            l["44a"] = l["or10"]["1"]
    l["45"] = l["43"] + l["44"]
    l["46"] = l["42"] + l["45"] - min(l["41"], l["45"]) if (l["42"] or l["45"] > l["41"]) else ZERO
    l["47"] = max(ZERO, l["41"] - l["45"])
    credit, gifts = n("48", apply_to_estimates), n("49-51", donations)
    l["52"] = credit + gifts
    if l["52"] > l["47"]:
        raise ValueError(f"{_P} line 52 cannot exceed the line 47 refund.")
    l["53"] = l["47"] - l["52"]
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_PERIODS = _record(("A", "April 15"), ("B", "June 16"), ("C", "September 15"), ("D", "January 15"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "or10": _record(
    ("exception", "OR-10 line 1: exception number (1-5), if one applies", "count"),
    ("prior_line7", "Worksheet line 7: 2024 tax after nonrefundable credits (blank with no 2024 Oregon return)"),
    ("prior_line8", "Worksheet line 8: 2024 credits (OR-40 lines 36-39)"),
    ("required_installments", "Line 3: required installments when not a quarter each", _PERIODS),
    ("withheld", "Withholding actually paid in each period", _PERIODS),
    ("payments", "Estimated payments with their dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))}
