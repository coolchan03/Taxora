from pathlib import Path

import pytest

from taxora.integrations.aera import TaxAdjustment, book_balances, parse_export
from taxora.mapping import MappingError, MappingRule, MappingTable, TaxLine, map_balances, reconcile_book_to_tax
from taxora.money import Money

# Synthetic line codes; real codes come from year packages.
LINES = [TaxLine("BS.cash", "Cash", "balance"), TaxLine("BS.capital", "Capital", "balance"),
         TaxLine("IS.sales", "Gross receipts", "income"), TaxLine("IS.other_ded", "Other deductions", "income"),
         TaxLine("IS.meals", "Meals", "income")]
TABLE = MappingTable([MappingRule("BS.cash", account_id="1000"), MappingRule("BS.capital", account_prefix="3"),
                      MappingRule("IS.sales", account_id="4000"), MappingRule("IS.other_ded", account_prefix="6"),
                      MappingRule("IS.meals", split_id="6000-M")])


def books():
    return book_balances(parse_export((Path(__file__).parent / "fixtures" / "aera_sample.json").read_bytes()))


def test_resolution_order():
    assert TABLE.resolve("6000", "6000-M") == "IS.meals"
    assert TABLE.resolve("6000") == "IS.other_ded"
    assert TABLE.resolve("3100") == "BS.capital"
    t = MappingTable([MappingRule("IS.other_ded", account_prefix="6"), MappingRule("IS.meals", account_prefix="61")])
    assert t.resolve("6150") == "IS.meals"
    assert TABLE.resolve("9999") is None
    with pytest.raises(MappingError):
        MappingRule("x", account_id="1", split_id="2")
    with pytest.raises(MappingError):
        MappingTable([MappingRule("a", account_id="1"), MappingRule("b", account_id="1")])
    assert MappingTable.from_json(TABLE.to_json()).to_json() == TABLE.to_json()


def test_map_balances_totals_and_traces():
    b = books()
    mapped, diags = map_balances(b, TABLE, LINES)
    assert diags == []
    assert mapped["IS.sales"].amount == Money("-100000.00")
    assert mapped["IS.other_ded"].amount == Money("90500.00")
    assert mapped["BS.cash"].sources == [("1000", None, Money("49500.00"))]
    assert Money.sum(m.amount for m in mapped.values()) == Money(0)


def test_splits_mapped_individually():
    b = books()
    mapped, diags = map_balances(b, TABLE, LINES, splits={"6000": {"6000-M": Money("500.00"), "6000-X": Money("90000.00")}})
    assert diags == []
    assert mapped["IS.meals"].amount == Money("500.00")
    _, diags = map_balances(b, TABLE, LINES, splits={"6000": {"6000-M": Money(1)}})
    assert {d.code for d in diags} == {"MAP_SPLITS"}


def test_unmapped_and_unknown_lines():
    b = dict(books())
    b["9000"] = Money(10)
    b["8000"] = Money(-10)
    t = MappingTable(TABLE.rules + [MappingRule("NOPE", account_id="8000")])
    _, diags = map_balances(b, t, LINES)
    assert {d.code for d in diags} == {"MAP_UNMAPPED", "MAP_UNKNOWN_LINE"}


def test_reconciliation_walks_to_tax_income():
    b = books()
    adjs = [TaxAdjustment("T1", "6000", Money("-250.00"), "permanent", "synthetic nondeductible portion"),
            TaxAdjustment("T2", "6000", Money("100.00"), "temporary", "synthetic timing difference"),
            TaxAdjustment("T3", "1000", Money("5.00"), "temporary", "synthetic balance sheet item")]
    rec, diags = reconcile_book_to_tax(b, adjs, TABLE, LINES)
    assert rec.book_income == Money("9500.00")
    assert rec.tax_income == Money("9650.00")
    assert [a.adjustment_id for a in rec.permanent] == ["T1"]
    assert {d.code for d in diags} == {"RECON_BALANCE_SHEET_ADJ"}
    assert rec.to_json()["tax_income"]["amount"] == "9650.00"
    assert b["6000"] == Money("90500.00")  # books untouched
