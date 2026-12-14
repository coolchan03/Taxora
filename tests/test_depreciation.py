from datetime import date
from decimal import Decimal

import pytest

from taxora.depreciation import (BookMethod, Convention, DepreciableAsset, DepreciationError, TaxMethod,
                                 book_depreciation, check_asset, difference_adjustment, rate_schedule,
                                 schedule, tax_depreciation)
from taxora.money import Money


def as_pct(rates):
    return [f"{r * 100:.2f}" for r in rates]


# Published percentages, IRS Pub. 946 Appendix A (Tables A-1 and A-2/A-5).
@pytest.mark.parametrize("years,factor,conv,placed,expected", [
    (3, 2, Convention.HALF_YEAR, date(2020, 6, 1), ["33.33", "44.45", "14.81", "7.41"]),
    (5, 2, Convention.HALF_YEAR, date(2020, 6, 1), ["20.00", "32.00", "19.20", "11.52", "11.52", "5.76"]),
    (7, 2, Convention.HALF_YEAR, date(2020, 6, 1),
     ["14.29", "24.49", "17.49", "12.49", "8.93", "8.92", "8.93", "4.46"]),
    (5, 2, Convention.MID_QUARTER, date(2020, 2, 1), ["35.00", "26.00", "15.60", "11.01", "11.01", "1.38"]),
    (5, 2, Convention.MID_QUARTER, date(2020, 11, 1), ["5.00", "38.00", "22.80", "13.68", "10.94", "9.58"]),
    (15, "1.5", Convention.HALF_YEAR, date(2020, 6, 1),
     ["5.00", "9.50", "8.55", "7.70", "6.93", "6.23", "5.90", "5.90", "5.91", "5.90", "5.91", "5.90", "5.91",
      "5.90", "5.91", "2.95"]),
])
def test_rates_match_published_tables(years, factor, conv, placed, expected):
    rates = rate_schedule(years, factor, conv, placed)
    assert as_pct(rates) == expected
    assert sum(rates) == 1


def test_real_property_mid_month_uses_three_decimals():
    rates = rate_schedule("27.5", 1, Convention.MID_MONTH, date(2020, 1, 10), places=Decimal("0.00001"))
    assert [f"{r * 100:.3f}" for r in rates[:2]] == ["3.485", "3.636"]
    assert sum(rates) == 1 and len(rates) == 28  # January: years 1-28


def test_rates_reject_floats_and_bad_inputs():
    with pytest.raises(DepreciationError):
        rate_schedule(5.0, 2, Convention.HALF_YEAR, date(2020, 1, 1))
    with pytest.raises(DepreciationError):
        rate_schedule(5, Decimal("0.5"), Convention.HALF_YEAR, date(2020, 1, 1))


def asset(**kw):
    base = dict(asset_id="A1", description="Synthetic equipment", cost=Money("10000"),
                placed_in_service=date(2020, 6, 15),
                tax=TaxMethod(Decimal(5), Decimal(2), Convention.HALF_YEAR, "IRC §168(b)(1); Pub. 946 Table A-1"),
                book=BookMethod(60))
    base.update(kw)
    return DepreciableAsset(**base)


def test_tax_amounts_disposal_and_totals():
    a = asset()
    amounts = [tax_depreciation(a, y) for y in range(2020, 2026)]
    assert amounts == [Money(x) for x in ("2000", "3200", "1920", "1152", "1152", "576")]
    assert tax_depreciation(a, 2026) == Money(0)
    sold = asset(disposed=date(2022, 3, 1))
    assert tax_depreciation(sold, 2022) == Money("960")
    assert tax_depreciation(sold, 2023) == Money(0)
    same_year = asset(disposed=date(2020, 12, 1))
    assert tax_depreciation(same_year, 2020) == Money(0)


def test_business_use_and_section_179_inputs():
    a = asset(business_use_percent=Decimal(80),
              tax=TaxMethod(Decimal(5), Decimal(2), Convention.HALF_YEAR, "IRC §168", sec179=Money("3000")))
    assert a.tax_basis() == Money("5000")
    assert tax_depreciation(a, 2020) == Money("4000")  # 3000 + 20% of 5000
    total = sum((tax_depreciation(a, y) for y in range(2020, 2026)), Money(0))
    assert total == Money("8000")
    bad = asset(tax=TaxMethod(Decimal(5), Decimal(2), Convention.HALF_YEAR, "IRC §168", sec179=Money("20000")))
    assert [d.code for d in check_asset(bad)] == ["DEPR_BASIS_NEGATIVE"]
    assert tax_depreciation(bad, 2020) == Money(0)
    with pytest.raises(DepreciationError):
        TaxMethod(Decimal(5), Decimal(2), Convention.HALF_YEAR, " ")


def test_book_straight_line_by_month_and_difference():
    a = asset(cost=Money("10000"), book=BookMethod(36, Money("1000")))
    book = [book_depreciation(a, y) for y in range(2020, 2025)]
    assert book == [Money("1750"), Money("3000"), Money("3000"), Money("1250"), Money(0)]
    rows = schedule(a, 2020, 2025)
    assert rows[-1].book_accumulated == Money("9000") and rows[-1].tax_accumulated == Money("10000")
    adj = difference_adjustment(a, 2020, "6100")
    assert adj.amount == Money("250") and adj.kind == "temporary" and adj.account_id == "6100"
    listed = asset(listed_property=True, business_use_percent=Decimal(40))
    assert "DEPR_LISTED_LOW_USE" in [d.code for d in check_asset(listed)]
