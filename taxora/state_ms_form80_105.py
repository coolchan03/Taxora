"""Mississippi 2025 Form 80-105 (resident individual): columns A and B, itemized deductions, tax, payments and settlement.

Sources (pinned in data/ms-2025-sources-sha256.json): Form 80-105 (Rev. 09/25) and the 80-100 instructions pages 5-16 and 27. Whole dollars.
  66 = 49 (lines 38-48) - 65 (lines 50-64); 12 = $1,500 a dependent, age or blindness box + $12,000 / $8,000 / $6,000; 14 = standard
  deduction ($4,600, $3,400 HOH, $2,300) or Schedule A; 16 = 13 - 14 - 15 (half of line 12 on a separate return).
  17: 4.4% of taxable income over $10,000 in each column; a loss in one column first reduces the other.
On a combined return the deduction and exemptions may be split in any manner; with no split entered they go where the tax is lowest.
Schedule A (Form 80-108): medical over 7.5% of federal AGI, taxes less state income tax, interest, gifts, casualty, other less Mississippi gaming losses.
Entered: lines 19, 24, 25, 27, 30, 32, 33, 36. Lines 18 and 26 (Forms 80-160 and 80-161) are UNVERIFIED and refused unless the preparer accepts that.
"""
from decimal import Decimal

from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.state_ms import ADJUSTMENT_LINES, INCOME_LINES, JOINT_STATUSES, SIGNED_INCOME, STATUS, resident_income_schedules_2025
from taxora.state_ms_individual_credits import other_state_credit_2025, pass_through_credit_2025
from taxora.state_ms_use_catastrophe import catastrophe_savings_tax_2025, consumer_use_tax_2025
from taxora.whole_dollars import ZERO, amount, count, signed, whole
from .diagnostics import refuse

STATUSES = tuple(STATUS)
INCOME = dict(zip(INCOME_LINES, ("wages", "business income", "capital gain", "rents, partnerships, S corporations, trusts", "farm income", "interest", "dividends", "alimony received",
                                 "taxable pensions", "unemployment", "other income (Schedule N)")))
ADJUSTMENTS = dict(zip(ADJUSTMENT_LINES, ("IRA", "SEP, SIMPLE and qualified plans", "early withdrawal penalty", "alimony paid", "moving expense", "National Guard or Reserve pay (up to $15,000)",
                                          "prepaid tuition (MPACT)", "college savings (MACS)", "self-employed health insurance", "health savings account", "catastrophe savings account",
                                          "self-employment tax", "first-time home buyer savings", "agricultural disaster payments", "ABLE account")))
_COLUMNS = (("taxpayer", "Column A: taxpayer"), ("spouse", "Column B: spouse"))
_required = lambda *items: rows(*(Box(n, c, "text", True) for n, c in items), limit=3 if items[1][0] == "income" else 34)
SHARED_TABLES = {
    "itemized": record(("federal_agi", "Line 1: federal adjusted gross income"), ("medical", "Line 2a: medical and dental expenses"), ("taxes", "Line 3a: taxes paid"),
                       ("state_income_tax", "Line 3b: state income tax and gaming tax included"), ("interest", "Line 4: interest paid"), ("gifts", "Line 5: contributions"),
                       ("casualty", "Line 6: casualty losses (federal disaster)"), ("other", "Line 7a: other deductions"), ("gaming", "Line 7b: Mississippi gaming losses included")),
    "pass_through_entities": _required(("name", "Entity"), ("fein", "FEIN"), ("ms_taxable_income", "Mississippi taxable income"), ("tax_paid", "Tax paid"))}
ENTRY_TABLES = {
    "income": grid(tuple((n, f"Line {n}: {v}") for n, v in INCOME.items()), *_COLUMNS),
    "adjustments": grid(tuple((n, f"Line {n}: {v}") for n, v in ADJUSTMENTS.items()), *_COLUMNS), **SHARED_TABLES,
    "other_states": _required(("name", "State"), ("income", "Income"), ("deduction", "Deductions"), ("exemption", "Exemptions"), ("tax_paid", "Tax paid"))}
