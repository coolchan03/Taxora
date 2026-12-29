"""Oregon 2025 Form OR-40-N (nonresident) and Form OR-40-P (part-year resident).

Sources (pinned in data/or-2025-sources-sha256.json): or-40-n.pdf (150-101-048, Rev. 09-18-25), or-40-p.pdf (150-101-055,
Rev. 09-18-25) and or40np-i.pdf (their instructions 150-101-048-1, Rev. 12-30-25, pages 14-30). Whole dollars.
F = federal column, S = Oregon column.
  35 = 34S / 34F to three decimals (page 17, Table 4): 100% when 34S is larger, or positive with 34F zero or negative; two negative amounts are
  compared as positive ones (100% when the Oregon number is smaller, otherwise federal / Oregon); never below 0.
  OR-40-N: 42 = (39 + 40 + 41) x 35; 45 = 34S - 42 - 43; 46 = tax. OR-40-P: 43 = 34F - 39 - 40 - 41; 44 = tax; 45 = 44 x 35 (not for farm income
  averaging or the reduced pass-through rate, whose schedules already prorate).
  Exemption credit, earned income credit (9%, or 12% with a child under 3) and Kids Credit are multiplied by the percentage. The Kids Credit
  income is the larger of 34F less the deductions and modifications plus the add-back, and federal adjusted gross income.
The tax is the rate chart amount (these forms have no tax tables). Line 40 is the federal tax worksheet amount, capped here by Table 6. The tax and the caps are the OR-40 functions in state_or_form40.py.
Refused: unreviewed input, unknown status, negative amounts where the form has none, line limits (carryforward credits above the tax, amounts
applied above the refund), a claimed dependent who is not single. Entered, not computed: kicker, recapture, penalty and interest.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, whole
from taxora._state_sheet import REQUIRED, sheet, total
from taxora.release_scope import require_state_package
from taxora.state_or_form40 import (STATUSES, exemption_credit, federal_tax_subtraction, kids_credit, standard_deduction,
                                    tax_on_taxable_income)
from .diagnostics import refuse

ENTRY_CHOICES = {"alternative_method": ("", "farm income averaging", "farm asset capital gain", "reduced pass-through rate")}

_COLUMNS = {7: "wages", 8: "interest", 9: "dividends", 10: "state tax refunds", 11: "alimony received", 12: "business income", 13: "capital gain",
            14: "other gains", 15: "ira distributions", 16: "pensions", 17: "schedule e", 18: "farm income", 19: "social security unemployment other",
            21: "ira sep simple contributions", 22: "education deductions", 23: "moving expenses", 24: "self employment tax deduction",
            25: "self employed health insurance", 26: "alimony paid", 27: "other adjustments or asc np a7 a8", 30: "additions or asc np b7 b8"}
_TOP = "; ".join(f"{n}f federal {w}; {n}s oregon {w}" for n, w in _COLUMNS.items()) + (
    "; 32f federal social security and tier 1; 33f federal subtractions or asc np c7; 33s oregon subtractions or asc np c8; "
    "37 itemized deductions or a line 23; 40 federal tax liability worksheet; 41 modifications or asc np d7")
_SIGNED = " ".join(f"{n}{c}" for n in (10, 12, 13, 14, 17, 18, 19) for c in "fs")
_EXTRA = dict(filing_status=REQUIRED, age_blind_boxes=0, claimed_dependent=False, earned_income="0", spouse_itemizes=False,
              noncitizen_without_permanent_residence=False, regular_exemptions=1, severe_disability_exemptions=0, dependents=0, disabled_children=0,
              federal_earned_income_credit="0", child_under_3=False, children_under_6_count=0, kids_credit_addback="0",
              alternative_method="", alternative_tax="0")


def oregon_percentage(oregon, federal):
    """Line 35 as a percentage with one decimal."""
    require_state_package("OR")
    if oregon < 0 and federal < 0:
        oregon, federal = (-federal, -oregon) if oregon < federal else (Decimal(1), Decimal(1))
    if oregon <= 0:
        return ZERO
    if federal <= 0 or oregon >= federal:
        return Decimal("100.0")
    return (oregon / federal).quantize(Decimal("0.001"), rounding="ROUND_HALF_UP") * 100


def _top(l, prefix, status, x):
    if status not in STATUSES:
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} filing status must be one of " + ", ".join(STATUSES) + ".", f"{prefix} filing status must be one of " + ", ".join(STATUSES) + ".")
    for c in "fs":
        l["20" + c] = sum((l[f"{n}{c}"] for n in range(7, 20)), ZERO)
        l["28" + c] = sum((l[f"{n}{c}"] for n in range(21, 28)), ZERO)
        l["29" + c] = l["20" + c] - l["28" + c]
        l["31" + c] = l["29" + c] + l["30" + c]
    l["34f"] = l["31f"] - l["32f"] - l["33f"]
    l["34s"] = l["31s"] - l["33s"]
    l["35"] = oregon_percentage(l["34s"], l["34f"])
    l["35a"], l["35b"] = Decimal(int(l["35"])), Decimal(int(l["35"] * 10) % 10)
    if x["noncitizen_without_permanent_residence"]:
        l["38"] = ZERO
    else:
        l["38"] = standard_deduction(filing_status=status, age_blind_boxes=x["age_blind_boxes"], claimed_dependent=x["claimed_dependent"],
                                     earned_income=x["earned_income"], spouse_itemizes=x["spouse_itemizes"])
    l["39"] = max(l["37"], l["38"])
    l["40"] = federal_tax_subtraction(filing_status=status, federal_agi=str(max(ZERO, l["29f"])), federal_tax_liability=str(l["40"]))
    if x["alternative_method"] not in ENTRY_CHOICES["alternative_method"]:
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} alternative method must be blank or one of " + ", ".join(ENTRY_CHOICES["alternative_method"][1:]) + ".", f"{prefix} alternative method must be blank or one of " + ", ".join(ENTRY_CHOICES["alternative_method"][1:]) + ".")
    entered = whole(Decimal(str(x["alternative_tax"] or 0)))
    if entered < 0 or (entered and not x["alternative_method"]):
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} an alternative tax amount needs its method and cannot be negative.", f"{prefix} an alternative tax amount needs its method and cannot be negative.")
    return l["35"] / 100, entered


def _tax(status, x, income, entered):
    return entered if x["alternative_method"] else tax_on_taxable_income(filing_status=status, taxable_income=str(income), rate_chart_only=True)


def _credits(l, prefix, status, x, share, income, eic, kids):
    exemptions = {k: x[k] for k in ("claimed_dependent", "regular_exemptions", "severe_disability_exemptions", "dependents", "disabled_children")}
    l["6e"], full = exemption_credit(filing_status=status, federal_agi=str(l["29f"]), **exemptions)
    rate = Decimal("0.12" if x["child_under_3"] else "0.09")
    federal = Decimal(str(x["federal_earned_income_credit"] or 0))
    if federal < 0:
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} federal earned income credit cannot be negative.", f"{prefix} federal earned income credit cannot be negative.")
    l[eic] = whole(federal * rate * share)
    young = count(prefix, "children under 6", x["children_under_6_count"], x["dependents"])
    if young and status == "mfs":
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} the Kids Credit is not allowed for married filing separately.", f"{prefix} the Kids Credit is not allowed for married filing separately.")
    addback = Decimal(str(x["kids_credit_addback"] or 0))
    if addback < 0:
        raise refuse('State OR Form40Np', 'n/a', f"{prefix} Kids Credit add-back cannot be negative.", f"{prefix} Kids Credit add-back cannot be negative.")
    l[kids] = whole(kids_credit(qualifying_income=str(max(ZERO, income + addback, l["29f"])), children_under_6=young) * share)
    return whole(full * share)


def _settle(l, prefix, first):
    """The lines from "additions to tax" on have the same order on both forms; `first` is that line's number."""
    n = lambda k: str(first + k)
    l[n(2)] = l[n(0)] + l[n(1)]
    l[n(3)] = l[n(-1)] + l[n(2)]
    l[n(6)] = l[n(4)] + l[n(5)]
    l[n(7)] = max(ZERO, l[n(3)] - l[n(6)])
    if l[n(8)] > l[n(7)]:
        raise refuse('State OR Form40Np', 'see message', f"{prefix} line {n(8)} carryforward credits cannot be more than line {n(7)}.", f"{prefix} line {n(8)} carryforward credits cannot be more than line {n(7)}.")
    l[n(9)] = l[n(7)] - l[n(8)]
    l[n(18)] = total(l, *(n(k) for k in range(10, 18)))
    l[n(19)] = max(ZERO, l[n(18)] - l[n(9)])
    l[n(20)] = max(ZERO, l[n(9)] - l[n(18)])
    l[n(23)] = l[n(21)] + l[n(22)]
    l[n(24)] = max(ZERO, l[n(20)] + l[n(23)] - l[n(19)])
    l[n(25)] = max(ZERO, l[n(19)] - l[n(23)])
    l[n(29)] = l[n(26)] + l[n(27)] + l[n(28)]
    if l[n(29)] > l[n(25)]:
        raise refuse('State OR Form40Np', 'see message', f"{prefix} line {n(29)} cannot be more than the line {n(25)} refund.", f"{prefix} line {n(29)} cannot be more than the line {n(25)} refund.")
    l[n(30)] = l[n(25)] - l[n(29)]


