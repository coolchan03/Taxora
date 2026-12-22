"""2019 Form 1040 core, hand-checked against the 2019 forms and i1040gi--2019.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2019

Y = 2019


class Year2019(unittest.TestCase):
    def test_table(self):
        rows = table_2019.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2019.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # 99,975: single x 24% - 5,825.50 = 18,168.50 -> 18,169; joint x 22% - 8,283 = 13,711.50 -> 13,712.
        self.assertEqual(rows[-1][2:4], (18169, 13712))

    def test_tax_and_deduction(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("45316.50"))  # 64,000 - 18,683.50
        self.assertEqual(e.standard_deduction(Y, "mfj"), D("24400.00"))
        self.assertEqual(e.standard_deduction(Y, "single", boxes=1), D("13850.00"))

    def test_schedules_and_return(self):
        # 150,000 x .9235 = 138,525; over the 132,900 base: 16,479.60 + 4,017.23 = 20,496.83.
        self.assertEqual(e.schedule_se(Y, line_2="150000")["12"], D("20496.83"))
        lines = e.form1040(Y, "single", lines={"1": "50000", "13a": "0", "17": "7000"},
                           schedules={1: {"19": "1000"}, 2: {"1": "100", "4": "50"}, 3: {"1": "40", "8": "25"}})["lines"]
        # 49,000 - 12,200 = 36,800.
        t_ = e.tax(Y, "single", "36800")
        self.assertEqual((lines["8b"], lines["11b"], lines["12a"]), (D("49000.00"), D("36800.00"), t_))
        self.assertEqual((lines["14"], lines["16"], lines["19"]), (t_ + 60, t_ + 110, D("7025.00")))


if __name__ == "__main__":
    unittest.main()
