from datetime import date

from taxora.graph import MISSING, Source
from taxora.money import Money
from taxora.rules import us_1120h as h

SRC = Source("preparer", "synthetic-hoa")


def inputs(**kw):
    base = {k: Money(0) for k in h.INPUTS}
    base.update(association_type="condominium", itemB_exempt_function_income=Money("250000"),
                itemC_qualifying_expenditures=Money("190000"), itemD_total_expenditures=Money("200000"),
                line2_interest=Money("3000"), line3_rents=Money("4500"), line10_repairs=Money("1200"),
                line15_other_deductions=Money("300"), line23b_estimates=Money("1000"))
    base.update(kw)
    return {k: (v, SRC) for k, v in base.items()}


def test_synthetic_condominium_return():
    ev = h.build_graph(2024).evaluate(inputs())
    assert ev["line8_gross_income"] == Money("7500")
    assert ev["line16_total_deductions"] == Money("1500")
    assert ev["line19_taxable_income"] == Money("5900")
    assert ev["line20_tax"] == Money("1770.00")
    assert ev["line24_amount_owed"] == Money("770.00") and ev["line25_overpayment"] == Money(0)
    assert h.diagnostics(2024, ev) == []


def test_timeshare_rate_and_loss():
    ev = h.build_graph(2024).evaluate(inputs(association_type="timeshare"))
    assert ev["line20_tax"] == Money("1888.00")
    ev = h.build_graph(2024).evaluate(inputs(line9_salaries=Money("9000")))
    assert ev["line19_taxable_income"] == Money(0) and ev["line25_overpayment"] == Money("1000")
    assert [d.code for d in h.diagnostics(2024, ev)] == ["HOA_LOSS_NOT_CARRIED"]


def test_qualification_tests_block():
    ev = h.build_graph(2024).evaluate(inputs(itemB_exempt_function_income=Money("10000"),
                                             itemC_qualifying_expenditures=Money("100000")))
    codes = [d.code for d in h.diagnostics(2024, ev)]
    assert codes == ["HOA_60_PERCENT_TEST", "HOA_90_PERCENT_TEST"]
    ev = h.build_graph(2024).evaluate(inputs(itemD_total_expenditures=Money(0), association_type="club"))
    assert ev["line20_tax"] is MISSING
    assert {d.code for d in h.diagnostics(2024, ev)} == {"HOA_90_PERCENT_TEST", "HOA_TYPE"}


def test_due_dates_and_coverage():
    assert h.due_date(2024, date(2024, 12, 31)) == date(2025, 4, 15)
    assert h.due_date(2024, date(2025, 6, 30)) == date(2025, 9, 15)
    assert h.due_date(2024, date(2025, 3, 31)) == date(2025, 7, 15)
    assert [e.form for e in h.coverage_entries()] == ["1120-H"]
