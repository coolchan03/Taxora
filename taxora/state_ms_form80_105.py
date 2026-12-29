"""Mississippi 2025 Form 80-105 (resident individual): columns A and B, itemized deductions, tax, payments and settlement.

Sources (pinned in data/ms-2025-sources-sha256.json): Form 80-105 (Rev. 09/25) and the 80-100 instructions pages 5-16 and 27. Whole dollars.
  66 = 49 (lines 38-48) - 65 (lines 50-64); 12 = $1,500 a dependent, age or blindness box + $12,000 / $8,000 / $6,000; 14 = standard
  deduction ($4,600, $3,400 HOH, $2,300) or Schedule A; 16 = 13 - 14 - 15 (half of line 12 on a separate return).
  17: 4.4% of taxable income over $10,000 in each column; a loss in one column first reduces the other.
On a combined return the deduction and exemptions may be split in any manner; with no split entered they go where the tax is lowest.
Schedule A (Form 80-108): medical over 7.5% of federal AGI, taxes less state income tax, interest, gifts, casualty, other less Mississippi gaming losses.
Lines 18 and 26 come from the pinned 2025 Forms 80-160 and 80-161. Form 80-107 statements reconcile to line 24. Form 80-108 feeds line 33 (Part III check-offs; optional `checkoffs_108`), line 41 (Part IV; optional `schedule_iv_108`) and line 48 (Part V Schedule N; optional `schedule_n_108`). A Form 80-401 result (`credit_summary`) feeds line 19. The result carries the schedule sections so the official-PDF print set prints them with the return.
"""
from decimal import Decimal

from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.state_ms import _ms107, ADJUSTMENT_LINES, INCOME_LINES, JOINT_STATUSES, SIGNED_INCOME, STATUS, resident_income_schedules_2025
from taxora.state_ms_form80_108 import (CHECKOFF_BOXES, SCHEDULE_IV_BOXES, SCHEDULE_N_BOXES,
                                        checkoffs_108 as _checkoffs_108,
                                        schedule_b_108_totals as _schedule_b_totals,
                                        schedule_iv_108 as _schedule_iv_108,
                                        schedule_n_108 as _schedule_n_108)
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
_PENALTY_FIELDS = (
    Box("prior", "2024 net tax liability", "text", True),
    Box("withdrawal", "80-108 Schedule N line 2", "text", True),
    Box("filing", "Months filed late", "count", True),
    Box("payment", "Months paid late", "count", True),
    Box("estimates", "2025 estimates paid (yes or no)", "text", True),
    Box("ordinary", "Ordinary calculation without exceptions (yes)", "text", True),
) + tuple(box for c in "ABCD" for box in (
    Box("paid_" + c, "Column " + c + " line 6", "text", True),
    Box("months_" + c, "Column " + c + " months", "count", True)))

SHARED_TABLES = {
    "worksheet_320": record(*_PENALTY_FIELDS),
    "statements_107": rows(Box("statement_id", "Statement reference", "text", True),
                           Box("kind", "W-2, 1099 or W-2G", "text", True),
                           Box("ms_withholding", "Mississippi withholding only", "text", True)),
    "itemized": record(("federal_agi", "Line 1: federal adjusted gross income"), ("medical", "Line 2a: medical and dental expenses"), ("taxes", "Line 3a: taxes paid"),
                       ("state_income_tax", "Line 3b: state income tax and gaming tax included"), ("interest", "Line 4: interest paid"), ("gifts", "Line 5: contributions"),
                       ("casualty", "Line 6: casualty losses (federal disaster)"), ("other", "Line 7a: other deductions"), ("gaming", "Line 7b: Mississippi gaming losses included")),
    "pass_through_entities": _required(("name", "Entity"), ("fein", "FEIN"), ("ms_taxable_income", "Mississippi taxable income"), ("tax_paid", "Tax paid"))}
