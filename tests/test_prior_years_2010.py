"""2010 Form 1040 core, hand-checked against the 2010 forms and i1040gi--2010.pdf (Tax Rate Schedules, Tax
Computation Worksheet, Standard Deduction Worksheet). Its own lines 46-76, no exemption phase-out, no 20%
capital gain rate, the 12.4% self-employment rate and Schedule C line 27 for other expenses."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2010

Y = 2010


class Values2010(unittest.TestCase):
    def test_table(self):
        rows = table_2010.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2010.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))

    def test_values(self):
        self.assertEqual(e.tax(Y, "single", "80000"), D("16188.00"))     # 4,681.25 + 25% x 46,025 = 16,187.50
        self.assertEqual(e.tax(Y, "single", "400000"), D("117643.75"))   # 140,000 - 22,356.25
        self.assertEqual(e.standard_deduction(Y, "mfj", boxes=2), D("13600.00"))   # 11,400 + 2 x 1,100
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="500"), D("950.00"))
        self.assertEqual(e.exemption_deduction(Y, "single", "900000", 1), D("3650.00"))
        se = e.schedule_se(Y, line_2="40400")
        self.assertEqual((se["12"], se["13"]), (D("5708.34"), D("2854.17")))

    def test_schedule_c_line_27(self):
        c = e.schedule_c(Y, {"1": "40400", "8": "100"}, other_expenses=[("Software", "500")])
        self.assertEqual((c["27"], c["28"], c["31"]), (D("500.00"), D("600.00"), D("39800.00")))
        self.assertNotIn("27a", c)


class Return2010(unittest.TestCase):
    def test_full_chain(self):
        c = e.schedule_c(Y, {"1": "40400"})
        se = e.schedule_se(Y, line_2=c["31"])
        r = e.form1040(Y, "single", lines={"7": "50000", "8a": "100", "61": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        lines = r["lines"]
        # AGI 87,645.83 less 5,700 and 3,650 = 78,295.83; row 78,250-78,300 (midpoint 78,275):
        # 4,681.25 + 25% x 44,275 = 15,750; plus 5,708.34 = 21,458.34.
        self.assertEqual((lines["43"], lines["44"], lines["60"], lines["76"]),
                         (D("78295.83"), D("15750.00"), D("21458.34"), D("13458.34")))


if __name__ == "__main__":
    unittest.main()
