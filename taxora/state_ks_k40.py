"""Kansas 2025 Form K-40 (resident, and part-year or nonresident with Schedule S Part B): lines 1-43.

Sources (pinned in data/ks-2025-sources-sha256.json): k-4025.pdf (K-40, 114225) and ip25.pdf (2025 booklet).
  3 = 1 + 2; 4 = standard deduction (booklet "Line 4" and its 65/blind worksheet) or itemized; 5 = $18,320 joint,
  $9,160 others, plus $2,320 for HOH, each dependent, child born in the year, stillbirth and disabled veteran;
  7 = 3 - 4 - 5, not below zero; 8 = tax table to $100,000 (tax at the middle of each $50 row; 5.2% to $23,000
  single/HOH/MFS or $46,000 joint, 5.58% above), worksheet above $100,000; 11 = 13% of federal Form 4972 tax;
  12 = 8 + 11, or 10 = 8 x line 9 percent for a part-year resident or nonresident; 14 = 50% of the federal Form 2441 credit; 16 = 12 - 13 - 14 - 15; 17/22 = EITC worksheet (17% of
  federal EITC, refundable part above line 16); 27 = 19..25 - 26; 28/33 = difference of 18 and 27; 32 = 28..31 plus
  35-42; 43 = 33 - 34..42. Whole dollars.
Refused: unreviewed input, a part-year or nonresident return without line B23 or with resident-only credits, unknown status (surviving spouse files as
HOH), a filer claimed as a dependent (no standard deduction rule in the booklet), negative amounts other than
lines 1 and 2, line 34 plus donations above line 33, interest or penalty with an overpayment.
Entered, not computed: line 2 (Schedule S), itemized deduction (Schedule A), 13, 15, 19-21, 23-26, 29-31, 35-42,
and valid-SSN eligibility for credits. Schedules S and A are in state_ks_schedules.py. Not built: K-210.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_P = "Kansas Form K-40"
STATUSES = ("single", "mfj", "mfs", "hoh")
_STANDARD = {"single": (3605, 4455, 5305), "mfj": (8240, 8940, 9640, 10340, 11040),
             "mfs": (4120, 4820, 5520, 6220, 6920), "hoh": (6180, 7030, 7880)}


def standard_deduction(*, filing_status, boxes=0):
    require_state_package("KS")
    status(_P, filing_status, STATUSES)
    chart = _STANDARD[filing_status]
    return Decimal(chart[count(_P, "age/blind boxes", boxes, len(chart) - 1)])


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("KS")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 7", taxable_income)
    top = Decimal(46000 if filing_status == "mfj" else 23000)

    def rate(x):
        return min(x, top) * Decimal("0.052") + max(ZERO, x - top) * Decimal("0.0558")

    if t > 100000:
        return whole(t * Decimal("0.0558") - (175 if filing_status == "mfj" else 87))
    if t <= 25:
        return ZERO
    if t <= 50:
        return Decimal(2)
    return whole(rate((int(t) - 1) // 50 * 50 + Decimal("25.5")))


def compute_k40(*, filing_status, federal_agi, modifications="0", itemized_deduction=None, boxes=0,
                claimed_as_dependent=False, dependents=0, born_this_year=0, stillbirths=0, disabled_veterans=0,
                federal_4972_tax="0", other_state_credit="0", federal_care_credit="0", other_credits="0",
                federal_eitc="0", withholding="0", estimated_payments="0", extension_payment="0",
                other_refundable="0", amended_paid="0", pte_credit="0", amended_overpayment="0", interest="0",
                penalty="0", estimated_tax_penalty="0", credit_forward="0", donations="0",
                part_year_or_nonresident=False, schedule_s_percentage_line_b23=None, reviewed=False):
    require_state_package("KS")
    share = None
    if part_year_or_nonresident:
        if schedule_s_percentage_line_b23 in (None, ""):
            raise refuse('State KS K40', 'n/a', f"{_P} part-year resident or nonresident returns need the percentage on Schedule S line B23.", f"{_P} part-year resident or nonresident returns need the percentage on Schedule S line B23.")
        share = Decimal(str(schedule_s_percentage_line_b23))
        if not 0 <= share <= 100:
            raise refuse('State KS K40', '9', f"{_P} line 9 must be from 0 to 100 percent.", f"{_P} line 9 must be from 0 to 100 percent.")
        if any(Decimal(str(v or 0)) for v in (federal_4972_tax, federal_care_credit, federal_eitc)):
            raise refuse('State KS K40', '11', f"{_P} lines 11, 14 and 17 (lump sum tax, child care and earned income credits) are for residents only.", f"{_P} lines 11, 14 and 17 (lump sum tax, child care and earned income credits) are for residents only.")
    elif schedule_s_percentage_line_b23 not in (None, ""):
        raise refuse('State KS K40', '9', f"{_P} line 9 is only for a part-year resident or nonresident.", f"{_P} line 9 is only for a part-year resident or nonresident.")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    if claimed_as_dependent:
        raise refuse('State KS K40', 'n/a', f"{_P} returns for a filer claimed as a dependent are not supported.", f"{_P} returns for a filer claimed as a dependent are not supported.")
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1": signed(federal_agi), "2": signed(modifications)}
    l["3"] = l["1"] + l["2"]
    standard = standard_deduction(filing_status=filing_status, boxes=boxes)
    l["4"] = standard if itemized_deduction is None else n("4", itemized_deduction)
    extra = count(_P, "dependents", dependents) + count(_P, "born this year", born_this_year, dependents) \
        + count(_P, "stillbirths", stillbirths) + count(_P, "disabled veterans", disabled_veterans) \
        + (1 if filing_status == "hoh" else 0)
    l["5"] = Decimal((18320 if filing_status == "mfj" else 9160) + 2320 * extra)
    l["6"] = l["4"] + l["5"]
    l["7"] = max(ZERO, l["3"] - l["6"])
    l["8"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["7"]))
    l["11"] = whole(n("11 federal tax", federal_4972_tax) * Decimal("0.13"))
    if share is None:
        l["12"] = l["8"] + l["11"]
    else:
        l["9"] = share
        l["10"] = l["12"] = whole(l["8"] * share / 100)
    l["13"], l["15"] = n("13", other_state_credit), n("15", other_credits)
    l["14"] = whole(n("14 federal credit", federal_care_credit) * Decimal("0.5"))
    l["16"] = max(ZERO, l["12"] - l["13"] - l["14"] - l["15"])
    eitc = whole(n("17 federal EITC", federal_eitc) * Decimal("0.17"))
    l["17"], l["22"] = min(eitc, l["16"]), max(ZERO, eitc - l["16"])
    l["18"] = l["16"] - l["17"]
    for line, value in (("19", withholding), ("20", estimated_payments), ("21", extension_payment),
                        ("23", other_refundable), ("24", amended_paid), ("25", pte_credit),
                        ("26", amended_overpayment), ("29", interest), ("30", penalty),
                        ("31", estimated_tax_penalty), ("34", credit_forward), ("35-42", donations)):
        l[line] = n(line, value)
    l["27"] = sum((l[str(i)] for i in range(19, 26)), ZERO) - l["26"]
    l["28"], l["33"] = max(ZERO, l["18"] - l["27"]), max(ZERO, l["27"] - l["18"])
    charges = l["29"] + l["30"] + l["31"]
    if l["33"] and charges:
        raise refuse('State KS K40', '29', f"{_P} lines 29-31 with an overpayment are not supported.", f"{_P} lines 29-31 with an overpayment are not supported.")
    if l["33"]:
        if l["34"] + l["35-42"] > l["33"]:
            raise refuse('State KS K40', '34', f"{_P} lines 34-42 cannot exceed the line 33 overpayment.", f"{_P} lines 34-42 cannot exceed the line 33 overpayment.")
        l["32"], l["43"] = ZERO, l["33"] - l["34"] - l["35-42"]
    else:
        if l["34"]:
            raise refuse('State KS K40', '34', f"{_P} line 34 needs an overpayment.", f"{_P} line 34 needs an overpayment.")
        l["32"], l["43"] = l["28"] + charges + l["35-42"], ZERO
    return l
