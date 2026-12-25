"""Alabama 2025 Form 40NR (full-year nonresident), pages 1 and 2, and its Schedule A.

Sources (pinned in data/al-2025-sources-sha256.json): 25f40nr.pdf and booklet 25f40nrbk.pdf. Whole dollars. Lines "5_B" (all sources) and
"5_C" (Alabama); page 2 lines carry their part: "I1_B", "II8_C", "III4", "IV4", "V2".
  10 = 9C / 9B (0% to 100%, two decimals of a percent); 11C = 11B x line 10; 13 = Schedule A line 30, or the Form 40 standard deduction
  for line 12B x line 10; 14 = federal tax (worksheet) x separate-return share x line 10; 15 = exemption x line 10;
  16 = dependents x $1,000 / $500 / $300 by line 12B x line 10; 19 = the Form 40 tax table; 29 = 20 - 28 + 30; 33 = 31 - 30 - 32.
  Schedule A 23 = (medical over 4%, taxes, interest, gifts, long-term care, other) x line 10; casualty and job expenses are Alabama amounts.
Entered: W-2, Schedule B, D, E, RS and OC totals, Schedule CP payments.
Refused: unreviewed input, part-year residents (Form 40 and Form 40NR together), net operating losses, unknown lines, separate spouses
with different deduction types unless apart all year, lines 24 and 27 unless amended, reductions above the overpayment.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.entry_state_tables import call, grid
from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_al_form40 import PERSONAL, STATUSES, dependent_amount, federal_tax_deduction, standard_deduction, tax_on
from .diagnostics import refuse

_P = "Alabama Form 40NR"
INCOME = {"1": "interest and dividends", "2": "alimony received (column B only)", "3": "pensions and annuities (column B only)",
          "4": "business income or loss", "5": "gain or loss from sales", "6": "rents, partnerships, estates, trusts", "7": "farm income or loss",
          "8": "other income"}
ADJUSTMENTS = {"1": "IRA, Keogh and SEP", "2": "early withdrawal penalty (column B only)", "3": "moving expenses",
               "4": "self-employed health insurance", "5": "College Counts 529 or PACT", "6": "firefighter's insurance", "7": "ABLE contributions"}
OTHER = {"1": "alimony paid", "2": "adoption expenses", "3": "small employer employee's health insurance"}
SCHEDULE_A = {"1": "medical and dental expenses", "5": "real estate taxes", "6": "FICA and self-employment tax", "7": "Railroad Retirement tier 1",
              "8": "other taxes", "10a": "mortgage interest on Form 1098", "10b": "other mortgage interest", "11": "vehicle loan interest",
              "12": "points", "13": "investment interest", "15": "cash contributions", "16": "other contributions", "17": "contribution carryover",
              "19": "long-term care insurance", "20": "other deductions", "24a": "Alabama casualty loss (Form 4684)",
              "25": "Alabama job expenses", "26": "other Alabama expenses"}
_two = lambda names, head: grid(tuple((k, f"{head} line {k}: {v}") for k, v in names.items()), ("b", "B: all sources"), ("c", "C: Alabama"))
ENTRY_TABLES = {
    "income": _two(INCOME, "Part I"), "adjustments": _two(ADJUSTMENTS, "Part II"),
    "other_adjustments": grid(tuple((k, f"Part III line {k}: {v}") for k, v in OTHER.items()), ("amount", "Amount")),
    "schedule_a": grid(tuple((k, f"Schedule A line {k}: {v}") for k, v in SCHEDULE_A.items()), ("amount", "Amount")),
    "federal_tax": call("taxora.state_al_form40", "federal_tax_deduction")}
ENTRY_CHOICES = {"status": STATUSES}
ENTRY_CAPTIONS = {
    "wages_b": "Line 5B: wages, all sources", "wages_c": "Line 5C: wages, Alabama", "withholding": "Lines 5A and 21: Alabama tax withheld",
    "joint_federal_agi": "Part IV line 1: joint federal AGI (separate Alabama return only)", "own_federal_agi": "Part IV line 2: your federal AGI",
    "federal_agi": "Part VI line 6: federal AGI", "oc_net_tax": "Line 20: net tax from Schedule OC (blank: line 19)",
    "estimated_payments": "Line 22: estimated and extension payments", "cp_payments": "Line 23: Schedule CP payments",
    "prior_payments": "Line 24: previous payments (amended)", "refundable_credits": "Line 25: Schedule OC line F6",
    "prior_refund": "Line 27: previous refund (amended)", "penalty": "Line 30: estimated tax penalty", "apply_to_2026": "Line 32: applied to 2026",
    "casualty_box_a": "Schedule A line 24: box A loss (no 10% reduction)"}


def _grid(table, names, columns, may_be_negative):
    unknown = sorted(set(table or {}) - set(names))
    if unknown:
        raise refuse('State AL Form40Nr', 'see message', f"{_P} has no entry line {unknown[0]}.", f"{_P} has no entry line {unknown[0]}.")
    read = signed if may_be_negative else lambda v: nonneg(_P, "adjustment", v)
    return {(k, c): read((table or {}).get(k, {}).get(c, "0") or "0") for k in names for c in columns}


def itemized(amounts, *, agi_b, agi_c, ratio, joint=False, casualty_box_a=False):
    require_state_package("AL")
    name = "Alabama Form 40NR Schedule A"
    unknown = sorted(set(amounts or {}) - set(SCHEDULE_A))
    if unknown:
        raise refuse('State AL Form40Nr', 'see message', f"{name} has no entry line {unknown[0]}.", f"{name} has no entry line {unknown[0]}.")
    l = {k: nonneg(name, "line " + k, (amounts or {}).get(k, {}).get("amount", "0") or "0") for k in SCHEDULE_A}
    l["2"] = max(ZERO, agi_b)
    l["3"] = whole(l["2"] * Decimal("0.04"))
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["9"] = l["5"] + l["6"] + l["7"] + l["8"]
    over = max(ZERO, ((agi_b - (200000 if joint else 100000)) / 1000).to_integral_value(ROUND_CEILING))
    l["11c"] = max(ZERO, min(l["11"], Decimal(10000)) - 200 * over)
    l["14"] = l["10a"] + l["10b"] + l["11c"] + l["12"] + l["13"]
    l["18"] = l["15"] + l["16"] + l["17"]
    l["21"] = l["4"] + l["9"] + l["14"] + l["18"] + l["19"] + l["20"]
    l["22"] = ratio * 100
    l["23"] = whole(l["21"] * ratio)
    here = max(ZERO, agi_c)
    l["24b"] = ZERO if casualty_box_a or not l["24a"] else whole(here / 10)
    l["24c"] = max(ZERO, l["24a"] - l["24b"])
    l["27"] = l["25"] + l["26"]
    l["28"] = whole(here * Decimal("0.02"))
    l["29"] = max(ZERO, l["27"] - l["28"])
    l["30"] = l["23"] + l["24c"] + l["29"]
    return l


def compute_40nr(*, status, wages_b="0", wages_c="0", withholding="0", income=None, adjustments=None, other_adjustments=None, schedule_a=None,
                 casualty_box_a=False, federal_tax=None, joint_federal_agi="0", own_federal_agi="0", dependents=0, federal_agi="0",
                 oc_net_tax=None, estimated_payments="0", cp_payments="0", prior_payments="0", refundable_credits="0", prior_refund="0",
                 penalty="0", apply_to_2026="0", amended=False, part_year=False, net_operating_loss=False, spouse_other_deduction_type=False,
                 lived_apart_all_year=False, reviewed=False):
    require_state_package("AL")
    if not reviewed:
        raise refuse('State AL Form40Nr', 'n/a', f"{_P} input must be reviewed.", f"{_P} input must be reviewed.")
    if status not in STATUSES:
        raise refuse('State AL Form40Nr', 'n/a', f"{_P} filing status must be single, mfj, mfs or hof.", f"{_P} filing status must be single, mfj, mfs or hof.")
    if part_year or net_operating_loss:
        raise refuse('State AL Form40Nr', 'n/a', f"{_P}: part-year residents (Form 40) and net operating losses (Form NOL-85A) are not built.", f"{_P}: part-year residents (Form 40) and net operating losses (Form NOL-85A) are not built.")
    if status == "mfs" and spouse_other_deduction_type and not lived_apart_all_year:
        raise refuse('State AL Form40Nr', 'n/a', f"{_P}: separate spouses must claim the same deduction type unless apart all year.", f"{_P}: separate spouses must claim the same deduction type unless apart all year.")
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"5_A": n("5A", withholding), "5_B": n("5B", wages_b), "5_C": n("5C", wages_c)}
    one, two = _grid(income, INCOME, "bc", True), _grid(adjustments, ADJUSTMENTS, "bc", False)
    if one["2", "c"] or one["3", "c"] or two["2", "c"]:
        raise refuse('State AL Form40Nr', 'n/a', f"{_P}: alimony received, pensions and the early withdrawal penalty have no Alabama column.", f"{_P}: alimony received, pensions and the early withdrawal penalty have no Alabama column.")
    if one["2", "b"] < 0 or one["3", "b"] < 0:
        raise refuse('State AL Form40Nr', '2', f"{_P} Part I lines 2 and 3 cannot be negative.", f"{_P} Part I lines 2 and 3 cannot be negative.")
    for (k, c), v in one.items():
        if not (c == "c" and k in "23"):
            l[f"I{k}_{c.upper()}"] = v
    for (k, c), v in two.items():
        if not (c == "c" and k == "2"):
            l[f"II{k}_{c.upper()}"] = v
    for c in "BC":
        l["I9_" + c] = l["6_" + c] = sum((v for (_k, col), v in one.items() if col == c.lower()), ZERO)
        l["II8_" + c] = l["8_" + c] = sum((v for (_k, col), v in two.items() if col == c.lower()), ZERO)
        l["7_" + c] = l["5_" + c] + l["6_" + c]
        l["9_" + c] = l["7_" + c] - l["8_" + c]
    ratio = ZERO
    if l["9_C"] > 0:
        ratio = Decimal(1) if l["9_C"] >= l["9_B"] else (l["9_C"] / l["9_B"]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
    percent = l["10"] = ratio * 100
    three = _grid(other_adjustments, OTHER, ("amount",), False)
    l.update({f"III{k}": v for (k, _c), v in three.items()})
    l["III4"] = l["11_B"] = sum(three.values(), ZERO)
    l["III5"] = percent
    l["III6"] = l["11_C"] = whole(l["III4"] * ratio)
    l["12_B"], l["12_C"] = l["9_B"] - l["11_B"], l["9_C"] - l["11_C"]
    agi = str(max(ZERO, l["12_B"]))
    if schedule_a:
        a = itemized(schedule_a, agi_b=l["12_B"], agi_c=l["12_C"], ratio=ratio, joint=status == "mfj", casualty_box_a=casualty_box_a)
        l["13"] = a["30"]
    else:
        a, l["13"] = None, whole(standard_deduction(status, agi) * ratio)
    zero = dict.fromkeys(("federal_tax_line22", "niit_form8960", "eic", "additional_child_credit", "american_opportunity",
                          "refundable_adoption", "form_2439_credits"), "0")
    tax = whole(federal_tax_deduction(**{**zero, **(federal_tax or {})}))
    l["IV4"], base = tax, tax
    joint, own = n("IV1", joint_federal_agi), signed(own_federal_agi)
    if joint:
        if status != "mfs" or not 0 <= own <= joint:
            raise refuse('State AL Form40Nr', '1', f"{_P} Part IV lines 1-3 are for a separate return after a joint federal return.", f"{_P} Part IV lines 1-3 are for a separate return after a joint federal return.")
        share = (own / joint).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        l["IV1"], l["IV2"], l["IV3"] = joint, own, share * 100
        l["IV5"] = base = whole(tax * share)
    l["IV6"] = percent
    l["IV7"] = l["14"] = whole(base * ratio)
    l["15"] = whole(PERSONAL[status] * ratio)
    l["V1"] = Decimal(count(_P, "dependents", dependents, 30))
    l["V2"] = l["V1"] * dependent_amount(agi)
    l["V3"] = percent
    l["V4"] = l["16"] = whole(l["V2"] * ratio)
    l["VI6"] = signed(federal_agi)
    l["17"] = l["13"] + l["14"] + l["15"] + l["16"]
    l["18"] = max(ZERO, l["12_C"] - l["17"])
    l["19"] = whole(tax_on(str(l["18"]), status))
    l["20"] = l["19"] if oc_net_tax is None else n("20", oc_net_tax)
    l["21"] = l["5_A"]
    for line, value in (("22", estimated_payments), ("23", cp_payments), ("24", prior_payments), ("25", refundable_credits), ("27", prior_refund),
                        ("30", penalty), ("32", apply_to_2026)):
        l[line] = n(line, value)
    if (l["24"] or l["27"]) and not amended:
        raise refuse('State AL Form40Nr', '24', f"{_P} lines 24 and 27 are for amended returns only.", f"{_P} lines 24 and 27 are for amended returns only.")
    l["26"] = l["21"] + l["22"] + l["23"] + l["24"] + l["25"]
    l["28"] = l["26"] - l["27"]
    if l["28"] < 0:
        raise refuse('State AL Form40Nr', '27', f"{_P} line 27 cannot exceed line 26.", f"{_P} line 27 cannot exceed line 26.")
    l["29"] = l["20"] - l["28"] + l["30"] if l["20"] > l["28"] else ZERO
    l["31"] = max(ZERO, l["28"] - l["20"])
    if l["31"] and l["30"] + l["32"] > l["31"] or l["32"] and not l["31"]:
        raise refuse('State AL Form40Nr', '30', f"{_P} lines 30 and 32 cannot exceed the line 31 overpayment.", f"{_P} lines 30 and 32 cannot exceed the line 31 overpayment.")
    l["33"] = l["31"] - l["30"] - l["32"] if l["31"] else ZERO
    if a:
        l["schedule_a"] = a
    return l
