from datetime import date

from taxora.graph import Source
from taxora.money import Money
from taxora.rules import us_1065 as p

SRC = Source("preparer", "synthetic-partnership")
M = Money


def inputs(**kw):
    base = {k: M(0) for k in p.input_ids(2024)}
    base.update(
        p1_1a=M("500000"), p1_1b=M("5000"), p1_2=M("200000"), p1_7=M("1000"),
        p1_9=M("120000"), p1_10=M("60000"), p1_13=M("24000"), p1_14=M("6000"), p1_16a=M("10000"),
        p1_21=M("15000"), p1_30=M(0),
        k_4a=M("60000"), k_5=M("800"), k_6a=M("1200"), k_6b=M("1000"), k_13a=M("500"), k_18a=M("300"),
        k_19a=M("40000"),
        # books: net income per books 71,300 (= return 71,500 + tax-exempt 300 - extra book depreciation 500)
        m1_1=M("71300"), m1_3=M("60000"), m1_4a=M("500"), m1_6a=M("300"),
        m2_1=M("100000"), m2_3=M("71300"), m2_6a=M("40000"),
        l_1_boy=M("50000"), l_9a_boy=M("80000"), l_9b_boy=M("10000"), l_15_boy=M("20000"), l_21_boy=M("100000"),
        l_1_eoy=M("80800"), l_9a_eoy=M("80000"), l_9b_eoy=M("20500"), l_15_eoy=M("9000"), l_21_eoy=M("131300"),
    )
    base.update(kw)
    return {k: (v, SRC) for k, v in base.items()}


def test_page1_and_schedule_k():
    ev = p.build_graph(2024).evaluate(inputs())
    assert ev["p1_1c"] == M("495000") and ev["p1_3"] == M("295000") and ev["p1_8"] == M("296000")
    assert ev["p1_22"] == M("235000") and ev["p1_23"] == M("61000") and ev["k_1"] == M("61000")
    assert ev["k_4c"] == M("60000")
    # 61,000 + 60,000 + 800 + 1,200 - 500
    assert ev["anl_1"] == M("122500")


def test_m1_m2_l_tie_out():
    ev = p.build_graph(2024).evaluate(inputs(m1_1=M("62300")))
    # 62,300 + 60,000 GP + 500 book depreciation - 300 tax-exempt interest = 122,500
    assert ev["m1_9"] == M("122500")
    ev = p.build_graph(2024).evaluate(inputs(m1_1=M("62300"), m2_3=M("62300"), l_21_eoy=M("122300"),
                                             l_1_eoy=M("71800")))
    assert ev["m2_9"] == M("122300")
    assert ev["l_14_eoy"] == ev["l_22_eoy"] == M("131300")
    assert p.diagnostics(2024, ev) == []


def test_tie_out_failures_are_reported():
    ev = p.build_graph(2024).evaluate(inputs(k_6b=M("2000"), l_1_eoy=M("1")))
    codes = {d.code for d in p.diagnostics(2024, ev)}
    assert {"K_QUALIFIED_DIVIDENDS", "M1_MISMATCH", "L_OUT_OF_BALANCE"} <= codes
    assert "M1_MISMATCH" not in {d.code for d in p.diagnostics(2024, ev, lm_required=False)}


def test_schedule_b_q4_and_due_date():
    assert p.schedules_lm_required(2024, M("249999"), M("999999"), True, False) is False
    assert p.schedules_lm_required(2024, M("250000"), M("10"), True, False) is True
    assert p.schedules_lm_required(2024, M("1"), M("10"), False, False) is True
    assert p.due_date(2024, date(2024, 12, 31)) == date(2025, 3, 15)
    assert p.due_date(2024, date(2025, 10, 31)) == date(2026, 1, 15)
    assert p.coverage_entries()[0].level.name == "IN_DEVELOPMENT"