ENTRY_TABLES = {
    "schedule_b_108": grid((("1","All interest"), ("2","Exempt interest"),
                            ("4","All dividends"), ("5","Exempt distributions")), *_COLUMNS),
    "income": grid(tuple((n, f"Line {n}: {v}") for n, v in INCOME.items()), *_COLUMNS),
    "adjustments": grid(tuple((n, f"Line {n}: {v}") for n, v in ADJUSTMENTS.items()), *_COLUMNS),
    "schedule_iv_108": record(*SCHEDULE_IV_BOXES),
    "schedule_n_108": record(*SCHEDULE_N_BOXES),
    "checkoffs_108": record(*CHECKOFF_BOXES), **SHARED_TABLES,
    "other_states": _required(("name", "State"), ("income", "Income"), ("deduction", "Deductions"), ("exemption", "Exemptions"), ("tax_paid", "Tax paid"))}
ENTRY_CHOICES = {"filing_status": STATUSES}
SHARED_CAPTIONS = {
    "worksheet_320": "80-320 interest and penalties (complete all fields or leave blank)",
    "statements_107": "80-107 withholding detail (2025)",
    "itemized": "Schedule A (Form 80-108): itemized deductions", "taxpayer_age65_or_blind": "Line 8: taxpayer boxes (65 or over, blind)",
    "spouse_age65_or_blind": "Line 8: spouse boxes (65 or over, blind)", "spouse_deduction": "Deduction in column B (blank: lowest tax)",
    "spouse_exemption": "Exemptions in column B (blank: lowest tax)", "untaxed_purchases": "Use tax: purchases with no sales tax paid",
    "catastrophe_distribution": "Nonqualified catastrophe savings withdrawal", "homestead_residence_owned": "Still owns the homestead residence",
    "distribution_on_or_after_age_70": "Withdrawal was on or after age 70", "accept_unverified_credits": "Legacy acknowledgement: Forms 80-160 and 80-161 are now pinned (leave blank)"}
ENTRY_CAPTIONS = {**SHARED_CAPTIONS, "schedule_b_108": "80-108 Schedule B interest and dividends", "income": "Income, lines 38-48", "adjustments": "Adjustments, lines 50-64", "catastrophe_savings_limit": "Line 60: contribution limit",
                  "other_credits": "Line 19: other credits (Form 80-401)", "withholding": "Line 24: Mississippi tax withheld", "estimated_payments": "Line 25: estimated and extension payments",
                  "refund_from_original": "Line 27: refund on the original return (amended)", "estimate_interest": "Line 30: interest on underestimated tax",
                  "applied_to_next_year": "Line 32: applied to next year", "contributions": "Line 33: contributions", "interest_and_penalty": "Line 36: interest and penalty",
                  "other_states": "Line 18: tax paid to another state (Form 80-160)", "pass_through_entities": "Line 26: electing pass-through credit (Form 80-161)",
                  "schedule_iv_108": "80-108 Part IV: rents, royalties, partnerships (feeds line 41)", "schedule_n_108": "80-108 Schedule N: other income (feeds line 48)",
                  "checkoffs_108": "80-108 Part III: voluntary contribution check-offs (feeds line 33)", "credit_summary": "Form 80-401 credit summary (feeds line 19)"}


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