ENTRY_CHOICES = {"filing_status": STATUSES}
SHARED_CAPTIONS = {
    "itemized": "Schedule A (Form 80-108): itemized deductions", "taxpayer_age65_or_blind": "Line 8: taxpayer boxes (65 or over, blind)",
    "spouse_age65_or_blind": "Line 8: spouse boxes (65 or over, blind)", "spouse_deduction": "Deduction in column B (blank: lowest tax)",
    "spouse_exemption": "Exemptions in column B (blank: lowest tax)", "untaxed_purchases": "Use tax: purchases with no sales tax paid",
    "catastrophe_distribution": "Nonqualified catastrophe savings withdrawal", "homestead_residence_owned": "Still owns the homestead residence",
    "distribution_on_or_after_age_70": "Withdrawal was on or after age 70", "accept_unverified_credits": "I accept that Forms 80-160 and 80-161 are unverified"}
ENTRY_CAPTIONS = {**SHARED_CAPTIONS, "income": "Income, lines 38-48", "adjustments": "Adjustments, lines 50-64", "catastrophe_savings_limit": "Line 60: contribution limit",
                  "other_credits": "Line 19: other credits (Form 80-401)", "withholding": "Line 24: Mississippi tax withheld", "estimated_payments": "Line 25: estimated and extension payments",
                  "refund_from_original": "Line 27: refund on the original return (amended)", "estimate_interest": "Line 30: interest on underestimated tax",
                  "applied_to_next_year": "Line 32: applied to next year", "contributions": "Line 33: contributions", "interest_and_penalty": "Line 36: interest and penalty",
                  "other_states": "Line 18: tax paid to another state (Form 80-160, unverified)", "pass_through_entities": "Line 26: electing pass-through credit (Form 80-161, unverified)"}


def itemized_deductions(entered, separate):
    """Schedule A lines 1-8."""
    require_state_package("MS")
    n = lambda k: amount("Mississippi Schedule A", k.replace("_", " "), str(entered.get(k) or "0"))
    if n("state_income_tax") > n("taxes") or n("gaming") > n("other"):
        raise refuse('State MS Form80 105', '3b', "Mississippi Schedule A lines 3b and 7b cannot exceed lines 3a and 7a.", "Mississippi Schedule A lines 3b and 7b cannot exceed lines 3a and 7a.")
    if n("taxes") > (20000 if separate else 40000):
        raise refuse('State MS Form80 105', '3a', "Mississippi Schedule A line 3a is limited to $40,000 ($20,000 separate).", "Mississippi Schedule A line 3a is limited to $40,000 ($20,000 separate).")
    l = {"1": signed(str(entered.get("federal_agi") or "0")), "2a": n("medical"), "3a": n("taxes"), "3b": n("state_income_tax"), "4": n("interest"), "5": n("gifts"), "6": n("casualty"),
         "7a": n("other"), "7b": n("gaming")}
    l["2b"] = whole(max(ZERO, l["1"]) * Decimal("0.075"))
    l["2c"], l["3c"], l["7c"] = max(ZERO, l["2a"] - l["2b"]), l["3a"] - l["3b"], l["7a"] - l["7b"]
    l["8"] = l["2c"] + l["3c"] + l["4"] + l["5"] + l["6"] + l["7c"]
    return l


def exemptions(filing_status, dependents, taxpayer_boxes, spouse_boxes):
    """Lines 9-12."""
    require_state_package("MS")
    n = count("Mississippi", "dependents", dependents)
    boxes = count("Mississippi", "taxpayer boxes", taxpayer_boxes, 2) + count("Mississippi", "spouse boxes", spouse_boxes, 0 if filing_status in ("single", "head_of_family") else 2)
    if filing_status == "head_of_family" and not n:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi head of family needs a dependent in the home.", "Mississippi head of family needs a dependent in the home.")
    l = {"9": Decimal(n + boxes), "10": Decimal(1500 * (n + boxes)), "11": Decimal(12000) if filing_status == "married_separate" else STATUS[filing_status]["exemption"]}
    l["12"] = l["10"] + l["11"]
    return l


