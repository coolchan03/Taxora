"""Form 8990 (2025) business interest limit joined to Form 1120-S page 1 line 13 (calculation only).

Sources: f8990--2025.pdf (Rev. 12-2025, sha256 60eb4a97...cef7eaf5) and i8990--122025.pdf
(sha256 001d2a9c...de19a2f3), figured by `taxora/business_interest_8990.form8990` with
entity_type "s_corporation" and `business_interest_8990_schedules.part3_s_corp`:
  - "The section 163(j) limitation is applied at the S corporation level. Disallowed business
    interest expense is carried over by the S corporation" (i8990, S corporation), so line 2
    takes the 2024 carryforward and line 31 is carried to 2026 by the corporation.
  - Line 6 tentative taxable income is "computed as though all of the business interest expense
    is otherwise allowable"; "For an S corporation, this will generally be the amount on Form
    1120-S, Schedule K, line 18, Income/loss reconciliation" (i8990, line 6). Page 1 is figured
    with all of this year's business interest on line 13; Schedule K line 18 then differs from the
    final one only through line 1 (page 1 line 22), so line 6 = final Schedule K line 18 - final
    line 22 + that page's line 22.
  - Line 8 adds back the business interest in line 6, line 18 takes off business interest
    income, and line 11 (depreciation, amortization or depletion of a trade or business, added
    back again for 2025) defaults to page 1 lines 14 and 15; enter it when amortization sits in
    line 20 or a section 179 deduction (Schedule K line 11) should count.
  - Part III lines 38-42 give the excess taxable income and excess business interest income,
    "allocated to the shareholders' pro rata" (i8990 Part III) and reported in Schedule K-1
    box 17 codes AA and AB (2025 i1120s, page 47).
Interest of an excepted trade or business isn't business interest: give it as
excepted_interest_expense and it goes on line 13 without limit.
Refused: lines 9 (an S corporation has no NOL deduction), 10 (no section 199A deduction at the
corporation), 12, 14, 15 and 19 (pass-through items: not built for Form 1120-S), and lines 8 and
18, which come from the inputs below.
"""
from decimal import Decimal

from taxora.business_interest_8990 import form8990
from taxora.business_interest_8990_schedules import part3_s_corp
from taxora.money import money

ZERO = Decimal("0.00")
KEYS = {"current_business_interest", "floor_plan_interest", "carryforward_from_2024",
        "business_interest_income", "excepted_interest_expense", "avg_gross_receipts",
        "tax_shelter", "adjustments"}
AUTO = {"8": "business interest in line 6", "18": "business interest income"}
REFUSED = {"9": "an S corporation has no net operating loss deduction",
           "10": "the section 199A deduction is taken by shareholders, not the corporation",
           "12": "pass-through loss items aren't built for Form 1120-S",
           "14": "partner excess taxable income isn't built for Form 1120-S",
           "15": "S corporation shareholder excess taxable income isn't built for Form 1120-S",
           "19": "pass-through income items aren't built for Form 1120-S"}


def _amount(raw, key):
    value = money(raw[key])
    if value < 0:
        raise ValueError(f"form_8990 {key} cannot be negative.")
    return value


def check(raw):
    """Validate the input and give the line 13 amount for the page figured with all interest."""
    if type(raw) is not dict or set(raw) != KEYS:
        raise ValueError(f"form_8990 needs exactly: {', '.join(sorted(KEYS))}.")
    if type(raw["adjustments"]) is not dict:
        raise ValueError("form_8990 adjustments must be an object keyed by Form 8990 line.")
    for line in raw["adjustments"]:
        if line in AUTO:
            raise ValueError(f"Form 8990 line {line} ({AUTO[line]}) is figured from the inputs; don't enter it.")
        if line in REFUSED:
            raise ValueError(f"Form 8990 line {line}: {REFUSED[line]}.")
    bie, fp, excepted = (_amount(raw, k) for k in
                         ("current_business_interest", "floor_plan_interest", "excepted_interest_expense"))
    _amount(raw, "carryforward_from_2024")
    _amount(raw, "business_interest_income")
    return bie + fp + excepted


def limit(raw, *, full_page, k18_final, line22_final, line11_default, tax_year=2025):
    """full_page: page 1 figured with all of this year's interest on line 13. k18_final and
    line22_final: final Schedule K line 18 and page 1 line 22 (the allocation's line 1).
    line11_default: page 1 lines 14 and 15, used for Form 8990 line 11 unless it's entered.
    Returns the Form 8990 detail with "line13", the amount page 1 line 13 must hold."""
    check(raw)
    bie = _amount(raw, "current_business_interest")
    fp = _amount(raw, "floor_plan_interest")
    cf = _amount(raw, "carryforward_from_2024")
    bii = _amount(raw, "business_interest_income")
    excepted = _amount(raw, "excepted_interest_expense")
    line6 = money(str(k18_final)) - money(str(line22_final)) + money(str(full_page["22"]))
    adj = dict(raw["adjustments"])
    adj["8"] = f"{bie + fp:.2f}"
    adj["18"] = f"{bii:.2f}"
    if "11" not in adj:
        # Line 11 is reserved on the 2024 form (Rev. December 2022), so it defaults to zero for 2024.
        adj["11"] = f"{money(str(line11_default)):.2f}" if tax_year == 2025 else "0.00"
    figured = form8990(current_bie=f"{bie:.2f}", carryforward=f"{cf:.2f}", taxable_income=f"{line6:.2f}",
                       avg_gross_receipts=raw["avg_gross_receipts"], bii=f"{bii:.2f}", floor_plan=f"{fp:.2f}",
                       adjustments=adj, tax_shelter=raw["tax_shelter"], tax_year=tax_year, entity_type="s_corporation")
    lines = figured["lines"]
    part3 = part3_s_corp(line1=lines["1"], line2=lines["2"], line3=lines["3"], line4=lines["4"],
                         line5=lines["5"], line22=lines["22"], line25=lines["25"], line26=lines["26"])
    allowed = money(figured["line30"])
    return dict(figured, part_iii=part3,
                line13=allowed + excepted, carryforward_to_2026=money(figured["line31"]),
                schedule_k_17={"AA": part3["41"], "AB": part3["42"]})
