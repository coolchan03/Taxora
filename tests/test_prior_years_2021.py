"""2021 Form 1040 core, hand-checked against the 2021 forms and i1040gi--2021.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2021

Y = 2021


class Year2021(unittest.TestCase):
    def test_table(self):
        rows = table_2021.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2021.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # 99,975: single x 24% - 5,979 = 18,015; joint x 22% - 8,503 = 13,491.50 -> 13,492.
        self.assertEqual(rows[-1][2:4], (18015, 13492))

    def test_tax_and_deduction(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("44827.00"))  # 64,000 - 19,173
        self.assertEqual(e.tax(Y, "hoh", "164900"), D("32145.00"))     # 164,900 x 24% - 7,431
        self.assertEqual(e.standard_deduction(Y, "single", boxes=1), D("14250.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="1000"), D("1350.00"))
        # 0% amount for single is 40,400.
        self.assertEqual(e.qualified_dividends_tax(Y, "single", "40400", "40400", "0"), D("0.00"))

    def test_schedules_and_return(self):
        # 20,000 x .9235 = 18,470; 2,290.28 + 535.63 = 2,825.91.
        self.assertEqual(e.schedule_se(Y, line_2="20000")["12"], D("2825.91"))
        self.assertEqual(e.schedule(Y, 2, {"4": "100", "19": "50", "20": "9"})["21"], D("150.00"))
        lines = e.form1040(Y, "mfj", lines={"1": "80000", "12b": "600", "25a": "9000"})["lines"]
        # 80,000 - 25,100 - 600 = 54,300.
        self.assertEqual((lines["12c"], lines["15"]), (D("25700.00"), D("54300.00")))
        self.assertEqual(lines["34"], D("9000") - e.tax(Y, "mfj", "54300"))
        with self.assertRaisesRegex(e.PriorYearError, "limited"):
            e.form1040(Y, "single", lines={"12b": "301"})


if __name__ == "__main__":
    unittest.main()
