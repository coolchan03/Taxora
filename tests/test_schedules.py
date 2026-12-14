from taxora.money import Money
from taxora.schedules import BalanceSheet, CapitalRollforward, check_balance_sheet, check_capital

M = Money


def bs(cash, debt, cap):
    return BalanceSheet({"cash": M(cash)}, {"loans": M(debt)}, {"capital": M(cap)})


def test_balance_sheet_balances_and_continues():
    assert check_balance_sheet(bs(100, 40, 60), bs(150, 40, 110), bs(100, 40, 60)) == []
    d = check_balance_sheet(bs(100, 40, 50), bs(150, 40, 110), bs(90, 40, 50))
    assert [x.code for x in d] == ["BS_OUT_OF_BALANCE", "BS_CONTINUITY"]


def test_capital_rollforward():
    roll = CapitalRollforward(M(60), {"income": M(80), "contributions": M(10)}, {"distributions": M(40)}, M(110))
    assert check_capital(roll, M(110), M(60)) == []
    bad = CapitalRollforward(M(60), {"income": M(80)}, {}, M(110))
    assert [x.code for x in check_capital(bad, M(100), M(55))] == ["CAPITAL_ROLL", "CAPITAL_VS_BS",
                                                                   "CAPITAL_CONTINUITY"]