def tax_by_column(income, deduction, exemption, joint, spouse_deduction=None, spouse_exemption=None):
    """((A, B) of deduction, exemption and taxable income, tax). `income` is the (A, B) adjusted gross income."""
    require_state_package("MS")
    spare = max(ZERO, min(income[1] - 10000, deduction + exemption)) if joint else ZERO     # brings column B down to the untaxed $10,000
    typed = [None if v in (None, "") else amount("Mississippi", "column B share", str(v)) for v in (spouse_deduction, spouse_exemption)]
    if typed != [None, None]:
        part = [v or ZERO for v in typed]
    else:
        part = [min(spare, deduction), max(ZERO, spare - deduction)]
    if part[0] > deduction or part[1] > exemption or any(part) and not joint:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi column B cannot take more than the whole deduction or exemption, and only on a joint or combined return.", "Mississippi column B cannot take more than the whole deduction or exemption, and only on a joint or combined return.")
    d, e = (deduction - part[0], part[0]), (exemption - part[1], part[1])
    t = tuple(income[i] - d[i] - e[i] for i in (0, 1))
    taxed = [max(ZERO, sum(t))] if min(t) < 0 else t
    return d, e, t, whole(sum((max(ZERO, x - 10000) for x in taxed), ZERO) * Decimal("0.044"))


def settle(l, numbers, *, total_tax, withholding, estimated, pass_through, refunded, estimate_interest, next_year, contributions, penalty):
    """Payments through amount owed; `numbers` names the thirteen printed lines."""
    require_state_package("MS")
    n = lambda k, v: amount("Mississippi", "line " + k, str(v))
    withheld, paid, credit, back, payments, over, interest, adjusted, applied, gifts, refund, due, late, owed = numbers
    l[withheld], l[paid], l[credit], l[back] = n(withheld, withholding), n(paid, estimated), pass_through, n(back, refunded)
    l[payments] = l[withheld] + l[paid] + l[credit] - l[back]
    l[over], l[due] = max(ZERO, l[payments] - total_tax), max(ZERO, total_tax - l[payments])
    l[interest], l[applied], l[late] = n(interest, estimate_interest), n(applied, next_year), n(late, penalty)
    given = n(gifts or "33", contributions)
    l[adjusted] = l[over] - l[interest]
    l[refund] = l[adjusted] - l[applied] - given
    if gifts:
        l[gifts] = given
    if l[adjusted] < 0 or l[refund] < 0:
        raise refuse('State MS Form80 105', 'see message', f"Mississippi lines {interest} to {refund}: interest, carryforward and contributions cannot exceed the overpayment.", f"Mississippi lines {interest} to {refund}: interest, carryforward and contributions cannot exceed the overpayment.")
    if l[late] and l[over]:
        raise refuse('State MS Form80 105', 'see message', f"Mississippi line {late} needs a balance due.", f"Mississippi line {late} needs a balance due.")
    l[owed] = l[due] + l[late]


def pass_through(entities, accepted):
    require_state_package("MS")
    return whole(Decimal(pass_through_credit_2025(entities=entities, reviewed=True, allow_unverified=accepted)["credit"])) if entities else ZERO


def other_taxes(purchases, distribution, owned, seventy):
    """Consumer use tax and catastrophe savings tax."""
    require_state_package("MS")
    use = consumer_use_tax_2025(untaxed_out_of_state_purchases=str(purchases), reviewed=True)
    savings = catastrophe_savings_tax_2025(nonqualified_distribution=str(distribution), homestead_residence_owned=owned, distribution_on_or_after_age_70=seventy, reviewed=True)
    return whole(Decimal(use["tax"])), whole(Decimal(savings["tax"]))


