"""Form 8990 (Limitation on Business Interest Expense), 2025, bounded core.

Sources: printed 2025 Form 8990 (`references/federal/irs/2025/f8990--2025.pdf`,
sha256 60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5) and the December 2025
Instructions for Form 8990 (`references/federal/irs/2025/i8990--122025.pdf`,
sha256 001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3): applicable percentage
30%; small business gross receipts test $31 million average over three prior years. Tax-shelter
and partnership-excess-interest conditions are explicit reviewed inputs. Lines 7-15 (additions)
and 17-20 (reductions) are explicit positive amounts. Pass-through schedule detail is computed
in the companion module; specialized CFC elections, allocations, and exceptional carryforward
adjustments remain outside this bounded review workpaper.

Tax year 2024 (``tax_year=2024``, added 2026-12-24) files Form 8990 (Rev. December 2022) with its
Rev. December 2022 instructions (irs-prior f8990--2022.pdf and i8990--2022.pdf, pinned in the niche
manifest as f8990--rev12-2022.pdf and i8990--rev12-2022.pdf): every line is the same except line 11,
"Reserved for future use" ("For tax years beginning after 2021, the computation for ATI is computed
with the deductions for depreciation, amortization, or depletion"), so line 11 must be zero; the
small business gross receipts test is $30 million for 2024 (2024 Instructions for Forms 1065 and
1120-S, "average annual gross receipts of $30 million or less for the 3 prior tax years").
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from taxora.money import money
from taxora.money import arithmetic_context
from taxora.source_registry import require_verified

SMALL_BUSINESS_LIMIT = Decimal("31000000")
SMALL_BUSINESS_LIMITS = {2024: Decimal("30000000"), 2025: SMALL_BUSINESS_LIMIT}
APPLICABLE_PERCENTAGE = Decimal("0.30")


class Form8990Error(ValueError):
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


ADDITION_LINES = ("7", "8", "9", "10", "11", "12", "13", "14", "15")
REDUCTION_LINES = ("17", "18", "19", "20")


def form8990(*, current_bie, carryforward, taxable_income, avg_gross_receipts, bii, floor_plan,
             adjustments, partner_excess_bie="0.00", tax_shelter,
             has_partner_excess_business_interest_expense=False, entity_type="nonpartnership",
             pass_through_bii="0.00", tax_year=2025) -> dict:
    if type(tax_year) is not int or tax_year not in SMALL_BUSINESS_LIMITS:
        raise Form8990Error("Form 8990 is built for tax years 2024 (Rev. December 2022) and 2025 (Rev. December 2025).")
    if type(adjustments) is not dict:
        raise Form8990Error("Form 8990 adjustments must be a line-keyed mapping.")
    if type(tax_shelter) is not bool:
        raise Form8990Error("Tax-shelter status must be an explicit reviewed boolean.")
    if type(has_partner_excess_business_interest_expense) is not bool:
        raise Form8990Error("Partnership excess-interest status must be an explicit reviewed boolean.")
    if type(entity_type) is not str or entity_type not in ("nonpartnership", "partnership", "s_corporation"):
        raise Form8990Error("entity_type must be nonpartnership, partnership or s_corporation.")
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    for k, v in adjustments.items():
        if k not in ADDITION_LINES and k not in REDUCTION_LINES:
            raise Form8990Error(f"Form 8990 line {k} is not an adjustment line.")
        if money(v) < 0:
            raise Form8990Error(f"Form 8990 line {k} must be entered as a positive amount.")
        if tax_year == 2024 and k == "11" and money(v) != 0:
            raise Form8990Error("Form 8990 (Rev. December 2022) line 11 is reserved for 2024: depreciation, "
                                "amortization and depletion aren't added back to adjusted taxable income.")
    bie = money(current_bie)
    cf = money(carryforward)
    partner_bie = money(partner_excess_bie)
    fp = money(floor_plan)
    avg = money(avg_gross_receipts)
    if min(bie, cf, partner_bie, fp, avg) < 0:
        raise Form8990Error("Interest amounts cannot be negative.")
    if entity_type == "partnership" and cf != 0:
        raise Form8990Error("Partnerships do not enter a prior-year carryforward on Form 8990 line 2.")
    if entity_type == "s_corporation" and partner_bie > 0:
        raise Form8990Error("Partnerships and S corporations cannot receive partnership excess business interest expense on line 3.")
    if partner_bie > 0 and not has_partner_excess_business_interest_expense:
        raise Form8990Error("Line 3 amount requires reviewed partnership excess-interest status.")
    line2 = cf if entity_type != "partnership" else Decimal("0.00")
    line5 = bie + line2 + partner_bie + fp
    line6 = money(taxable_income)                              # tentative taxable income
    line16 = sum((money(adjustments.get(k, "0")) for k in ADDITION_LINES), Decimal("0"))
    reduction_values = {k: money(adjustments.get(k, "0")) for k in REDUCTION_LINES}
    # The floor-plan financing interest expense deduction is included in ATI line 20 as well as line 28.
    reduction_values["20"] += fp
    line21 = sum(reduction_values.values(), Decimal("0"))
    line22 = line6 + line16 - line21                           # adjusted taxable income
    ati = max(Decimal("0"), line22)
    line22 = ati  # Form instructions: enter zero when ATI is zero or less (except CFC group members).
    with localcontext(arithmetic_context()):
        line26 = _q(ati * APPLICABLE_PERCENTAGE)
    line23 = money(bii)
    line24 = money(pass_through_bii)
    if min(line23, line24) < 0:
        raise Form8990Error("Business interest income cannot be negative.")
    line25 = line23 + line24
    line27 = line25
    line28 = fp
    line29 = line26 + line27 + line28
    small = (avg <= SMALL_BUSINESS_LIMITS[tax_year] and not tax_shelter
             and not has_partner_excess_business_interest_expense)
    if small:
        line30 = line5
    else:
        line30 = min(line5, line29)
    line31 = Decimal("0.00") if small else max(Decimal("0"), line5 - line29)
    f = lambda d: f"{d:.2f}"
    lines = {"1": bie, "2": line2, "3": partner_bie, "4": fp, "5": line5, "6": line6,
             "16": line16, "17": reduction_values.get("17", Decimal("0.00")),
             "18": reduction_values.get("18", Decimal("0.00")),
             "19": reduction_values.get("19", Decimal("0.00")), "20": reduction_values.get("20", Decimal("0.00")),
             "21": line21, "22": line22, "23": line23, "24": line24, "25": line25,
             "26": line26, "27": line27, "28": line28, "29": line29, "30": line30, "31": line31}
    for line in ADDITION_LINES:
        lines[line] = partner_bie if line == "3" else money(adjustments.get(line, "0"))
    return {"lines": {k: f(v) for k, v in lines.items()},
            "line1": f(bie), "line2": f(line2), "line3": f(partner_bie), "line4": f(fp),
            "line5": f(line5), "line6": f(line6), "line16": f(line16), "line21": f(line21),
            "line22": f(line22), "line23": f(line23), "line24": f(line24), "line25": f(line25),
            "line26": f(line26), "line27": f(line27), "line28": f(line28), "line29": f(line29),
            "line30": f(line30), "line31": f(line31), "small_business": small, "tax_year": tax_year,
            "revision": "Rev. December 2025" if tax_year == 2025 else "Rev. December 2022"}
