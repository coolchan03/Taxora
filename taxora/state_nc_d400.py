"""North Carolina 2025 Form D-400 (full-year resident): lines 6-19.

Sources (pinned in data/nc-2025-sources-sha256.json): 2025 D-400 instruction booklet and the printed 2025 D-400.
  Line 8 = 6 + 7. Line 12a = lines 9 + 10b + 11; line 12b = line 8 - line 12a. Line 14 = line 12b (full-year resident).
  Line 15 = line 14 x 4.25% (0.0425), zero if line 14 is zero or less. Line 17 = line 15 - line 16; line 19 = line 17 + line 18.
  NC standard deduction: Single 12,750; MFJ/QSS 25,500; MFS 12,750 (0 if the spouse itemizes); HOH 19,125; no extra amount for age or blindness;
  zero if not eligible for the federal standard deduction. A filer who takes the standard deduction does not complete Schedule A.
  Child deduction (line 10b) per qualifying child by federal AGI and filing status, from the Child Deduction Table.
  Amounts are rounded to the nearest whole dollar (50 cents rounds up).
Refused (ValueError): part-year and nonresident filers (Schedule PN taxable percentage), a missing filing status, an unknown filing status, negative inputs
where the form requires non-negative, credits above tax, an unreviewed input.
Entered, not computed: Schedule S additions (line 7) and deductions (line 9), Schedule A itemized deductions, credits (Form D-400TC), withholding and payments.
Not built: Schedules S, A, PN, AM, the D-400TC credits, part-year/nonresident returns, penalties and interest.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
RATE = Decimal("0.0425")
STANDARD = {"single": Decimal("12750"), "mfj": Decimal("25500"), "qss": Decimal("25500"), "hoh": Decimal("19125"), "mfs": Decimal("12750")}
# (upper AGI bound inclusive, per-child amount); "Over X - Up to Y" => X < AGI <= Y.
CHILD = {
    "mfj": ((40000, 3000), (60000, 2500), (80000, 2000), (100000, 1500), (120000, 1000), (140000, 500)),
    "hoh": ((30000, 3000), (45000, 2500), (60000, 2000), (75000, 1500), (90000, 1000), (105000, 500)),
    "single": ((20000, 3000), (30000, 2500), (40000, 2000), (50000, 1500), (60000, 1000), (70000, 500)),
}
CHILD["qss"] = CHILD["mfj"]
CHILD["mfs"] = CHILD["single"]


def _whole(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP).quantize(Decimal("0.00"))


def child_deduction_per_child(filing_status, federal_agi):
    agi = federal_agi if isinstance(federal_agi, Decimal) else money(federal_agi)
    for upper, amount in CHILD[filing_status]:
        if agi <= upper:
            return Decimal(amount)
    return Decimal("0")


def compute_d400(*, filing_status, federal_agi, additions="0", deductions="0", qualifying_children=0,
                 itemized_deductions=None, spouse_itemizes=False, eligible_for_federal_standard=True,
                 credits="0", consumer_use_tax="0", part_year_or_nonresident=False, reviewed=False):
    if not reviewed:
        raise ValueError("North Carolina D-400 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("North Carolina D-400 part-year and nonresident returns (Schedule PN) are not supported.")
    if filing_status not in STANDARD:
        raise ValueError("North Carolina D-400 filing status must be one of single, mfj, qss, hoh, mfs.")
    if isinstance(qualifying_children, bool) or not isinstance(qualifying_children, int) or qualifying_children < 0:
        raise ValueError("North Carolina D-400 qualifying children must be a non-negative whole number.")
    agi = money(federal_agi)
    adds, ded, cr, use = money(additions), money(deductions), money(credits), money(consumer_use_tax)
    if min(adds, ded, cr, use) < 0:
        raise ValueError("North Carolina D-400 additions, deductions, credits and use tax cannot be negative.")
    l8 = agi + adds
    l10b = Decimal(qualifying_children) * child_deduction_per_child(filing_status, agi)
    if itemized_deductions is None:
        if not eligible_for_federal_standard or (filing_status == "mfs" and spouse_itemizes):
            l11 = ZERO
        else:
            l11 = STANDARD[filing_status]
        method = "standard"
    else:
        l11 = money(itemized_deductions)
        if l11 < 0:
            raise ValueError("North Carolina D-400 itemized deductions cannot be negative.")
        method = "itemized"
    l12a = ded + l10b + l11
    l12b = l8 - l12a
    l14 = l12b
    l15 = _whole(max(ZERO, l14) * RATE)
    if cr > l15:
        raise ValueError("North Carolina D-400 credits cannot exceed line 15 tax.")
    l17 = l15 - cr
    l19 = l17 + _whole(use)
    return {"line8": _whole(l8), "line10b": _whole(l10b), "line11": _whole(l11), "line11_method": method,
            "line12a": _whole(l12a), "line12b": _whole(l12b), "line14": _whole(l14), "line15": l15,
            "line17": l17, "line19": l19}
