"""2014 and 2015 Form 1040 core, hand-checked against each year's own forms and i1040gi (Tax Rate
Schedules, Tax Computation Worksheet, Deduction for Exemptions Worksheet). Same line layout as 2017."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2014, table_2015


class Values(unittest.TestCase):
    def test_tables(self):
        for table in (table_2014, table_2015):
            with self.subTest(table=table.__name__):
                rows = table.TABLE
                self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                                 table.TABLE_SHA256)
                self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))

    def test_2015(self):
        self.assertEqual(e.tax(2015, "single", "80000"), D("15800.00"))     # 5,156.25 + 25% x 42,575
        self.assertEqual(e.tax(2015, "single", "200000"), D("49606.25"))    # 66,000 - 16,393.75
        self.assertEqual(e.standard_deduction(2015, "hoh"), D("9250.00"))
        self.assertEqual(e.standard_deduction(2015, "single", dependent=True, earned_income="3000"), D("3350.00"))
        self.assertEqual(e.exemption_deduction(2015, "single", "258250", 1), D("4000.00"))
        # 41,750 over: 16.7 steps rounded up to 17, 34% of 8,000 = 2,720.
        self.assertEqual(e.exemption_deduction(2015, "single", "300000", 2), D("5280.00"))

    def test_2014(self):
        self.assertEqual(e.tax(2014, "single", "80000"), D("15863.00"))     # 5,081.25 + 25% x 43,125 = 15,862.50
        self.assertEqual(e.tax(2014, "single", "200000"), D("49858.25"))    # 66,000 - 16,141.75
        self.assertEqual(e.standard_deduction(2014, "single", dependent=True, earned_income="500"), D("1000.00"))
        # 45,800 over: 18.32 steps rounded up to 19, 38% of 7,900 = 3,002.
        self.assertEqual(e.exemption_deduction(2014, "single", "300000", 2), D("4898.00"))
        self.assertEqual(e.schedule_se(2014, line_2="40400", line_8a="110000")["10"], D("868.00"))  # 7,000 x 12.4%

    def test_2015_full_chain(self):
        c = e.schedule_c(2015, {"1": "40400"})
        se = e.schedule_se(2015, line_2=c["31"])
        r = e.form1040(2015, "single", lines={"7": "50000", "8a": "100", "64": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        # AGI 87,645.83 less 6,300 and 4,000 = 77,345.83; row 77,300-77,350 (midpoint 77,325):
        # 5,156.25 + 25% x 39,875 = 15,125.
        self.assertEqual((r["lines"]["43"], r["lines"]["44"], r["lines"]["78"]),
                         (D("77345.83"), D("15125.00"), D("12833.34")))


if __name__ == "__main__":
    unittest.main()
