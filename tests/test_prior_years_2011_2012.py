"""2011 and 2012 Form 1040 core, hand-checked against each year's own forms and i1040gi (Tax Rate Schedules,
Tax Computation Worksheet). Differences from 2013: no exemption phase-out, no 20% capital gain rate, the
10.4% self-employment social security rate with the 59.6% line 13 deduction, and (2011) Schedule C lines 1a-1d."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2011, table_2012


class Values(unittest.TestCase):
    def test_tables(self):
        for table in (table_2011, table_2012):
            with self.subTest(table=table.__name__):
                rows = table.TABLE
                self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                                 table.TABLE_SHA256)
                self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))

    def test_2012_tax_and_capital_gain_worksheet(self):
        self.assertEqual(e.tax(2012, "single", "80000"), D("16036.00"))     # 4,867.50 + 25% x 44,675 = 16,036.25
        self.assertEqual(e.tax(2012, "single", "400000"), D("116761.00"))   # 140,000 - 23,239
        # 60,000 with 10,000 qualified: 15% of 10,000 + table tax on 50,000 (8,536) = 10,036.
        self.assertEqual(e.qualified_dividends_tax(2012, "single", "60000", "10000", "0"), D("10036.00"))
        # No 20% rate in 2012: 500,000 of qualified dividends all at 15% (75,000) + 151,761 on 500,000.
        self.assertEqual(e.qualified_dividends_tax(2012, "single", "1000000", "500000", "0"), D("226761.00"))

    def test_2012_exemptions_have_no_phase_out(self):
        self.assertEqual(e.exemption_deduction(2012, "single", "1000000", 2), D("7600.00"))
        self.assertEqual(e.standard_deduction(2012, "hoh"), D("8700.00"))
        self.assertEqual(e.standard_deduction(2012, "single", dependent=True, earned_income="500"), D("950.00"))

    def test_2012_schedule_se_payroll_tax_cut(self):
        # 37,309.40 x 10.4% = 3,880.18 and x 2.9% = 1,081.97; line 13 = 59.6% x 3,880.18 + 50% x 1,081.97.
        se = e.schedule_se(2012, line_2="40400")
        self.assertEqual((se["10"], se["11"], se["12"], se["13"]),
                         (D("3880.18"), D("1081.97"), D("4962.15"), D("2853.57")))

    def test_2011(self):
        self.assertEqual(e.tax(2011, "single", "80000"), D("16131.00"))     # 4,750 + 25% x 45,525 = 16,131.25
        self.assertEqual(e.exemption_deduction(2011, "mfj", "500000", 4), D("14800.00"))
        c = e.schedule_c(2011, {"1b": "40000", "1c": "400"})
        self.assertEqual((c["1d"], c["31"]), (D("40400.00"), D("40400.00")))
        with self.assertRaises(e.PriorYearError):
            e.schedule_c(2011, {"1": "1"})


class Return2012(unittest.TestCase):
    def test_full_chain(self):
        c = e.schedule_c(2012, {"1": "40400"})
        se = e.schedule_se(2012, line_2=c["31"])
        r = e.form1040(2012, "single", lines={"7": "50000", "8a": "100", "62": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        lines = r["lines"]
        # AGI 90,500 - 2,853.57 = 87,646.43; less 5,950 and 3,800 = 77,896.43; row 77,850-77,900 (midpoint
        # 77,875): 4,867.50 + 25% x 42,525 = 15,498.75 -> 15,499; plus 4,962.15 SE tax = 20,461.15.
        self.assertEqual((lines["37"], lines["43"], lines["44"], lines["61"], lines["76"]),
                         (D("87646.43"), D("77896.43"), D("15499.00"), D("20461.15"), D("12461.15")))


if __name__ == "__main__":
    unittest.main()
