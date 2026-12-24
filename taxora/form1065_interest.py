"""Form 8990 (2025) business interest limit checked against the Form 1065 return (calculation only).

Sources: f8990--2025.pdf (Rev. 12-2025) and i8990 (pinned as f8990/i8990 in source_registry), figured by
`taxora/business_interest_8990.form8990` with entity_type "partnership" and
`business_interest_8990_part2.part2_partnership`, and the 2025 Instructions for Form 1065:
  - line 6: "For a partnership, this will generally be the amount on Form 1065, Analysis of Net Income
    (Loss), line 1, Net income (loss), less guaranteed payments, Schedule K, line 4c" (i8990, line 6),
    figured "as though all of the business interest expense is otherwise allowable". The disallowed part
    is excess business interest expense (EBIE), which the partnership reports on Schedule K line 13e with
    K-1 code K (2025 i1065, line 13e code K: "enter the amount from Form 8990, Part II, line 32"), so the
    Analysis line 1 already counts all of the business interest and line 6 is Analysis line 1 less line 4c;
  - a partnership has no carryforward on line 2 (the disallowed amount goes to the partners as EBIE);
  - page 1 line 15 holds the allowed business interest (line 30) plus interest of an excepted trade or
    business, which isn't business interest;
  - Part II line 36 (excess taxable income) is K-1 box 20 code AE and line 37 (excess business interest
    income) is box 20 code AF (2025 i1065, box 20 codes AE and AF).
The partners' shares of excess taxable income and excess business interest income are allocated under
Regulations section 1.163(j)-6(f); they are entered by partner here and must add up to the Form 8990 amounts
(the eleven-step allocation isn't built). EBIE is shared through coded_lines 13e code K by the allocation
fractions, as the return shares every coded line. Refused adjustments: lines 8 and 18 (figured from the
inputs), 9 and 10 (a partnership has no NOL or section 199A deduction), 12, 14, 15 and 19 (pass-through
items, not built here).
"""
from decimal import Decimal

from taxora.business_interest_8990 import form8990
from taxora.business_interest_8990_part2 import part2_partnership
from taxora.individual_payroll import guided
from taxora.money import money

ZERO = Decimal("0.00")
KEYS = {"current_business_interest", "floor_plan_interest", "business_interest_income", "excepted_interest_expense",
        "avg_gross_receipts", "tax_shelter", "adjustments", "partners"}
AUTO = {"8": "business interest in line 6", "18": "business interest income"}
REFUSED = {"9": "a partnership has no net operating loss deduction",
           "10": "the section 199A deduction is taken by partners, not the partnership",
           "12": "pass-through loss items aren't built for Form 1065",
           "14": "partner excess taxable income isn't built for Form 1065",
           "15": "S corporation shareholder excess taxable income isn't built for Form 1065",
           "19": "pass-through income items aren't built for Form 1065"}


def _fail(line, message, fix):
    raise guided("Form 8990", line, message, fix)


def _amount(value, label):
    try:
        v = money(str(value) if isinstance(value, Decimal) else value)
    except Exception:
        _fail(label, f"form_8990 {label} must be an amount.", f"Enter {label} as an amount.")
    if v < 0:
        _fail(label, f"form_8990 {label} can't be negative.", "Enter zero or more.")
    return v


def figure(raw, *, analysis_line1, k4c, page1_line15, k13e_code_k, partners, line11_default, tax_year=2025):
    """Returns the Form 8990 detail with each partner's box 13 code K and box 20 codes AE and AF."""
    if type(raw) is not dict or set(raw) != KEYS:
        _fail("inputs", "form_8990 needs exactly: " + ", ".join(sorted(KEYS)) + ".", "Give those keys.")
    if type(raw["adjustments"]) is not dict:
        _fail("adjustments", "form_8990 adjustments must be an object keyed by Form 8990 line.", "Key them by line.")
    for line in raw["adjustments"]:
        if line in AUTO:
            _fail(line, f"Form 8990 line {line} ({AUTO[line]}) is figured from the inputs; don't enter it.",
                  f"Remove line {line} from adjustments.")
        if line in REFUSED:
            _fail(line, f"Form 8990 line {line}: {REFUSED[line]}.", f"Remove line {line} from adjustments.")
    bie, fp, bii, excepted = (_amount(raw[k], k) for k in ("current_business_interest", "floor_plan_interest",
                                                            "business_interest_income", "excepted_interest_expense"))
    line6 = money(str(analysis_line1)) - money(str(k4c))
    adj = dict(raw["adjustments"])
    adj["8"] = f"{bie + fp:.2f}"
    adj["18"] = f"{bii:.2f}"
    if "11" not in adj:
        # Line 11 is reserved on the 2024 form (Rev. December 2022), so it defaults to zero for 2024.
        adj["11"] = f"{money(str(line11_default)):.2f}" if tax_year == 2025 else "0.00"
    try:
        figured = form8990(current_bie=f"{bie:.2f}", carryforward="0.00", taxable_income=f"{line6:.2f}",
                           avg_gross_receipts=raw["avg_gross_receipts"], bii=f"{bii:.2f}", floor_plan=f"{fp:.2f}",
                           adjustments=adj, tax_shelter=raw["tax_shelter"], tax_year=tax_year, entity_type="partnership")
    except ValueError as exc:
        _fail("Part I", f"Form 8990: {exc}", "Correct the form_8990 input named in the message.")
    lines = figured["lines"]
    part2 = part2_partnership(line1=lines["1"], line2=lines["2"], line3=lines["3"], line4=lines["4"],
                              line5=lines["5"], line22=lines["22"], line25=lines["25"], line26=lines["26"],
                              line31=figured["line31"])
    allowed = money(figured["line30"])
    if money(str(page1_line15)) != allowed + excepted:
        _fail("30", f"Page 1 line 15 ({page1_line15}) must be the allowed business interest ({allowed}) plus "
              f"excepted trade or business interest ({excepted}).", "Enter the limited interest on page 1 line 15.")
    ebie = part2["32"]
    if money(str(k13e_code_k)) != ebie:
        _fail("32", f"Schedule K line 13e code K ({k13e_code_k}) must be Form 8990 Part II line 32 EBIE ({ebie}).",
              "Give coded_lines 13e code K equal to line 32 (and include it in the allocation's line 13e).")
    given = raw["partners"]
    if type(given) is not dict or set(given) != set(partners):
        _fail("Part II", "form_8990 partners must list each partner with AE and AF.", "Give every partner.")
    totals = {"AE": part2["36"], "AF": part2["37"]}
    shares = {}
    for pid, row in given.items():
        if type(row) is not dict or set(row) != set(totals):
            _fail("Part II", f"Partner {pid} needs AE and AF.", "Give both amounts (zero when none).")
        shares[pid] = {code: _amount(row[code], f"partner {pid} {code}") for code in totals}
    for code, total in totals.items():
        if sum((s[code] for s in shares.values()), ZERO) != total:
            _fail("Part II", f"Partners' code {code} shares add up to "
                  f"{sum((s[code] for s in shares.values()), ZERO)}, not {total}.",
                  "Allocate the Form 8990 amount among the partners under Regulations 1.163(j)-6(f).")
    return dict(figured, part_ii=part2, page1_line15=allowed + excepted, k1_box20_163j=shares,
                schedule_k_13e_code_k=ebie, box20_totals=totals)
