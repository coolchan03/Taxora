"""Hawaii 2025 Form N-11 (full-year resident).

Sources (pinned in data/hi-2025-sources-sha256.json): n11_i.pdf (Form N-11, Rev. 2025) and n11ins.pdf (instructions).
Whole dollars (form "ROUND TO THE NEAREST DOLLAR").
  12 = 7 + 8 + 9 + 10; 20 = 12 - 19; 24 = 20 - itemized (line 22) or standard deduction (line 23): $4,400 (statuses 1
  and 3), $8,800 (2 and 5), $6,424 (4); 25 = $1,144 x exemptions on line 6e (an age-65 oval counts as an exemption);
  26 = 24 - 25 (not below zero).
  27: under $100,000 the Tax Table ($50 rows at the midpoint), else the Tax Rate Schedules (page 48; Schedule I for
  statuses 1 and 3, II for 2 and 5, III for 4). The schedule base amounts reproduce the printed table rows
  (checked 2026-12-22).
  34 = 27 - 33; 36 = 34 - 35; 41 = 37 + 38 + 39 + 40; 42 = 41 - 36; 45 = 42 - 44; 47a = 45 - 46; 48 = 36 - 41.
Refused: part-year and nonresident returns (Form N-15), unreviewed input, unknown filing status, an amount typed for a
line its worksheet or schedule figures.
Entered, not computed: Schedule CR credits, contributions, estimated-tax penalty; and, when their tables are blank,
additions, subtractions, itemized deductions and credits as totals. Worksheets and schedules: state_hi_schedules.py.
"""
from decimal import Decimal

from taxora import state_hi_schedules as _s
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, signed, whole
from .diagnostics import refuse

STATUSES = ("1", "2", "3", "4", "5")
ADJUSTMENTS = {"8": "state and federal wage difference (COLA, ERS)", "9": "out-of-state bond interest", "10": "other additions",
               "13": "pensions not taxed by Hawaii", "14": "social security benefits", "15": "military reserve or guard pay (up to $8,636)",
               "16": "individual housing account", "17": "exceptional trees", "18": "other subtractions"}
ENTRY_TABLES = {**_s.ENTRY_TABLES, "adjustments": grid(tuple((k, f"Line {k}: {v}") for k, v in ADJUSTMENTS.items()), ("amount", "Amount")),
                "itemized_worksheets": record(*_s.MEDICAL_ETC)}
ENTRY_CAPTIONS = {**_s.ENTRY_CAPTIONS, "adjustments": "Lines 8-18: Hawaii additions and subtractions",
                  "itemized_worksheets": "Worksheets A-1 to A-6: itemized deductions"}
RATES = ("0.014", "0.032", "0.055", "0.064", "0.068", "0.072", "0.076", "0.079", "0.0825", "0.09", "0.10", "0.11")
SINGLE = ((0, 9600, 14400, 19200, 24000, 36000, 48000, 125000, 175000, 225000, 275000, 325000),
          (0, 134, 288, 552, 859, 1675, 2539, 8391, 12341, 16466, 20966, 25966))
JOINT = ((0, 19200, 28800, 38400, 48000, 72000, 96000, 250000, 350000, 450000, 550000, 650000),
         (0, 269, 576, 1104, 1718, 3350, 5078, 16782, 24682, 32932, 41932, 51932))
HOH = ((0, 14400, 21600, 28800, 36000, 54000, 72000, 187500, 262500, 337500, 412500, 487500),
       (0, 202, 432, 828, 1289, 2513, 3809, 12587, 18512, 24699, 31449, 38949))
SCHEDULES = {"1": SINGLE, "3": SINGLE, "2": JOINT, "5": JOINT, "4": HOH}


def tax(filing_status, taxable_income):
    """Line 27 (regular tax)."""
    require_state_package("HI")
    if filing_status not in STATUSES:
        raise refuse('State HI N11', 'n/a', "Hawaii N-11 filing status must be one of " + ", ".join(STATUSES) + ".", "Hawaii N-11 filing status must be one of " + ", ".join(STATUSES) + ".")
    t = amount("Hawaii N-11", "line 26", taxable_income)
    if t < 100000:
        if t < 50:
            return ZERO
        t = t // 50 * 50 + 25
    floors, bases = SCHEDULES[filing_status]
    for over, base, rate in reversed(tuple(zip(floors, bases, RATES))):
        if t > over:
            return whole(Decimal(base) + (t - over) * Decimal(rate))
    return ZERO


