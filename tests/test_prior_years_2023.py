"""2023 Form 1040 core, hand-checked against the 2023 forms and i1040gi--2023.pdf."""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2023

Y = 2023


class Values2023(unittest.TestCase):
    def test_table_digest_and_rows(self):
        rows = table_2023.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2023.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        # Last row 99,950-100,000, midpoint 99,975: single 22% bracket ends 95,375, so
        # 99,975 x 24% - 6,600 = 17,394; joint 22%: 99,975 x 22% - 9,385 = 12,610.
        self.assertEqual(rows[-1][2:4], (17400 - 6, 12610))

    def test_computation_worksheet(self):
        self.assertEqual(e.tax(Y, "single", "200000"), D("42832.00"))  # 64,000 - 21,168
        self.assertEqual(e.tax(Y, "mfj", "200000"), D("34800.00"))     # 48,000 - 13,200
        self.assertEqual(e.tax(Y, "qss", "100000"), D("12615.00"))     # 22,000 - 9,385
        self.assertEqual(e.tax(Y, "hoh", "700000"), D("217726.50"))    # 259,000 - 41,273.50
        self.assertEqual(e.tax(Y, "mfs", "400000"), D("112957.00"))    # 148,000 - 35,043

    def test_standard_deduction(self):
        self.assertEqual(e.standard_deduction(Y, "single"), D("13850.00"))
        self.assertEqual(e.standard_deduction(Y, "mfj", boxes=2), D("30700.00"))
        self.assertEqual(e.standard_deduction(Y, "hoh", boxes=1), D("22650.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="500"), D("1250.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="5000", boxes=1),
                         D("7250.00"))
        self.assertEqual(e.standard_deduction(Y, "mfs", spouse_itemizes_or_dual_status=True), D("0.00"))

    def test_qualified_dividend_worksheet(self):
        # Single, 60,000 taxable, 10,000 qualified: ordinary 50,000 is over the 44,625 top, so 15% on
        # 10,000 = 1,500 plus table tax on 50,000 (row 50,000-50,050).
        expected = D("1500.00") + e.tax(Y, "single", "50000")
        self.assertEqual(e.qualified_dividends_tax(Y, "single", "60000", "10000", "0"), expected)
        # All within the 0% amount.
        self.assertEqual(e.qualified_dividends_tax(Y, "mfj", "50000", "50000", "0"), D("0.00"))


class Schedules2023(unittest.TestCase):
    def test_totals_and_reserved_lines(self):
        s1 = e.schedule(Y, 1, {"3": "1000", "8a": "200", "8b": "50", "15": "10", "24a": "5"})
        self.assertEqual((s1["9"], s1["10"], s1["26"]), (D("-150.00"), D("850.00"), D("15.00")))
        s2 = e.schedule(Y, 2, {"1": "1", "2": "2", "4": "100", "5": "3", "17c": "4", "20": "9"})
        self.assertEqual((s2["3"], s2["21"]), (D("3.00"), D("107.00")))
        s3 = e.schedule(Y, 3, {"5a": "100", "5b": "1", "6f": "2", "13c": "7", "10": "3"})
        self.assertEqual((s3["8"], s3["15"]), (D("103.00"), D("10.00")))
        for number, line in ((3, "6e"), (1, "22"), (2, "19"), (2, "21")):
            with self.assertRaises(e.PriorYearError):
                e.schedule(Y, number, {line: "1"})
        with self.assertRaises(e.PriorYearError):
            e.schedule(Y, 4, {})

    def test_schedule_b(self):
        with self.assertRaisesRegex(e.PriorYearError, "Part III"):
            e.schedule_b(Y, [("Bank", "1600")], [])
        b = e.schedule_b(Y, [("Bank", "1600")], [("Fund", "100")], excludable_savings_bond="100",
                         foreign_account=False, foreign_trust=False)
        self.assertEqual((b["2"], b["4"], b["6"]), (D("1600.00"), D("1500.00"), D("100.00")))

    def test_schedule_c(self):
        c = e.schedule_c(Y, {"1": "50000", "2": "1000", "35": "2000", "36": "8000", "41": "3000", "8": "500",
                             "27b": "100", "30": "400"}, other_expenses=[("Software", "600")])
        self.assertEqual((c["42"], c["7"], c["28"], c["31"]),
                         (D("7000.00"), D("42000.00"), D("1200.00"), D("40400.00")))
        with self.assertRaisesRegex(e.PriorYearError, "at risk"):
            e.schedule_c(Y, {"8": "5"})

    def test_schedule_se(self):
        # 40,400 x .9235 = 37,309.40; 12.4% = 4,626.37; 2.9% = 1,081.97.
        se = e.schedule_se(Y, line_2="40400")
        self.assertEqual((se["4c"], se["12"], se["13"]), (D("37309.40"), D("5708.34"), D("2854.17")))
        # Wage base 160,200 less 150,000 of wages leaves 10,200 for social security.
        se = e.schedule_se(Y, line_2="40400", line_8a="150000")
        self.assertEqual(se["10"], D("1264.80"))
        self.assertEqual(e.schedule_se(Y, line_2="400")["12"], D("0.00"))
        opt = e.schedule_se(Y, line_2="1000", optional_method="nonfarm", gross_nonfarm_income="20000",
                            nonfarm_prior_years_400=True)
        self.assertEqual((opt["17"], opt["4c"]), (D("6560.00"), D("6560.00")))


class Return2023(unittest.TestCase):
    def test_full_chain(self):
        c = e.schedule_c(Y, {"1": "40400"})
        se = e.schedule_se(Y, line_2=c["31"])
        r = e.form1040(Y, "single", lines={"1a": "50000", "2b": "100", "25a": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se])
        lines = r["lines"]
        # 50,000 + 100 + 40,400 = 90,500; less 2,854.17 = 87,645.83; less 13,850 = 73,795.83.
        self.assertEqual((lines["9"], lines["11"], lines["15"]),
                         (D("90500.00"), D("87645.83"), D("73795.83")))
        self.assertEqual(lines["16"], e.tax(Y, "single", "73795.83"))
        self.assertEqual(lines["24"], lines["16"] + D("5708.34"))
        self.assertEqual(lines["37"], lines["24"] - D("8000"))
        self.assertFalse(r["return_complete"])

    def test_refusals(self):
        for kwargs in ({"lines": {"30": "1"}}, {"lines": {"8": "1"}}, {"lines": {"7": "-3000"}},
                       {"lines": {"3a": "5"}}, {"dependent": True},
                       {"schedule_c_results": [e.schedule_c(Y, {"1": "1000"})]},
                       {"schedule_d": {"net_capital_gain": "1", "line_18_or_19_positive": True}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(e.PriorYearError):
                e.form1040(Y, "single", **kwargs)
        with self.assertRaises(e.PriorYearError):
            e.tax(2012, "single", "1")


if __name__ == "__main__":
    unittest.main()
