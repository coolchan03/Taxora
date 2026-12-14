from datetime import date

import pytest

from taxora.clients import new_client_id
from taxora.graph import MISSING
from taxora.money import Money
from taxora.rollover import (
    Asset,
    CarryItem,
    ClientYear,
    Dependent,
    Owner,
    RolloverError,
    check_continuity,
    copy_backward,
    roll_forward,
)
from taxora.years import YearError

CID = new_client_id()


def year2022():
    return ClientYear(
        CID, 2022, "Synthetic Partners LLC",
        owners=[Owner("O1", "A", "50", date(2018, 1, 1)), Owner("O2", "B", "50", date(2018, 1, 1), date(2022, 6, 30)),
                Owner("O3", "C", "50", date(2022, 7, 1))],
        assets=[Asset("A1", "synthetic truck", date(2020, 5, 1), cost=Money(30000)),
                Asset("A2", "sold", date(2019, 1, 1), disposed=date(2022, 3, 1))],
        carryforwards=[CarryItem("nol", "US", 2020, ending=Money("12000.00")),
                       CarryItem("charitable", "US", 2021, ending=Money(0)),
                       CarryItem("credit", "US-LA", 2021, key="synthetic-credit")],
        dependents=[Dependent("Synthetic Child", "child", "1234")],
    )


def codes(diags):
    return {d.code for d in diags}


def test_roll_forward_carries_ending_balances():
    nxt, diags = roll_forward(year2022())
    assert nxt.tax_year == 2023 and nxt.year_end == date(2023, 12, 31)
    assert [o.owner_id for o in nxt.owners] == ["O1", "O3"]
    assert [a.asset_id for a in nxt.assets] == ["A1"]
    nol = next(c for c in nxt.carryforwards if c.kind == "nol")
    assert nol.beginning == Money("12000.00") and nol.ending is MISSING
    assert nol.beginning_source.kind == "prior_year"
    assert not any(c.kind == "charitable" for c in nxt.carryforwards)  # used up
    credit = next(c for c in nxt.carryforwards if c.kind == "credit")
    assert credit.beginning is MISSING  # never assumed zero
    assert {"CARRY_MISSING", "ROLL_OWNER_ENDED", "ROLL_CONFIRM_DEPENDENTS"} <= codes(diags)


def test_roll_forward_respects_installed_years():
    y = year2022()
    with pytest.raises(YearError):
        roll_forward(y, latest_year=2022)


def test_fiscal_year_end_shifts():
    y = ClientYear(CID, 2022, "FY Co", year_end=date(2023, 6, 30))
    nxt, _ = roll_forward(y)
    assert nxt.year_end == date(2024, 6, 30)
    assert nxt.year_start == date(2023, 7, 1)


def test_copy_backward_copies_no_amounts():
    later = year2022()
    early, diags = copy_backward(later, 2019)
    assert early.tax_year == 2019
    assert early.carryforwards == [] and early.dependents == []
    assert [a.asset_id for a in early.assets] == ["A2"]
    assert all(a.cost is MISSING for a in early.assets)
    assert [o.owner_id for o in early.owners] == ["O1", "O2"]
    assert "RECONSTRUCT" in codes(diags)
    with pytest.raises(RolloverError):
        copy_backward(later, 2022)
    with pytest.raises(YearError):
        copy_backward(later, 2009)


def test_continuity_checks():
    prior = year2022()
    nxt, _ = roll_forward(prior)
    assert codes(check_continuity(prior, nxt)) == {"CARRY_UNVERIFIED"}
    # someone edits the beginning balance
    nxt.carryforwards = [c if c.kind != "nol" else CarryItem("nol", "US", 2020, beginning=Money("11000.00"))
                         for c in nxt.carryforwards]
    assert "CARRY_MISMATCH" in codes(check_continuity(prior, nxt))
    nxt.carryforwards = [c for c in nxt.carryforwards if c.kind != "nol"]
    assert "CARRY_DROPPED" in codes(check_continuity(prior, nxt))
    nxt.carryforwards.append(CarryItem("capital_loss", "US", 2019, beginning=Money(5)))
    assert "CARRY_UNEXPLAINED" in codes(check_continuity(prior, nxt))


def test_carry_item_validation():
    with pytest.raises(RolloverError):
        CarryItem("magic", "US", 2020)
    with pytest.raises(RolloverError):
        CarryItem("nol", "US", 2020, beginning="100")
