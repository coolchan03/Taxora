"""2016 Form 1040 core, hand-checked against the 2016 forms and i1040gi--2016.pdf (Tax Rate Schedules,
Tax Computation Worksheet, Deduction for Exemptions Worksheet). Same line layout as 2017."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2016

Y = 2016


class Values2016(unittest.TestCase):
    def test_table_digest_and_rows(self):
        rows = table_2016.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2016.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # Midpoint 99,975: single 18,558.75 + 28% x 8,825 = 21,029.75; joint 10,367.50 + 25% x 24,675 = 16,536.25.
        self.assertEqual(rows[-1][2:4], (21030, 16536))

    def test_tax(self):
        self.assertEqual(e.tax(Y, "single", "80000"), D("15778.00"))      # 5,183.75 + 25% x 42,375 = 15,777.50
        self.assertEqual(e.tax(Y, "mfj", "200000"), D("42985.50"))        # 56,000 - 13,014.50
        self.assertEqual(e.tax(Y, "single", "450000"), D("134369.95"))    # 178,200 - 43,830.05

    def test_standard_deduction_and_exemptions(self):
        self.assertEqual(e.standard_deduction(Y, "hoh"), D("9300.00"))
        self.assertEqual(e.standard_deduction(Y, "mfj", boxes=2), D("15100.00"))    # chart: 15,100
        self.assertEqual(e.exemption_deduction(Y, "mfj", "311300", 3), D("12150.00"))
        # Single 300,000: 40,600 over, 16.24 steps rounded up to 17, 34% of 8,100 = 2,754.
        self.assertEqual(e.exemption_deduction(Y, "single", "300000", 2), D("5346.00"))

    def test_schedule_se_wage_base(self):
        self.assertEqual(e.schedule_se(Y, line_2="40400", line_8a="110000")["10"], D("1054.00"))  # 8,500 x 12.4%


class Return2016(unittest.TestCase):
    def test_full_chain(self):
        c = e.schedule_c(Y, {"1": "40400"})
        se = e.schedule_se(Y, line_2=c["31"])
        r = e.form1040(Y, "single", lines={"7": "50000", "8a": "100", "64": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        lines = r["lines"]
        # AGI 87,645.83 less 6,300 and 4,050 = 77,295.83; row 77,250-77,300 (midpoint 77,275):
        # 5,183.75 + 25% x 39,625 = 15,090.
        self.assertEqual((lines["43"], lines["44"], lines["63"], lines["78"]),
                         (D("77295.83"), D("15090.00"), D("20798.34"), D("12798.34")))


if __name__ == "__main__":
    unittest.main()
