"""2013 Form 1040 core, hand-checked against the 2013 forms and i1040gi--2013.pdf (Tax Rate Schedules,
Tax Computation Worksheet, Deduction for Exemptions Worksheet). Lines 46-76 differ from 2014-2017."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2013

Y = 2013


class Values2013(unittest.TestCase):
    def test_table(self):
        rows = table_2013.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2013.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))

    def test_values(self):
        self.assertEqual(e.tax(Y, "single", "80000"), D("15935.00"))      # 4,991.25 + 25% x 43,775
        self.assertEqual(e.tax(Y, "single", "200000"), D("50130.75"))     # 66,000 - 15,869.25
        self.assertEqual(e.standard_deduction(Y, "hoh"), D("8950.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="500"), D("1000.00"))
        # 50,000 over 250,000: 20 steps, 40% of 7,800 = 3,120.
        self.assertEqual(e.exemption_deduction(Y, "single", "300000", 2), D("4680.00"))
        self.assertEqual(e.schedule_se(Y, line_2="40400", line_8a="110000")["10"], D("458.80"))  # 3,700 x 12.4%


class Return2013(unittest.TestCase):
    def test_full_chain(self):
        c = e.schedule_c(Y, {"1": "40400"})
        se = e.schedule_se(Y, line_2=c["31"])
        r = e.form1040(Y, "single", lines={"7": "50000", "8a": "100", "62": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        lines = r["lines"]
        # AGI 87,645.83 less 6,100 and 3,900 = 77,645.83; row 77,600-77,650 (midpoint 77,625):
        # 4,991.25 + 25% x 41,375 = 15,335; line 56 self-employment tax 5,708.34.
        self.assertEqual((lines["43"], lines["44"], lines["56"], lines["61"], lines["76"]),
                         (D("77645.83"), D("15335.00"), D("5708.34"), D("21043.34"), D("13043.34")))
        with self.assertRaises(e.PriorYearError):
            e.form1040(Y, "single", lines={"46": "1"}, exemptions=1)


if __name__ == "__main__":
    unittest.main()
