import unittest
from decimal import Decimal as D

from taxora.form8962_ptc import applicable_figure, line5_percent, poverty_line, ptc, repayment_limit


def months(a, b, f):
    return [{"a": a, "b": b, "f": f} for _ in range(12)]


def run(**kw):
    base = dict(filing_status="single", mfs_exception=False, family_size=1, region="48", modified_agi="30120",
                dependents_modified_agi="0", calculation="monthly", months=months("500", "600", "400"), reviewed=True)
    base.update(kw)
    return ptc(**base)


class Form8962Tests(unittest.TestCase):
    def test_poverty_lines(self):
        self.assertEqual(poverty_line(1, "48"), D(15060))
        self.assertEqual(poverty_line(4, "48"), D(31200))
        self.assertEqual(poverty_line(9, "48"), D(52720 + 5380))
        self.assertEqual(poverty_line(2, "AK"), D(25540))
        self.assertEqual(poverty_line(3, "HI"), D(29690))

    def test_line5_floors_and_caps(self):
        self.assertEqual(line5_percent(D("15045.00"), D(15060)), 99)
        self.assertEqual(line5_percent(D("30120.00"), D(15060)), 200)
        self.assertEqual(line5_percent(D("60240.01"), D(15060)), 401)
        self.assertEqual(line5_percent(D("60240.00"), D(15060)), 400)

    def test_table2_boundaries(self):
        self.assertEqual(applicable_figure(149), D("0.0000"))
        self.assertEqual(applicable_figure(150), D("0.0000"))
        self.assertEqual(applicable_figure(151), D("0.0004"))
        self.assertEqual(applicable_figure(200), D("0.0200"))
        self.assertEqual(applicable_figure(400), D("0.0850"))
        self.assertEqual(applicable_figure(401), D("0.0850"))

    def test_repayment_limits(self):
        self.assertEqual(repayment_limit(199, True), D(375))
        self.assertEqual(repayment_limit(200, False), D(1950))
        self.assertEqual(repayment_limit(399, True), D(1625))
        self.assertIsNone(repayment_limit(400, True))

    def test_monthly_credit_less_than_advance_is_repaid_with_cap(self):
        # income 30,120 = 200% FPL -> 0.0200 -> 602.40 -> 602; month 50. PTC month = min(500, 600-50)=500; APTC 400 -> credit.
        r = run()
        self.assertEqual(r["line5"], 200)
        self.assertEqual(r["line8a"], D(602))
        self.assertEqual(r["line8b"], D(50))
        self.assertEqual(r["line24"], D("6000.00"))
        self.assertEqual(r["line25"], D("4800.00"))
        self.assertEqual(r["line26"], D("1200.00"))
        self.assertEqual(r["line29"], D("0.00"))

    def test_excess_advance_payment_limited_by_table5(self):
        r = run(months=months("500", "600", "700"))
        self.assertEqual(r["line24"], D("6000.00"))
        self.assertEqual(r["line27"], D("2400.00"))
        self.assertEqual(r["line28"], D(975))
        self.assertEqual(r["line29"], D(975))

    def test_above_400_percent_repays_everything(self):
        r = run(modified_agi="70000", months=months("500", "600", "300"))
        self.assertEqual(r["line5"], 401)
        self.assertEqual(r["line7"], D("0.0850"))
        self.assertEqual(r["line8a"], D(5950))
        self.assertIsNone(r["line28"])
        self.assertEqual(r["line29"], r["line27"])

    def test_below_100_percent_without_conditions_repays_advance(self):
        r = run(modified_agi="10000", months=months("500", "600", "300"))
        self.assertEqual(r["line5"], 66)
        self.assertEqual(r["line24"], D("0.00"))
        self.assertEqual(r["line28"], D(375))
        self.assertEqual(r["line29"], D(375))

    def test_annual_requires_flag(self):
        with self.assertRaises(ValueError):
            run(calculation="annual", annual={"a": "6000", "b": "7200", "f": "0"})
        r = run(calculation="annual", annual_allowed=True, annual={"a": "6000", "b": "7200", "f": "0"})
        self.assertEqual(r["rows"][0]["c"], D(602))
        self.assertEqual(r["line24"], D("6000.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_iv_allocation=True), dict(alternative_marriage=True),
                   dict(filing_status="mfs"), dict(not_lawfully_present_aptc=True), dict(modified_agi="-1"),
                   dict(family_size=0), dict(region="TX"), dict(months=months("1", "1", "1")[:11])):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
