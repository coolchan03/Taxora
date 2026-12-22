"""2018 Form 1040 core, hand-checked against the 2018 forms and i1040gi--2018.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2018

Y = 2018


class Year2018(unittest.TestCase):
    def test_table(self):
        rows = table_2018.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2018.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # 99,975: single x 24% - 5,710.50 = 18,283.50 -> 18,284; joint x 22% - 8,121 = 13,873.50 -> 13,874.
        self.assertEqual(rows[-1][2:4], (18284, 13874))

    def test_tax_and_deduction(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("45689.50"))  # 64,000 - 18,310.50
        self.assertEqual(e.tax(Y, "mfs", "400000"), D("117689.50"))    # 148,000 - 30,310.50
        self.assertEqual(e.standard_deduction(Y, "single"), D("12000.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="100"), D("1050.00"))

    def test_schedules_and_return(self):
        # 40,000 x .9235 = 36,940; x 15.3% short form = 5,651.82.
        se = e.schedule_se(Y, line_2="40000")
        self.assertEqual(se["12"], D("5651.82"))
        c = e.schedule_c(Y, {"1": "40000"})
        r = e.form1040(Y, "single", lines={"1": "50000", "9": "0", "16": "6000"}, schedule_c_results=[c],
                       schedule_se_results=[se])
        lines = r["lines"]
        # 6 = 90,000; 7 = 90,000 - 2,825.91 = 87,174.09; 10 = 75,174.09.
        self.assertEqual((lines["6"], lines["7"], lines["10"]), (D("90000.00"), D("87174.09"), D("75174.09")))
        self.assertEqual(lines["15"], e.tax(Y, "single", "75174.09") + D("5651.82"))
        self.assertEqual(r["schedules"][4]["64"], D("5651.82"))
        self.assertEqual(e.schedule(Y, 4, {"57": "1", "63": "9"})["64"], D("1.00"))


if __name__ == "__main__":
    unittest.main()
