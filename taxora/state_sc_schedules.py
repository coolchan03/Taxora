"""South Carolina 2025 schedules used by SC1040 and Schedule NR: I-335, SC1040TC, I-319 and the state tax worksheet.

Sources (pinned in data/sc-2025-sources-sha256.json): I335_2025.pdf, SC1040TC_2025.pdf, I319_2025.pdf, SC1040Instr_2025.pdf, SchNRInstr_2025.pdf.
  I-335: 1c = 1a + 1b; 2c = 2a - 2b; 3 = 1c + 2c; 5 = 3 - 4 (stop at zero); 7 = 5 - 6; 9 = 3% of 7.
  SC1040TC worksheet: 3 = 2 / 1 to two decimal places (a whole percent, as in the form's 0.25 example), at most 100%; 5 = 3 x SC tax;
  6 = the other state's tax x income taxed by both / income it taxed; 7 = the smaller of 5 and 6.
  SC1040TC: 16 = 1-15; 18 = the smaller of 16 and the SC tax.
  I-319: 4 = the smaller of tuition and the $12,268 limit for a 4-year independent college (x hours / 30 when not a full year);
  7 = 50% of (4 - scholarships); 9 = at most $1,500.
  State tax addback: the smallest of itemized over standard deduction, state income or sales tax, and $40,000 ($20,000 separate) less property tax.
Refused: negative amounts, more than two other states (the form has two worksheets), a credit code that is not three digits.
Entered, not computed: Worksheet 2 (I-335B) column C, personal service amounts, credits with their own TC schedule, student eligibility.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, ratio, signed, whole
from taxora.entry_state_tables import Box, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

CENT = Decimal("0.01")
ACTIVE_TRADE = record(("worksheet_1_profit", "I-335A line 1: SC profit (loss), Schedules C and F"), ("worksheet_1_se_tax", "I-335A line 2: half of self-employment tax"),
                      ("worksheet_2_total", "Line 1b: I-335B line 22, column C, all K-1s"), ("adjustments", "Line 2a: at-risk, NOL and passive adjustments"),
                      ("partnership_se_tax", "Line 2b: half of self-employment tax, partnerships"), ("personal_services", "Line 4: amounts for personal services"),
                      ("taxed_at_entity", "Line 6: taxed at the entity level"))
OTHER_STATES = rows(Box("state", "State", "text", True), ("sc_gross_income", "Line 1: South Carolina gross income"),
                    ("taxed_by_both", "Line 2: part taxed by the other state"), ("other_state_income", "All income the other state taxed, if more"),
                    ("other_state_tax", "Tax on the other state's return, after credits"), limit=2)
CREDITS = record(("2", "Line 2: solar, hydropower, geothermal (TC-38)"), ("3", "Line 3: excess insurance premium (TC-44)"),
                 ("4", "Line 4: new jobs (TC-4)"), ("5", "Line 5: conservation contribution (TC-19)"))
MORE_CREDITS = rows(("description", "Credit description"), Box("code", "Code", "text", True), ("amount", "Amount"), limit=10)
TUITION = record(("tuition", "Line 2: qualified tuition paid"), ("independent", "4-year independent college", "bool"),
                 ("credit_hours", "Line 1: semester hours, if not a full year"), ("scholarships", "Line 5: scholarships and grants"))
STATE_TAX = record(("itemized", "Total itemized deductions"), ("standard", "Federal standard deduction you could have used"),
                   ("income_tax", "Schedule A line 5a: income or sales tax"), ("property_tax", "Schedule A lines 5b and 5c: property tax"))


def active_trade(prefix, *, worksheet_1_profit="0", worksheet_1_se_tax="0", worksheet_2_total="0", adjustments="0", partnership_se_tax="0",
                 personal_services="0", taxed_at_entity="0"):
    require_state_package("SC")
    n = lambda label, v: nonneg(prefix, "I-335 " + label, v)
    s = {"1a": signed(worksheet_1_profit) - n("Worksheet 1 line 2", worksheet_1_se_tax), "1b": signed(worksheet_2_total)}
    s["1c"] = s["1a"] + s["1b"]
    s["2a"], s["2b"] = signed(adjustments), n("line 2b", partnership_se_tax)
    s["2c"] = s["2a"] - s["2b"]
    s["3"] = s["1c"] + s["2c"]
    s["9"] = ZERO
    if s["3"] <= 0:
        return s
    s["4"] = n("line 4", personal_services)
    s["5"] = s["3"] - s["4"]
    if s["5"] <= 0:
        return s
    s["6"] = n("line 6", taxed_at_entity)
    s["7"] = s["5"] - s["6"]
    if s["7"] > 0:
        s["9"] = whole(s["7"] * Decimal("0.03"))
    return s


def credits(prefix, sc_tax, other_states=(), listed=None, more=()):
    """SC1040TC lines; `other_states` rows follow OTHER_STATES. Worksheet lines are 1a-7a and 1b-7b."""
    require_state_package("SC")
    n = lambda label, v: nonneg(prefix, "SC1040TC " + label, v)
    if len(other_states) > 2:
        raise refuse('State SC Schedules', 'n/a', f"{prefix}: the SC1040TC worksheet has room for two other states.", f"{prefix}: the SC1040TC worksheet has room for two other states.")
    s = {"1": ZERO, "17": whole(sc_tax)}
    for c, r in zip("ab", other_states):
        gross, both = n("worksheet line 1", r.get("sc_gross_income") or "0"), n("worksheet line 2", r.get("taxed_by_both") or "0")
        if both > gross:
            raise refuse('State SC Schedules', '2', f"{prefix}: SC1040TC worksheet line 2 cannot be more than line 1.", f"{prefix}: SC1040TC worksheet line 2 cannot be more than line 1.")
        theirs = n("income taxed by the other state", r.get("other_state_income") or str(both))
        share = min(Decimal(1), ratio(both, theirs, 2))
        w = {"1": gross, "2": both, "4": whole(sc_tax), "6": whole(n("other state's tax", r.get("other_state_tax") or "0") * share)}
        w["3"] = ratio(both, gross, 2, cap=True) * 100
        w["5"] = whole(w["3"] * w["4"] / 100)
        w["7"] = min(w["5"], w["6"])
        s.update({f"w{k}{c}": v for k, v in w.items()})
        s["1"] += w["7"]
    for line, v in (listed or {}).items():
        if str(line) not in ("2", "3", "4", "5"):
            raise refuse('State SC Schedules', 'see message', f"{prefix}: SC1040TC has no typed line {line}.", f"{prefix}: SC1040TC has no typed line {line}.")
        s[str(line)] = n(f"line {line}", v)
    for line, r in enumerate(more, 6):
        code = str(r.get("code") or "").strip()
        if len(code) != 3 or not code.isdigit() or line > 15:
            raise refuse('State SC Schedules', '6', f"{prefix}: SC1040TC lines 6-15 take up to ten credits, each with its three-digit code.", f"{prefix}: SC1040TC lines 6-15 take up to ten credits, each with its three-digit code.")
        s[str(line)] = n(f"line {line}", r.get("amount") or "0")
    s["16"] = sum((v for k, v in s.items() if k.isdigit() and int(k) < 16), ZERO)
    s["18"] = min(s["16"], s["17"])
    return s


def tuition_credit(prefix, *, tuition="0", independent=False, credit_hours="", scholarships="0"):
    require_state_package("SC")
    n = lambda label, v: nonneg(prefix, "I-319 " + label, v)
    s = {"2": n("line 2", tuition)}
    s["4"] = s["2"]
    if independent:
        hours = Decimal(30) if str(credit_hours or "").strip() == "" else nonneg(prefix, "I-319 credit hours", credit_hours)
        s["3"] = whole(Decimal(12268) * min(hours, Decimal(30)) / 30)
        s["4"] = min(s["2"], s["3"])
    s["5"] = n("line 5", scholarships)
    s["6"] = max(ZERO, s["4"] - s["5"])
    s["7"] = whole(s["6"] / 2)
    s["9"] = min(s["7"], Decimal(1500))
    return s


def state_tax_addback(prefix, separate, *, itemized="0", standard="0", income_tax="0", property_tax="0"):
    require_state_package("SC")
    n = lambda label, v: nonneg(prefix, "state tax worksheet " + label, v)
    over = n("line 1", itemized) - (ZERO if separate else n("line 2", standard))
    room = Decimal(20000 if separate else 40000) - n("property tax", property_tax)
    return max(ZERO, min(over, n("line 4", income_tax), room))