def settle(l, numbers, *, total_tax, withholding, estimated, pass_through, refunded, estimate_interest, next_year, contributions, penalty, worksheet=None, net_tax=None):
    """Payments through amount owed; `numbers` names the thirteen printed lines."""
    require_state_package("MS")
    n = lambda k, v: amount("Mississippi", "line " + k, str(v))
    withheld, paid, credit, back, payments, over, interest, adjusted, applied, gifts, refund, due, late, owed = numbers
    l[withheld], l[paid], l[credit], l[back] = n(withheld, withholding), n(paid, estimated), pass_through, n(back, refunded)
    l[payments] = l[withheld] + l[paid] + l[credit] - l[back]
    l[over], l[due] = max(ZERO, l[payments] - total_tax), max(ZERO, total_tax - l[payments])
    result = None
    if worksheet is not None:
        from taxora.state_ms_form80_320 import compute_80_320
        if (not isinstance(worksheet, dict) or set(worksheet) != {b.name for b in _PENALTY_FIELDS}
                or worksheet["ordinary"] != "yes" or worksheet["estimates"] not in ("yes","no")):
            raise refuse("80-320", "Inputs", "Incomplete or exceptional worksheet.",
                         "Review every installment and the two exception questions.")
        installments = {c: {"withheld_or_paid": worksheet["paid_"+c], "months": worksheet["months_"+c]}
                        for c in "ABCD"}
        if n("6", worksheet["paid_A"]) < l[withheld]:
            raise refuse("80-320", "6A", "Column A excludes withholding.", "Include all Mississippi withholding.")
        result = compute_80_320(liability_2025=net_tax, liability_2024=worksheet["prior"],
            installments=installments, balance_due=l[due], late_filing_months=worksheet["filing"],
            late_payment_months=worksheet["payment"], unqualified_home_withdrawal=worksheet["withdrawal"],
            no_estimates_paid=worksheet["estimates"] == "no")
        if withheld == "26":  # Form 80-205
            result["form"] = "Mississippi Form 80-320 (nonresident line set)"
        from_refund = whole(result["line11"] + result["line12"]) if l[over] else ZERO
        on_balance = ZERO if l[over] else whole(result["line19"])
        for key, control, expected in ((interest, estimate_interest, from_refund), (late, penalty, on_balance)):
            if control is not None and n(key, control) != expected:
                raise refuse("80-320", key, "Manual penalty conflicts with the worksheet.", "Reconcile or clear the control.")
        estimate_interest, penalty = from_refund, on_balance
    l[interest] = ZERO if estimate_interest is None else n(interest, estimate_interest)
    l[late] = ZERO if penalty is None else n(late, penalty)
    l[applied] = n(applied, next_year)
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
    return result


def pass_through(entities, accepted=None):
    require_state_package("MS")
    return whole(Decimal(pass_through_credit_2025(entities=entities, reviewed=True)["credit"])) if entities else ZERO


def pass_through_result(entities, ms_tax_due=None):
    """Form 80-161 result for the entities (includes lines 4-6 when ms_tax_due is given)."""
    require_state_package("MS")
    return pass_through_credit_2025(entities=entities, ms_tax_due=ms_tax_due, reviewed=True) if entities else None


def _merge_schedule_line(income, line, total, joint, source):
    value = income.get(line)
    if value in (None, ""):
        income[line] = {"taxpayer": total, "spouse": ZERO} if joint else {"taxpayer": total}
        return
    bad = refuse("80-108", line, f"{source} does not match Form 80-105 line {line}.",
                 "Enter the 80-108 amount once, or give matching line columns.")
    if not isinstance(value, dict) or not set(value) <= {"taxpayer", "spouse"}:
        raise bad
    try:
        a = signed(str(value.get("taxpayer") or "0"))
        b = signed(str(value.get("spouse") or "0"))
    except ValueError:
        raise bad from None
    if a + b != total:
        raise bad


def _credit_summary_summary(credit_summary):
    cs = credit_summary.get("credit_summary", credit_summary) if isinstance(credit_summary, dict) else None
    if not isinstance(cs, dict) or "1" not in cs:
        raise refuse("80-401", "1", "Credit summary must be the result of compute_80_401.",
                     "Enter the Form 80-401 rows on the Form 80-401 screen.")
    return cs


def other_taxes(purchases, distribution, owned, seventy):
    """Consumer use tax and catastrophe savings tax."""
    require_state_package("MS")
    use = consumer_use_tax_2025(untaxed_out_of_state_purchases=str(purchases), reviewed=True)
    savings = catastrophe_savings_tax_2025(nonqualified_distribution=str(distribution), homestead_residence_owned=owned, distribution_on_or_after_age_70=seventy, reviewed=True)
    return whole(Decimal(use["tax"])), whole(Decimal(savings["tax"]))


