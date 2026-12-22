"""2022 Form 1040 core, hand-checked against the 2022 forms and i1040gi--2022.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2022

Y = 2022


class Year2022(unittest.TestCase):
    def test_table(self):
        rows = table_2022.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2022.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # 99,975: single 99,975 x 24% - 6,164.50 = 17,829.50 -> 17,830; joint x 22% - 8,766 = 13,228.50 -> 13,229.
        self.assertEqual(rows[-1][2:4], (17830, 13229))

    def test_tax_and_deduction(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("44231.50"))  # 64,000 - 19,768.50
        self.assertEqual(e.tax(Y, "mfj", "700000"), D("193549.00"))    # 259,000 - 65,451
        self.assertEqual(e.standard_deduction(Y, "hoh"), D("19400.00"))
        self.assertEqual(e.standard_deduction(Y, "mfj", boxes=2), D("28700.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="800"), D("1200.00"))

    def test_schedules_and_return(self):
        # 40,000 x .9235 = 36,940; 4,580.56 + 1,071.26 = 5,651.82; wage base 147,000.
        se = e.schedule_se(Y, line_2="40000")
        self.assertEqual((se["12"], se["13"]), (D("5651.82"), D("2825.91")))
        self.assertEqual(e.schedule_se(Y, line_2="40000", line_8a="146000")["10"], D("124.00"))
        c = e.schedule_c(Y, {"1": "40000"})
        lines = e.form1040(Y, "single", lines={"1a": "50000"}, schedule_c_results=[c],
                           schedule_se_results=[se])["lines"]
        # 90,000 - 2,825.91 = 87,174.09; - 12,950 = 74,224.09.
        self.assertEqual(lines["15"], D("74224.09"))
        self.assertEqual(lines["24"], e.tax(Y, "single", "74224.09") + D("5651.82"))
        with self.assertRaises(e.PriorYearError):
            e.schedule_c(Y, {"1": "1", "27b": "1"})
        self.assertEqual(e.schedule(Y, 3, {"5": "10", "6e": "2", "13h": "3"})["15"], D("3.00"))


if __name__ == "__main__":
    unittest.main()
