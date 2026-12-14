from decimal import Decimal

import pytest

from taxora.apportionment import ApportionmentError, ApportionmentFormula, Factor, apportion
from taxora.mapping import MappedLine, TaxLine
from taxora.money import Money
from taxora.statements import StatementRequirement, build_statements

# Synthetic formulas: weights are example data, not any state's rule.
THREE = ApportionmentFormula("US-XX", 2024, {"property": Decimal(1), "payroll": Decimal(1), "sales": Decimal(2)},
                             "Synthetic test formula")


def f(i, e):
    return Factor(Money(i), Money(e))


def test_weighted_three_factor():
    frac, amt, d = apportion(THREE, {"property": f(25, 100), "payroll": f(50, 100), "sales": f(10, 100)},
                             Money("100000"))
    assert frac == Decimal("0.237500") and amt == Money("23750.00") and d == []


def test_zero_factor_excluded_or_stops():
    factors = {"property": f(0, 0), "payroll": f(1, 3), "sales": f(1, 3)}
    frac, _, d = apportion(THREE, factors)
    assert frac == Decimal("0.333333") and [x.code for x in d] == ["APPORTION_FACTOR_DROPPED"]
    strict = ApportionmentFormula("US-XX", 2024, {"sales": Decimal(1)}, "Synthetic", zero_everywhere="error")
    frac, amt, d = apportion(strict, {"sales": f(0, 0)}, Money(5))
    assert frac is None and amt is None and d[0].code == "APPORTION_ZERO_FACTOR"


def test_bad_inputs_never_become_zero():
    frac, _, d = apportion(THREE, {"property": f(1, 2), "sales": f(1, 2)})
    assert frac is None and d[0].code == "APPORTION_MISSING_FACTOR"
    frac, _, d = apportion(THREE, {"property": f(3, 2), "payroll": f(1, 2), "sales": f(1, 2)})
    assert frac is None and d[0].code == "APPORTION_EXCEEDS"
    with pytest.raises(ApportionmentError):
        ApportionmentFormula("US-XX", 2024, {"sales": Decimal(1)}, "")


def test_statements_list_sources_and_check_totals():
    line = TaxLine("X.20", "Other deductions", "income")
    mapped = {"X.20": MappedLine(line, Money("700"), [("6200", None, Money("500")), ("6300", "s1", Money("200"))]),
              "X.21": MappedLine(TaxLine("X.21", "Zero line", "income"), Money(0), [])}
    reqs = [StatementRequirement("X.20", "Other deductions", "Synthetic form instructions"),
            StatementRequirement("X.21", "Zero", "Synthetic")]
    stmts, d = build_statements(mapped, reqs, {"6200": "Insurance"})
    assert d == [] and len(stmts) == 1
    s = stmts[0]
    assert s.number == 1 and s.total == Money("700")
    assert [(r.description, r.amount) for r in s.rows] == [("Insurance", Money("500")), ("6300", Money("200"))]
    assert len(s.fingerprint()) == 64
    bad = {"X.20": MappedLine(line, Money("900"), [("6200", None, Money("500"))])}
    stmts, d = build_statements(bad, reqs[:1])
    assert stmts == [] and d[0].code == "STMT_TOTAL_MISMATCH"