def withholding_107(statements, control):
    """Reconcile a manual control with the sum of reviewed statement rows."""
    require_state_package("MS")
    if statements is None:
        return "0" if control is None else control
    if not isinstance(statements, list):
        raise refuse("80-107", "Statement", "Expected a list.", "Use the statement rows.")
    detail = []
    for row in statements:
        if (type(row) is not dict
                or not {"statement_id", "kind", "ms_withholding"} <= set(row) <= {"statement_id", "kind", "ms_withholding", "wages", "other_state_income"}):
            raise refuse("80-107", "Statement", "Incomplete withholding row.", "Check the statement reference, kind and Mississippi withholding.")
        if not isinstance(row["statement_id"], (str, Decimal)) or str(row["statement_id"]).strip() == "":
            raise refuse("80-107", "Statement", "Missing statement reference.", "Enter a unique reference.")
        detail.append(dict(statement_id=str(row["statement_id"]), kind=row["kind"], tax_year=2025, reviewed=True,
                           ms_withholding=amount("80-107", "Mississippi tax", str(row["ms_withholding"]))))
    total = _ms107(detail)
    if control is not None and amount("80-107", "Control", str(control)) != total:
        raise refuse("80-107", "Withholding", "Statement total differs from entered tax.", "Reconcile both totals.")
    return total


