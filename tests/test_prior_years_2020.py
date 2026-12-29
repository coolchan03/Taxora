"""2020 Form 1040 core, hand-checked against the 2020 forms and i1040gi--2020.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2020

Y = 2020


class Year2020(unittest.TestCase):
    def test_table(self):
        rows = table_2020.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2020.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # 99,975: single x 24% - 5,920.50 = 18,073.50 -> 18,074; joint x 22% - 8,420 = 13,574.50 -> 13,575.
        self.assertEqual(rows[-1][2:4], (18074, 13575))

    def test_tax_and_deduction(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("45015.50"))  # 64,000 - 18,984.50
        self.assertEqual(e.standard_deduction(Y, "single"), D("12400.00"))
        self.assertEqual(e.standard_deduction(Y, "hoh", boxes=2), D("21950.00"))

    def test_schedules_and_return(self):
        # Wage base 137,700 less 130,000 leaves 7,700 x 12.4% = 954.80.
        self.assertEqual(e.schedule_se(Y, line_2="20000", line_8a="130000")["10"], D("954.80"))
        lines = e.form1040(Y, "single", lines={"1": "50000", "10b": "300"},
                           schedules={1: {"19": "1000"}})["lines"]
        # 50,000 - 1,300 = 48,700; - 12,400 = 36,300.
        self.assertEqual((lines["10c"], lines["15"]), (D("1300.00"), D("36300.00")))
        self.assertEqual(lines["16"], e.tax(Y, "single", "36300"))
        # Revised i1040gi--2020.pdf pages 6, 87-88: $5,000 unemployment is fully excluded
        # and reported as a negative amount on Schedule 1 line 8.
        unemployment = e.form1040(Y, "single", schedules={1: {"7": "5000"}})
        self.assertEqual(unemployment["schedules"][1]["8"], D("-5000.00"))
        self.assertEqual(unemployment["schedules"][1]["9"], D("0.00"))
        self.assertEqual(unemployment["lines"]["8"], D("0.00"))
        self.assertEqual(unemployment["unemployment_exclusion"]["excluded"], D("5000.00"))
        self.assertEqual(e.schedule(Y, 3, {"6": "5", "12b": "7", "8": "1"})["13"], D("8.00"))


if __name__ == "__main__":
    unittest.main()
