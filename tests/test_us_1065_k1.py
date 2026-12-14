from datetime import date
from decimal import Decimal

import pytest

from taxora.graph import Source
from taxora.money import Money
from taxora.ownership import Interest
from taxora.rules import us_1065 as p
from taxora.rules.us_1065_k1 import K1Plan, SpecialAllocation, allocate

SRC = Source("preparer", "synthetic-partnership")
M = Money
Y0, Y1 = date(2024, 1, 1), date(2024, 12, 31)


def evaluate(**kw):
    base = {k: M(0) for k in p.input_ids(2024)}
    base.update(p1_1a=M("300000"), p1_10=M("50000"), k_4a=M("50000"), k_5=M("1001"), k_6a=M("900"),
                k_6b=M("600"), k_19a=M("30000"))
    base.update(kw)
    return p.build_graph(2024).evaluate({k: (v, SRC) for k, v in base.items()})


def plan(**kw):
    base = dict(return_id="R-1065", version=3, year_start=Y0, year_end=Y1,
                interests=[Interest("A", Decimal(60), Y0), Interest("B", Decimal(40), Y0)],
                specific={"k_4a": {"A": M("50000")}, "k_19a": {"A": M("18000"), "B": M("12000")}})
    base.update(kw)
    return K1Plan(**base)


def test_shares_specific_amounts_and_exact_totals():
    ev = evaluate()
    k1s, d = allocate(plan(), ev)
    assert d == []
    a, b = k1s["A"].items, k1s["B"].items
    assert a["k_1"] == M("150000") and b["k_1"] == M("100000")  # 250,000 ordinary income
    assert a["k_4a"] == M("50000") and "k_4a" not in b and a["k_4c"] == M("50000")
    assert a["k_5"] + b["k_5"] == M("1001")
    assert a["k_19a"] == M("18000") and b["k_19a"] == M("12000")
    assert k1s["A"].issuing_version == 3


def test_mid_year_entry_is_prorated_by_day():
    interests = [Interest("A", Decimal(100), Y0, date(2024, 6, 30)), Interest("A", Decimal(50), date(2024, 7, 1)),
                 Interest("B", Decimal(50), date(2024, 7, 1))]
    k1s, d = allocate(plan(interests=interests, specific={"k_4a": {"A": M("50000")},
                                                          "k_19a": {"A": M("30000")}}), evaluate())
    assert d == []
    # B holds 50% for 184 of 366 days
    assert k1s["B"].items["k_1"] == M("62841.53")
    assert k1s["A"].items["k_1"] + k1s["B"].items["k_1"] == M("250000")


def test_special_allocation_and_missing_specifics():
    sa = SpecialAllocation("k_5", {"A": Decimal(1), "B": Decimal(0) + Decimal("0.0000001")}, "Agreement §4.2 (synthetic)")
    k1s, d = allocate(plan(special=[sa]), evaluate())
    assert k1s["A"].items["k_5"] == M("1001")
    with pytest.raises(ValueError):
        SpecialAllocation("k_5", {"A": Decimal(1)}, " ")
    _, d = allocate(plan(specific={}), evaluate())
    assert {x.code for x in d} >= {"K1_SPECIFIC_NOT_ENTERED"}
    _, d = allocate(plan(specific={"k_4a": {"A": M("40000")}, "k_19a": {"A": M("30000")}}), evaluate())
    assert "K1_TOTAL_MISMATCH" in {x.code for x in d}