def compute_n11(*, filing_status, federal_agi, exemptions, additions="0", subtractions="0", adjustments=None, itemized_deductions=None,
                itemized_worksheets=None, capital_gains=None, other_forms_tax="0", refundable_credits="0", nonrefundable_credits="0",
                n311=None, renters=None, child_care=None, child_restraint=False, schedule_cr=None, other_state=None, withholding="0",
                estimated_payments="0", prior_year_applied="0", extension_payment="0", contributions="0", carry_to_estimated="0",
                estimated_tax_penalty="0", claimed_as_dependent=False, earned_income="0", disabled_people=0, spouse_65=False,
                part_year_or_nonresident=False, reviewed=False):
    require_state_package("HI")
    check_common("Hawaii N-11", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    a = lambda label, v: amount("Hawaii N-11", label, v)
    l, out = {"7": signed(federal_agi), "11": a("line 11", additions), "19": a("line 19", subtractions)}, {}
    if adjustments:
        unknown = sorted(set(adjustments) - set(ADJUSTMENTS))
        if unknown or l["11"] or l["19"]:
            raise refuse('State HI N11', '8', "Hawaii N-11: use lines 8 to 18 or the totals of additions and subtractions, not both.", "Hawaii N-11: use lines 8 to 18 or the totals of additions and subtractions, not both.")
        l.update({k: a("line " + k, adjustments.get(k, {}).get("amount") or "0") for k in ADJUSTMENTS})
        if l["15"] > 8636 * (2 if filing_status == "2" else 1):
            raise refuse('State HI N11', '15', "Hawaii N-11 line 15 is limited to $8,636 a person.", "Hawaii N-11 line 15 is limited to $8,636 a person.")
        l["11"], l["19"] = l["8"] + l["9"] + l["10"], sum((l[str(k)] for k in range(13, 19)), ZERO)
    l["12"] = l["7"] + l["11"]
    l["20"] = l["12"] - l["19"]
    if itemized_deductions is not None and itemized_worksheets:
        raise refuse('State HI N11', 'n/a', "Hawaii N-11: enter the itemized total or the worksheets, not both.", "Hawaii N-11: enter the itemized total or the worksheets, not both.")
    if itemized_worksheets:
        l.update(_s.itemized_n11(itemized_worksheets, l["20"], filing_status == "3"))
        deduction = l["22"]
    elif itemized_deductions is None:
        l["23"] = deduction = _s.standard_deduction(filing_status, claimed_as_dependent, earned_income)
    else:
        l["22"] = deduction = a("line 22", itemized_deductions)
    l["24"] = l["20"] - deduction
    l["25"] = _s.exemption(filing_status, exemptions, disabled_people, spouse_65)
    l["26"] = max(ZERO, l["24"] - l["25"])
    regular = lambda t: tax(filing_status, str(t))
    main, gain = _s.capital_gains_tax(capital_gains, filing_status=filing_status, taxable=l["26"], regular=regular)
    if gain:
        l["27a"] = gain
    l["27"] = main + a("tax from other forms", other_forms_tax)
    if claimed_as_dependent and (n311 or renters or child_care):
        raise refuse('State HI N11', 'n/a', "Hawaii N-11: a person claimed as a dependent cannot take these credits.", "Hawaii N-11: a person claimed as a dependent cannot take these credits.")
    lines, l["33"], l["34"], l["35"], l["36"], out = _s.credits(
        form="Hawaii N-11", n311=n311, renters=renters, child_care=child_care, cr=schedule_cr, other_state=other_state, child_restraint=child_restraint,
        typed=(a("line 33", refundable_credits), a("line 35", nonrefundable_credits)), filing_status=filing_status, federal_agi=l["7"], agi=l["20"],
        taxable=l["26"], special_gain=gain, tax=l["27"], regular=regular)
    l.update(zip(("28", "29", "30", "31", "32"), lines))
    if n311:
        l["28_children"] = out["n311"]["3"]
    for line, value in (("37", withholding), ("38", estimated_payments), ("39", prior_year_applied), ("40", extension_payment)):
        l[line] = a("line " + line, value)
    l["41"] = l["37"] + l["38"] + l["39"] + l["40"]
    l["42"] = max(ZERO, l["41"] - l["36"])
    l["44"] = a("line 44", contributions)
    if l["44"] > l["42"]:
        raise refuse('State HI N11', '44', "Hawaii N-11 line 44 contributions cannot exceed the line 42 overpayment.", "Hawaii N-11 line 44 contributions cannot exceed the line 42 overpayment.")
    l["45"] = l["42"] - l["44"]
    l["46"] = a("line 46", carry_to_estimated)
    if l["46"] > l["45"]:
        raise refuse('State HI N11', '46', "Hawaii N-11 line 46 cannot exceed line 45.", "Hawaii N-11 line 46 cannot exceed line 45.")
    l["47a"] = l["45"] - l["46"]
    l["48"] = max(ZERO, l["36"] - l["41"])
    l["50"] = a("line 50", estimated_tax_penalty)
    return {**l, **out}