def compute_80_105(*, filing_status, dependents=0, taxpayer_age65_or_blind=0, spouse_age65_or_blind=0, income=None, adjustments=None, catastrophe_savings_limit=None,
                   itemized=None, spouse_deduction=None, spouse_exemption=None, other_credits="0", untaxed_purchases="0", catastrophe_distribution="0",
                   homestead_residence_owned=False, distribution_on_or_after_age_70=False, withholding="0", estimated_payments="0", refund_from_original="0",
                   estimate_interest="0", applied_to_next_year="0", contributions="0", interest_and_penalty="0", other_states=None, pass_through_entities=None,
                   accept_unverified_credits=False, reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi Form 80-105 input must be reviewed.", "Mississippi Form 80-105 input must be reviewed.")
    if filing_status not in STATUS:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".", "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".")
    dollars = lambda table, ok: {k: {c: (signed if k in ok else lambda v, k=k: amount("Mississippi", "line " + k, v))(str(v.get(c) or "0")) for c in ("taxpayer", "spouse")}
                                 for k, v in (table or {}).items()}
    page_2 = resident_income_schedules_2025(filing_status=filing_status, income=dollars(income, SIGNED_INCOME), adjustments=dollars(adjustments, ()),
                                            catastrophe_savings_limit=None if catastrophe_savings_limit in (None, "") else Decimal(str(catastrophe_savings_limit)))
    joint = filing_status in JOINT_STATUSES
    l = {k: whole(Decimal(v)) for k, v in page_2["lines"].items() if joint or k[-1] == "A"}
    l.update(exemptions(filing_status, dependents, taxpayer_age65_or_blind, spouse_age65_or_blind))
    out = {}
    if itemized:
        out["schedule_a"] = itemized_deductions(itemized, filing_status == "married_separate")
        deduction = out["schedule_a"]["8"]
    else:
        deduction = STATUS[filing_status]["standard_deduction"]
    exemption = whole(l["12"] / 2) if filing_status == "married_separate" else l["12"]
    agi = (l["66A"], l.get("66B", ZERO))
    d, e, t, l["17"] = tax_by_column(agi, deduction, exemption, joint, spouse_deduction, spouse_exemption)
    for i, c in enumerate("AB" if joint else "A"):
        l["13" + c], l["14" + c], l["15" + c], l["16" + c] = agi[i], d[i], e[i], t[i]
    l["18"] = whole(Decimal(other_state_credit_2025(ms_tax_due=l["17"], states=[{**s, **{k: Decimal(str(v)) for k, v in s.items() if k != "name"}} for s in other_states], reviewed=True,
                                                    allow_unverified=accept_unverified_credits)["credit"])) if other_states else ZERO
    l["19"] = amount("Mississippi", "line 19", str(other_credits))
    if l["19"] > l["17"] - l["18"]:
        raise refuse('State MS Form80 105', '19', "Mississippi line 19 credits cannot exceed the tax left after line 18.", "Mississippi line 19 credits cannot exceed the tax left after line 18.")
    l["20"] = l["17"] - l["18"] - l["19"]
    l["21"], l["22"] = other_taxes(untaxed_purchases, catastrophe_distribution, homestead_residence_owned, distribution_on_or_after_age_70)
    l["23"] = l["20"] + l["21"] + l["22"]
    settle(l, ("24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37"), total_tax=l["23"], withholding=withholding, estimated=estimated_payments,
           pass_through=pass_through([{**s, **{k: Decimal(str(s[k])) for k in ("ms_taxable_income", "tax_paid")}} for s in pass_through_entities or ()], accept_unverified_credits),
           refunded=refund_from_original, estimate_interest=estimate_interest, next_year=applied_to_next_year, contributions=contributions, penalty=interest_and_penalty)
    return {**l, **out}
