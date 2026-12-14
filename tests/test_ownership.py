from datetime import date
from decimal import Decimal

import pytest

from taxora.graph import ComputedNode, Graph, InputNode
from taxora.money import Money
from taxora.ownership import (
    Interest,
    K1Package,
    OwnershipError,
    allocate_by_segments,
    allocate_per_day,
    check_k1_totals,
    k1_inputs,
    ownership_by_day,
    split_cents,
)

Y0, Y1 = date(2023, 1, 1), date(2023, 12, 31)


def test_split_cents_sums_exactly():
    s = split_cents(Money("100.00"), {"A": Decimal(1), "B": Decimal(1), "C": Decimal(1)})
    assert Money.sum(s.values()) == Money("100.00")
    assert s == {"A": Money("33.34"), "B": Money("33.33"), "C": Money("33.33")}
    n = split_cents(Money("-100.00"), {"A": Decimal(1), "B": Decimal(2)})
    assert Money.sum(n.values()) == Money("-100.00")
    with pytest.raises(OwnershipError):
        split_cents(Money("1.005"), {"A": Decimal(1)})


def test_per_day_with_midyear_sale():
    # A owns 100% until June 30, then A and B 50/50 (synthetic).
    interests = [Interest("A", 100, Y0, date(2023, 6, 30)), Interest("A", 50, date(2023, 7, 1)),
                 Interest("B", 50, date(2023, 7, 1))]
    alloc, diags = allocate_per_day(Money("36500.00"), interests, Y0, Y1)
    assert diags == []
    # A: 181 days * 100 + 184 days * 50 = 27300 percent-days of 36500
    assert alloc == {"A": Money("27300.00"), "B": Money("9200.00")}


def test_gaps_detected():
    _, diags = ownership_by_day([Interest("A", 60, Y0)], Y0, Y1)
    assert diags[0].code == "OWNERSHIP_NOT_100"
    alloc, diags = allocate_per_day(Money(1), [Interest("A", 60, Y0)], Y0, Y1)
    assert alloc == {} and diags


def test_segments():
    interests = [Interest("A", 100, Y0, date(2023, 6, 30)), Interest("A", 50, date(2023, 7, 1)),
                 Interest("B", 50, date(2023, 7, 1))]
    alloc, diags = allocate_by_segments([(Y0, date(2023, 6, 30), Money("1000.00")),
                                         (date(2023, 7, 1), Y1, Money("-200.00"))], interests)
    assert diags == [] and alloc == {"A": Money("900.00"), "B": Money("-100.00")}
    _, diags = allocate_by_segments([(Y0, Y1, Money(10))], interests)
    assert diags[0].code == "SEGMENT_OWNERSHIP_CHANGES"


def k1s(version=1):
    return [K1Package("P/2023/US/1065/1", version, "A", None, {"ordinary": Money(600), "interest": Money(6)}),
            K1Package("P/2023/US/1065/1", version, "B", "CLIENTB", {"ordinary": Money(400), "interest": Money(4)})]


def test_k1_totals_and_staleness():
    totals = {"ordinary": Money(1000), "interest": Money(10)}
    assert check_k1_totals(totals, k1s(), current_version=1) == []
    bad = k1s()
    bad[0] = K1Package("P/2023/US/1065/1", 1, "A", None, {"ordinary": Money(601), "interest": Money(6), "x": Money(1)})
    codes = {d.code for d in check_k1_totals(totals, bad)}
    assert codes == {"K1_TOTAL_MISMATCH", "K1_UNKNOWN_ITEM"}
    old_fp = k1s()[1].fingerprint
    assert {d.code for d in check_k1_totals(totals, k1s(2), current_version=2, used={"B": old_fp})} == {"K1_STALE_IN_RECIPIENT"}
    assert {d.code for d in check_k1_totals(totals, k1s(1), current_version=2)} == {"K1_OLD_VERSION"}


def test_k1_inputs_flow_into_recipient_graph():
    pkg = k1s()[1]
    inputs = k1_inputs(pkg, {"ordinary": "k1.ordinary", "interest": "k1.interest"})
    g = Graph([InputNode("k1.ordinary"), InputNode("k1.interest"),
               ComputedNode("sum", ("k1.ordinary", "k1.interest"), lambda a, b: a + b, "synthetic")])
    ev = g.evaluate(inputs)
    assert ev["sum"] == Money(404)
    assert ev.trace("sum")["inputs"][0]["source"] == "linked_return:P/2023/US/1065/1@v1"
    with pytest.raises(OwnershipError):
        k1_inputs(pkg, {"ordinary": "k1.ordinary"})


def test_interest_validation():
    with pytest.raises(OwnershipError):
        Interest("A", 0, Y0)
    with pytest.raises(OwnershipError):
        Interest("A", 50, Y1, Y0)
