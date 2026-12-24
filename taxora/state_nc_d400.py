"""North Carolina 2025 Form D-400 (resident, part-year resident and nonresident): lines 6-34, Schedule PN Part C.

Sources (pinned in data/nc-2025-sources-sha256.json): 2025 D-400 instruction booklet and the printed 2025 D-400.
  Line 8 = 6 + 7. Line 12a = lines 9 + 10b + 11; line 12b = line 8 - line 12a. Line 14 = line 12b, times line 13 for part-year residents and
  nonresidents. Line 13 (Schedule PN lines 21-24): Column B (North Carolina) / Column A (all sources) of line 16 + line 18
  - line 20, four places, not below zero, may exceed 1.0000. Other-state tax credit worksheet: line 2 / line 1 (four
  places) x line 15, limited to the net tax paid.
  Line 15 = line 14 x 4.25% (0.0425), zero if line 14 is zero or less. Line 17 = line 15 - line 16; line 19 = line 17 + line 18.
  NC standard deduction: Single 12,750; MFJ/QSS 25,500; MFS 12,750 (0 if the spouse itemizes); HOH 19,125; no extra amount for age or blindness;
  zero if not eligible for the federal standard deduction. A filer who takes the standard deduction does not complete Schedule A.
  Child deduction (line 10b) per qualifying child by federal AGI and filing status, from the Child Deduction Table.
  Amounts are rounded to the nearest whole dollar (50 cents rounds up).
Refused (ValueError): a part-year or nonresident flag without Schedule PN inputs, Column A of zero or less, a missing filing status, an unknown filing status, negative inputs
where the form requires non-negative, credits above tax, an unreviewed input.
Lines 20-34 (2025 D-400 instructions pp. 14-16): 20a NC withholding, 20b spouse withholding (joint only), 21a estimated tax,
21b paid with extension, 21c partnership payment, 21d S corporation payment, 22 additional payments (amended only),
23 = 20a + 20b + 21a + 21b + 21c + 21d + 22, 24 previous refunds (amended only), 25 = 23 - 24,
26a tax due = max(19 - 25, 0), 26b penalties, 26c interest, 26d = 26b + 26c, 26e underpayment interest,
27 = 26a + 26d + 26e, 28 overpayment = 25 - 19 - 26e when 25 > 19, 29 amount applied to 2026 estimated tax,
30 Nongame and Endangered Wildlife Fund, 31 Education Endowment Fund, 32 Breast and Cervical Cancer Control Program,
33 = 29 + 30 + 31 + 32, 34 refund = 28 - 33. Lines 29-32 cannot exceed the line 28 overpayment; a negative line 28
from line 26e is refused for review rather than treated as a refund or balance due.
Schedules S, A, PN (with PN-1) and D-400TC are computed when filled in (state_nc_schedules, state_nc_d400_schedule_a).
Entered, not computed: penalties and interest (line 26e underpayment interest is computed from Form D-422 when given as d422).
Not built: Schedule AM, NC-NOL, NC-Rehab, the late-filing and late-payment penalty and interest calculation.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_nc_schedules as sched
from taxora.entry_state_tables import call, record, tuples
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_nc_d400_schedule_a import schedule_a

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
    require_state_package("NC")
    agi = federal_agi if isinstance(federal_agi, Decimal) else money(federal_agi)
    for upper, amount in CHILD[filing_status]:
        if agi <= upper:
            return Decimal(amount)
    return Decimal("0")


def taxable_percentage(*, total_income_a, total_income_b, additions_a="0", additions_b="0", deductions_a="0",
                       deductions_b="0"):
    """Schedule PN lines 16-24: Column A is all sources, Column B is North Carolina."""
    require_state_package("NC")
    a = _whole(money(total_income_a)) + _whole(money(additions_a)) - _whole(money(deductions_a))
    b = _whole(money(total_income_b)) + _whole(money(additions_b)) - _whole(money(deductions_b))
    if a <= 0:
        raise ValueError("North Carolina Schedule PN line 23 must be more than zero.")
    return max(Decimal("0.0000"), (b / a).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def other_state_credit(*, total_income, other_state_income, nc_tax_line_15, net_tax_paid):
    require_state_package("NC")
    values = [money(v) for v in (total_income, other_state_income, nc_tax_line_15, net_tax_paid)]
    total, other, tax, paid = values
    if total <= 0 or min(values) < 0 or other > total:
        raise ValueError("North Carolina other-state credit needs 0 <= line 2 <= line 1, line 1 above zero and no "
                         "negative amounts.")
    ratio = (other / total).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return min(_whole(tax * ratio), _whole(paid))


def compute_d400(*, filing_status, federal_agi, additions="0", deductions="0", qualifying_children=0,
                 itemized_deductions=None, spouse_itemizes=False, eligible_for_federal_standard=True,
                 credits="0", consumer_use_tax="0", part_year_or_nonresident=False, reviewed=False,
                 nc_withholding="0", spouse_withholding="0", estimated_tax="0", paid_with_extension="0",
                 partnership_payment="0", scorp_payment="0", additional_payments="0", previous_refunds="0",
                 amended=False, penalties="0", interest="0", underpayment_interest="0",
                 apply_to_2026="0", nongame_contribution="0", education_contribution="0",
                 breast_cancer_contribution="0", schedule_pn=None, schedule_s=None, schedule_a_inputs=None,
                 pn_columns=None, credit_inputs=None, nonresident_all_year=False, d422=None):
    require_state_package("NC")
    if not reviewed:
        raise ValueError("North Carolina D-400 input must be reviewed.")
    nested, typed_twice = {}, "North Carolina D-400 {} cannot be both entered and computed from its schedule."
    if schedule_s is not None:
        if money(additions) or money(deductions):
            raise ValueError(typed_twice.format("lines 7 and 9"))
        nested["schedule_s"] = sched.schedule_s(amounts=schedule_s)
        additions, deductions = str(nested["schedule_s"]["16"]), str(nested["schedule_s"]["41"])
    if schedule_a_inputs is not None:
        if itemized_deductions is not None:
            raise ValueError(typed_twice.format("line 11"))
        nested["schedule_a"] = schedule_a(filing_status=filing_status, federal_agi=federal_agi, reviewed=True, **schedule_a_inputs)
        itemized_deductions = str(nested["schedule_a"]["line10"])
    if pn_columns is not None:
        if schedule_pn is not None:
            raise ValueError(typed_twice.format("line 13"))
        if schedule_s is None and (money(additions) or money(deductions)):
            raise ValueError("North Carolina Schedule PN by column needs Schedule S when lines 7 or 9 have an amount.")
        nested["schedule_pn"], nested["schedule_pn1"] = sched.schedule_pn(columns=pn_columns, schedule_s_lines=nested.get("schedule_s"))
    if part_year_or_nonresident and schedule_pn is None and pn_columns is None:
        raise ValueError("North Carolina D-400 part-year and nonresident returns need Schedule PN inputs (schedule_pn=).")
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
    l13 = None if schedule_pn is None else taxable_percentage(**schedule_pn)
    if pn_columns is not None:
        l13 = nested["schedule_pn"]["24"]
    l14 = l12b if l13 is None else _whole(l12b * l13)
    l15 = _whole(max(ZERO, l14) * RATE)
    if credit_inputs is not None:
        if cr:
            raise ValueError(typed_twice.format("line 16"))
        nested["d400tc"] = sched.d400tc(tax_line_15=l15, nonresident=nonresident_all_year, **credit_inputs)
        cr = nested["d400tc"]["20"]
    if cr > l15:
        raise ValueError("North Carolina D-400 credits cannot exceed line 15 tax.")
    l17 = l15 - cr
    l19 = l17 + _whole(use)
    names = ("nc_withholding", "spouse_withholding", "estimated_tax", "paid_with_extension", "partnership_payment",
             "scorp_payment", "additional_payments", "previous_refunds", "penalties", "interest", "underpayment_interest",
             "apply_to_2026", "nongame_contribution", "education_contribution", "breast_cancer_contribution")
    vals = {k: _whole(money(v)) for k, v in zip(names, (nc_withholding, spouse_withholding, estimated_tax,
            paid_with_extension, partnership_payment, scorp_payment, additional_payments, previous_refunds, penalties,
            interest, underpayment_interest, apply_to_2026, nongame_contribution, education_contribution,
            breast_cancer_contribution))}
    if min(vals.values()) < 0:
        raise ValueError("North Carolina D-400 payments, penalties, interest and contributions cannot be negative.")
    if type(amended) is not bool:
        raise ValueError("North Carolina D-400 amended flag must be true or false.")
    if vals["spouse_withholding"] and filing_status != "mfj":
        raise ValueError("North Carolina D-400 spouse withholding (line 20b) is allowed only on a joint return.")
    if not amended and (vals["additional_payments"] or vals["previous_refunds"]):
        raise ValueError("North Carolina D-400 lines 22 and 24 are for amended returns only.")
    l20a = vals["nc_withholding"]
    l20b = vals["spouse_withholding"]
    l21a, l21b = vals["estimated_tax"], vals["paid_with_extension"]
    l21c, l21d = vals["partnership_payment"], vals["scorp_payment"]
    l22 = vals["additional_payments"]
    l23 = l20a + l20b + l21a + l21b + l21c + l21d + l22
    l24 = vals["previous_refunds"]
    l25 = l23 - l24
    l26a = max(ZERO, l19 - l25)
    l26b, l26c = vals["penalties"], vals["interest"]
    l26d = l26b + l26c
    l26e = vals["underpayment_interest"]
    if d422 is not None:
        from taxora.state_nc_d422 import compute_d422
        given = {**d422}
        if set(given) & {"line1", "line2", "line5"}:
            raise ValueError("North Carolina D-422 takes lines 1, 2 and 5 from this D-400.")
        if l26e:
            raise ValueError(typed_twice.format("line 26e"))
        nested["d422"] = compute_d422(line1=l15, line2=_whole(cr), line5=l20a + l20b, **given)
        l26e = nested["d422"]["penalty"]
    l27 = l26a + l26d + l26e
    l28 = l25 - l19 - l26e if l25 > l19 else ZERO
    if l28 < 0:
        raise ValueError("North Carolina D-400 underpayment interest on line 26e exceeds the overpayment; review lines 26e and 28.")
    l29, l30 = vals["apply_to_2026"], vals["nongame_contribution"]
    l31, l32 = vals["education_contribution"], vals["breast_cancer_contribution"]
    l33 = l29 + l30 + l31 + l32
    if l33 > l28:
        raise ValueError("North Carolina D-400 lines 29 through 32 cannot exceed the line 28 overpayment.")
    l34 = l28 - l33
    return {**nested, "line6": _whole(agi), "line7": _whole(adds), "line8": _whole(l8), "line9": _whole(ded), "line10b": _whole(l10b), "line11": _whole(l11), "line11_method": method,
            "line12a": _whole(l12a), "line12b": _whole(l12b), "line13": l13, "line14": _whole(l14), "line15": l15,
            "line16": _whole(cr), "line17": l17, "line18": _whole(use), "line19": l19, "line20a": l20a, "line20b": l20b, "line21a": l21a,
            "line21b": l21b, "line21c": l21c, "line21d": l21d, "line22": l22, "line23": l23,
            "line24": l24, "line25": l25, "line26a": l26a, "line26b": l26b, "line26c": l26c,
            "line26d": l26d, "line26e": l26e, "line27": l27, "line28": l28, "line29": l29,
            "line30": l30, "line31": l31, "line32": l32, "line33": l33, "line34": l34}


_COLS4 = record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {
    "schedule_s": sched.SCHEDULE_S, "pn_columns": sched.SCHEDULE_PN, "credit_inputs": sched.D400TC,
    "schedule_a_inputs": call("taxora.state_nc_d400_schedule_a", "schedule_a", ("filing_status", "federal_agi")),
    "schedule_pn": call(__name__, "taxable_percentage"),
    "d422": record(
        ("prior_year_tax", "D-422 line 7: 2024 tax less credits (blank with no full-year 2024 return)"),
        ("farmer", "Farmer or commercial fisherman", "bool"),
        ("farmer_paid_by_march_1", "Farmer or fisherman who filed and paid in full by March 1, 2026", "bool"),
        ("no_2024_liability", "No 2024 individual income tax liability", "bool"),
        ("short_method", "Part II, short method", record(("estimated_payments", "Line 10: estimated tax paid"),
                                                         ("equal_payments", "The same amount paid on each due date", "bool"),
                                                         ("days_paid_early", "Days the line 12 amount was paid before 4/15/26", "count"))),
        ("regular_method", "Part III, regular method", record(
            ("estimated_payments", "Line 17: estimated tax paid for each period", _COLS4),
            ("withheld", "Line 17: tax actually withheld in each period", _COLS4),
            ("later_payments", "Payments after a due date", tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
            ("annualized_line16", "Line 16 from Form D-422A", _COLS4)))),
}
ENTRY_CAPTIONS = {
    "schedule_s": "Schedule S: additions and deductions (lines 7 and 9)", "pn_columns": "Schedule PN: income by column (line 13)",
    "credit_inputs": "Form D-400TC: tax credits (line 16)", "schedule_a_inputs": "Schedule A: itemized deductions (line 11)",
    "schedule_pn": "Schedule PN totals (when the schedule by column is not filled in)",
    "nonresident_all_year": "Nonresident for all of 2025",
}