def compute_80_105(*, filing_status, dependents=0, taxpayer_age65_or_blind=0, spouse_age65_or_blind=0, income=None, adjustments=None, catastrophe_savings_limit=None,
                   itemized=None, spouse_deduction=None, spouse_exemption=None, other_credits="0", untaxed_purchases="0", catastrophe_distribution="0",
                   homestead_residence_owned=False, distribution_on_or_after_age_70=False, withholding=None, statements_107=None, schedule_b_108=None, estimated_payments="0", refund_from_original="0",
                   estimate_interest=None, worksheet_320=None, applied_to_next_year="0", contributions="0", interest_and_penalty=None, other_states=None, pass_through_entities=None,
                   schedule_iv_108=None, schedule_n_108=None, checkoffs_108=None, credit_summary=None, accept_unverified_credits=False, reviewed=False):
    require_state_package("MS")
    if reviewed is not True:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi Form 80-105 input must be reviewed.", "Mississippi Form 80-105 input must be reviewed.")
    if filing_status not in STATUS:
        raise refuse('State MS Form80 105', 'n/a', "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".", "Mississippi filing status must be one of " + ", ".join(STATUSES) + ".")
    joint = filing_status in JOINT_STATUSES
    out = {}
    if income is not None and not isinstance(income, dict):
        raise refuse('State MS Form80 105', 'Income', "Income must be keyed by printed line number.", "Send the income table.")
    if adjustments is not None and not isinstance(adjustments, dict):
        raise refuse('State MS Form80 105', 'Adjustments', "Adjustments must be keyed by printed line number.", "Send the adjustment table.")
    income = {} if income is None else dict(income)
    if schedule_iv_108 is not None:
        iv = _schedule_iv_108(schedule_iv_108)
        out["schedule_iv"] = iv
        _merge_schedule_line(income, "41", iv["c"], joint, "Form 80-108 Part IV line C")
    if schedule_n_108 is not None:
        sn = _schedule_n_108(schedule_n_108)
        out["schedule_n"] = sn
        _merge_schedule_line(income, "48", sn["10"], joint, "Form 80-108 Schedule N line 10")
    if checkoffs_108 is not None:
        ck = _checkoffs_108(checkoffs_108)
        out["checkoffs"] = ck
        given = amount("Mississippi", "line 33", str(contributions or "0"))
        if given and given != ck["total"]:
            raise refuse("80-108", "33", "Form 80-105 line 33 differs from the Form 80-108 Part III check-off total.", "Remove the duplicate line 33 amount or match the check-offs.")
        contributions = ck["total"]
    if credit_summary is not None:
        cs = _credit_summary_summary(credit_summary)
        line19 = whole(Decimal(str(cs["1"])))
        given = amount("Mississippi", "line 19", str(other_credits or "0"))
        if given and given != line19:
            raise refuse("80-401", "1", "Form 80-105 line 19 differs from the Form 80-401 line 1 total.", "Remove the duplicate line 19 amount or match the credit summary.")
        other_credits = line19
        out["credit_summary"] = cs
    dollars = lambda table, ok: {k: {c: (signed if k in ok else lambda v, k=k: amount("Mississippi", "line " + k, v))(str(v.get(c) or "0")) for c in ("taxpayer", "spouse")}
                                 for k, v in (table or {}).items()}
    b = None
    if schedule_b_108 is not None:
        if type(schedule_b_108) is not dict or set(schedule_b_108) != {"1", "2", "4", "5"}:
            raise refuse("80-108", "Schedule B", "Missing or extra rows.", "Enter lines 1, 2, 4 and 5 including zeros.")
        b = {person: dict(tax_year=2025, reviewed=True) for person in
             (("taxpayer","spouse") if filing_status in JOINT_STATUSES else ("taxpayer",))}
        for line, columns in schedule_b_108.items():
            if not isinstance(columns, dict) or not columns or set(columns) - {"taxpayer","spouse"}:
                raise refuse("80-108", line, "Unknown column.", "Check taxpayer and spouse.")
            for person in ("taxpayer","spouse"):
                value = amount("80-108", line, str(columns.get(person, "0")))
                if person in b:
                    b[person][line] = value
                elif value:
                    raise refuse("80-108", line, "Unexpected spouse amount.", "Check filing status.")
    withholding = withholding_107(statements_107, withholding)
    page_2 = resident_income_schedules_2025(schedule_b_108=b, filing_status=filing_status, income=dollars(income, SIGNED_INCOME), adjustments=dollars(adjustments, ()),
                                            catastrophe_savings_limit=None if catastrophe_savings_limit in (None, "") else Decimal(str(catastrophe_savings_limit)))
    l = {k: whole(Decimal(v)) for k, v in page_2["lines"].items() if joint or k[-1] == "A"}
    l.update(exemptions(filing_status, dependents, taxpayer_age65_or_blind, spouse_age65_or_blind))
    if b:
        out["schedule_b"] = _schedule_b_totals(page_2["schedule_b_108"])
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
    if other_states:
        credit_160 = other_state_credit_2025(ms_tax_due=l["17"], states=[{**s, **{k: Decimal(str(v)) for k, v in s.items() if k != "name"}} for s in other_states], reviewed=True)
        l["18"] = whole(Decimal(credit_160["credit"]))
        out["form_80_160"] = credit_160["form_80_160"]
    else:
        l["18"] = ZERO
    l["19"] = amount("Mississippi", "line 19", str(other_credits))
    if l["19"] > l["17"] - l["18"]:
        raise refuse('State MS Form80 105', '19', "Mississippi line 19 credits cannot exceed the tax left after line 18.", "Mississippi line 19 credits cannot exceed the tax left after line 18.")
    l["20"] = l["17"] - l["18"] - l["19"]
    l["21"], l["22"] = other_taxes(untaxed_purchases, catastrophe_distribution, homestead_residence_owned, distribution_on_or_after_age_70)
    l["23"] = l["20"] + l["21"] + l["22"]
    pt = None
    if pass_through_entities:
        pt = pass_through_result([{**s, **{k: Decimal(str(s[k])) for k in ("ms_taxable_income", "tax_paid")}} for s in pass_through_entities], ms_tax_due=l["23"])
        pt_credit = whole(Decimal(pt["credit"]))
    else:
        pt_credit = ZERO
    charges = settle(l, ("24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37"), total_tax=l["23"], withholding=withholding, estimated=estimated_payments,
           pass_through=pt_credit,
           refunded=refund_from_original, estimate_interest=estimate_interest, next_year=applied_to_next_year, contributions=contributions, penalty=interest_and_penalty,
           worksheet=worksheet_320, net_tax=l["20"])
    if pt is not None:
        out["form_80_161"] = pt["form_80_161"]
    if charges is not None:
        out["worksheet_320"] = charges
    return {**l, **out}
