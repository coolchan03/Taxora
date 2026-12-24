"""2017 Form 1040 core, hand-checked against the 2017 forms and i1040gi--2017.pdf.

2017 has no numbered schedules and still has the personal exemption ($4,050, line 42).
"""
import hashlib
import json
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e
from taxora.prior_years import table_2017

Y = 2017


class Values2017(unittest.TestCase):
    def test_table_digest_and_rows(self):
        rows = table_2017.TABLE
        self.assertEqual(hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                         table_2017.TABLE_SHA256)
        self.assertEqual((len(rows), rows[0][0], rows[-1][1]), (2062, 0, 100000))
        self.assertEqual(rows[1], (5, 15, 1, 1, 1, 1))
        # Last row 99,950-100,000, midpoint 99,975 (2017 Tax Rate Schedules): single 28% bracket from
        # 91,900: 18,713.75 + 28% x 8,075 = 20,974.75 -> 20,975; joint 10,452.50 + 25% x 24,075 = 16,471.25.
        self.assertEqual(rows[-1][2:4], (20975, 16471))

    def test_tax(self):
        self.assertEqual(e.tax(Y, "single", "80000"), D("15745.00"))      # row midpoint 80,025: 15,745
        self.assertEqual(e.tax(Y, "mfj", "200000"), D("42884.50"))        # 56,000 - 13,115.50
        self.assertEqual(e.tax(Y, "single", "450000"), D("134018.85"))    # 178,200 - 44,181.15 (39.6%)
        self.assertEqual(e.tax(Y, "hoh", "100000"), D("19252.50"))        # 25,000 - 5,747.50

    def test_standard_deduction(self):
        self.assertEqual(e.standard_deduction(Y, "single"), D("6350.00"))
        self.assertEqual(e.standard_deduction(Y, "mfj", boxes=2), D("15200.00"))    # chart: 15,200
        self.assertEqual(e.standard_deduction(Y, "hoh", boxes=1), D("10900.00"))    # chart: 10,900
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="500"), D("1050.00"))
        self.assertEqual(e.standard_deduction(Y, "single", dependent=True, earned_income="3000"), D("3350.00"))

    def test_exemptions_worksheet(self):
        self.assertEqual(e.exemption_deduction(Y, "single", "261500", 2), D("8100.00"))
        # 0.01 over: one step, 2% of 8,100 = 162.
        self.assertEqual(e.exemption_deduction(Y, "single", "261500.01", 2), D("7938.00"))
        # 38,500 over: 15.4 steps rounded up to 16, 32% of 8,100 = 2,592.
        self.assertEqual(e.exemption_deduction(Y, "single", "300000", 2), D("5508.00"))
        # Married filing separately: more than 61,250 over 156,900 leaves nothing.
        self.assertEqual(e.exemption_deduction(Y, "mfs", "220000", 1), D("0.00"))
        self.assertEqual(e.exemption_deduction(Y, "mfs", "218150", 1), D("81.00"))   # 49 steps of 1,250: 2%
        with self.assertRaises(e.PriorYearError):
            e.exemption_deduction(2018, "single", "1", 1)

    def test_qualified_dividend_worksheet(self):
        # MFJ 64,600 with 2,000 qualified: ordinary 62,600 under the 75,900 top, so the 2,000 is at 0%;
        # table tax on 62,600 (midpoint 62,625): 1,865 + 15% x 43,975 = 8,461.25 -> 8,461.
        self.assertEqual(e.qualified_dividends_tax(Y, "mfj", "64600", "2000", "0"), D("8461.00"))


class Return2017(unittest.TestCase):
    def test_exemptions_and_qualified_dividends(self):
        r = e.form1040(Y, "mfj", lines={"7": "90000", "8a": "500", "9a": "3000", "9b": "2000"}, exemptions=4)
        lines = r["lines"]
        self.assertEqual((lines["22"], lines["38"], lines["40"], lines["41"], lines["42"], lines["43"], lines["44"]),
                         (D("93500.00"), D("93500.00"), D("12700.00"), D("80800.00"), D("16200.00"), D("64600.00"),
                          D("8461.00")))

    def test_full_chain_with_schedules_c_and_se(self):
        c = e.schedule_c(Y, {"1": "40400"})
        se = e.schedule_se(Y, line_2=c["31"])
        self.assertEqual((se["12"], se["13"]), (D("5708.34"), D("2854.17")))
        self.assertEqual(e.schedule_se(Y, line_2="40400", line_8a="120000")["10"], D("892.80"))  # 7,200 x 12.4%
        r = e.form1040(Y, "single", lines={"7": "50000", "8a": "100", "64": "8000"},
                       schedule_c_results=[c], schedule_se_results=[se], exemptions=1)
        lines = r["lines"]
        # 90,500 total income; AGI 87,645.83; less 6,350 and 4,050 = 77,245.83; table row 77,200-77,250
        # (midpoint 77,225): 5,226.25 + 25% x 39,275 = 15,045.
        self.assertEqual((lines["12"], lines["27"], lines["22"], lines["37"], lines["43"], lines["44"]),
                         (D("40400.00"), D("2854.17"), D("90500.00"), D("87645.83"), D("77245.83"), D("15045.00")))
        self.assertEqual((lines["57"], lines["63"], lines["78"]), (D("5708.34"), D("20753.34"), D("12753.34")))

    def test_refusals(self):
        for kwargs in ({"lines": {"42": "1"}}, {"lines": {"22": "1"}}, {"lines": {"7": "-1"}}, {},
                       {"exemptions": -1}, {"exemptions": 1, "lines": {"9b": "5"}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(e.PriorYearError):
                e.form1040(Y, "single", **kwargs)
        with self.assertRaises(e.PriorYearError):
            e.form1040(2018, "single", exemptions=1)
        with self.assertRaises(e.PriorYearError):
            e.tax(2009, "single", "1")


if __name__ == "__main__":
    unittest.main()
