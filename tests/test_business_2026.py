"""Hand-checked 2026 business page 1 chains."""
from decimal import Decimal as D

import pytest

from taxora import business_2026 as b


def zero(keys, **kw):
    return dict(dict.fromkeys(keys, "0"), **{k[1:]: v for k, v in kw.items()})


def test_1065():
    r = b.form1065_page1(zero(b.F1065, l1a="1000", l1b="100", l2="200", l6="-50", l9="300", l16a="80",
                              l16b="30", l24="10", l30="25"), reviewed=True)["lines"]
    assert (r["3"], r["8"], r["22"], r["23"], r["32a"]) == (D("700"), D("650"), D("350"), D("300"), D("15"))
    with pytest.raises(ValueError, match="line 9 is missing"):
        b.form1065_page1({k: "0" for k in b.F1065 if k != "9"}, reviewed=True)


def test_1120s():
    r = b.form1120s_page1(zero(b.F1120S, l1a="5000", l7="1000", l23a="100", l24a="40", l25="5"),
                          reviewed=True)["lines"]
    assert (r["22"], r["23c"], r["26"], r["27"]) == (D("4000"), D("100"), D("65"), D("0"))


def test_1120h_rates_and_qualification():
    lines = zero(b.F1120H, l2="1100")
    assert b.form1120h(lines, timeshare=False, qualifies=True, reviewed=True)["lines"]["20"] == D("300.00")
    assert b.form1120h(lines, timeshare=True, qualifies=True, reviewed=True)["lines"]["20"] == D("320.00")
    with pytest.raises(ValueError, match="60%"):
        b.form1120h(lines, timeshare=False, qualifies=False, reviewed=True)