def _bottom(first):
    words = {0: "installment interest", 1: "recaptures asc np f5", 5: "standard credits asc np g16", 8: "carryforward credits asc np h9", 10: "kicker",
             11: "oregon withholding", 12: "prior year refund applied", 13: "estimated payments", 14: "pass through payments or 19",
             17: "refundable credits asc np i7", 21: "penalty and interest", 22: "underpayment interest or 10", 26: "applied to 2026 estimated tax",
             27: "donations", 28: "529 deposits"}
    return "; ".join(f"{first + k} {w}" for k, w in words.items())


@sheet("OR", "Oregon Form OR-40-N", _TOP + "; 43 modifications not prorated asc np e7; " + _bottom(47), signed=_SIGNED, **_EXTRA)
def compute_or40n(l, filing_status, **x):
    require_state_package("OR")
    p = "Oregon Form OR-40-N"
    share, entered = _top(l, p, filing_status, x)
    l["36"] = l["34s"]
    l["42"] = whole((l["39"] + l["40"] + l["41"]) * share)
    l["44"] = l["42"] + l["43"]
    l["45"] = max(ZERO, l["36"] - l["44"])
    l["46"] = _tax(filing_status, x, l["45"], entered)
    l["51"] = _credits(l, p, filing_status, x, share, l["34f"] - l["40"] - l["41"] - l["43"], "62", "63")
    _settle(l, p, 47)


@sheet("OR", "Oregon Form OR-40-P", _TOP + "; " + _bottom(46), signed=_SIGNED, **_EXTRA)
def compute_or40p(l, filing_status, **x):
    require_state_package("OR")
    p = "Oregon Form OR-40-P"
    share, entered = _top(l, p, filing_status, x)
    l["36"] = l["34f"]
    l["42"] = l["39"] + l["40"] + l["41"]
    l["43"] = max(ZERO, l["36"] - l["42"])
    l["44"] = _tax(filing_status, x, l["43"], entered)
    prorated = x["alternative_method"] in ("farm income averaging", "reduced pass-through rate")
    l["45"] = l["44"] if prorated else whole(l["44"] * share)
    l["50"] = _credits(l, p, filing_status, x, share, l["34f"] - l["40"] - l["41"], "61", "62")
    _settle(l, p, 46)
