"""Schedule D and its Schedule D Tax Worksheet for 2018-2023, hand-checked against each year's
f1040sd and i1040sd PDFs."""
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e


class ScheduleD(unittest.TestCase):
    def test_parts_and_loss_limit(self):
        # 2020 MFS: 1b 10,000 - 20,000 = (10,000); 13 = 2,000; 16 = (8,000); 21 = ($1,500).
        r = e.schedule_d(2020, "mfs", {"1b": {"d": "10000", "e": "20000"}, "13": "2000"})
        self.assertEqual((r["7"], r["15"], r["16"], r["17"], r["21"], r["to_form_1040"]),
                         (D("-10000.00"), D("2000.00"), D("-8000.00"), False, D("-1500.00"), D("-1500.00")))
        # Single: loss of 2,000 is under the $3,000 limit; carryovers come off lines 7 and 15.
        r = e.schedule_d(2019, "single", {"3": {"d": "5000", "e": "6000", "g": "-500"}, "6": "500",
                                          "8a": {"d": "1000", "e": "1000"}})
        self.assertEqual((r["3"], r["7"], r["16"], r["21"]), (D("-1500.00"), D("-2000.00"), D("-2000.00"),
                                                              D("-2000.00")))
        self.assertEqual(e.schedule_d(2018, "mfj", {"5": "-9000"})["21"], D("-3000.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(e.PriorYearError, "no adjustments"):
            e.schedule_d(2023, "single", {"1a": {"d": "1", "e": "0", "g": "1"}})
        with self.assertRaisesRegex(e.PriorYearError, "both gains"):
            e.schedule_d(2023, "single", {"1b": {"d": "100"}, "8b": {"e": "50"}, "19": "10"})
        with self.assertRaisesRegex(e.PriorYearError, "not built"):
            e.schedule_d(2017, "single")
        with self.assertRaisesRegex(e.PriorYearError, "not an entry line"):
            e.schedule_d(2023, "single", {"16": "1"})

    def test_worksheet_unrecaptured_1250_gain_2023(self):
        # Single, taxable 200,000, line 15 = 16 = 50,000, line 19 = 20,000. By hand: 7 = 50,000,
        # 10 = 50,000, 12 = 20,000, 13 = 30,000, 14 = 170,000, 16 = 17 = 44,625, 18 = 150,000,
        # 19 = 182,100, 20 = 170,000, 21 = 170,000, 22 = 0, 25 = 30, = 30,000, 31 = 4,500,
        # 38 = 220,000 - 200,000 = 20,000, 39 = 0; 44 = 170,000 x 24% - 6,600 = 34,200;
        # 45 = 38,700; 46 = 200,000 x 32% - 21,168 = 42,832; 47 = 38,700.
        sd = e.schedule_d(2023, "single", {"8b": {"d": "150000", "e": "100000"}, "19": "20000"})
        w = e.schedule_d_tax_worksheet(2023, "single", "200000", "0", sd)
        self.assertEqual([w[k] for k in ("13", "14", "21", "30", "31", "39", "44", "45", "46", "47")],
                         [D("30000.00"), D("170000.00"), D("170000.00"), D("30000.00"), D("4500.00"), D("0.00"),
                          D("34200.00"), D("38700.00"), D("42832.00"), D("38700.00")])

    def test_worksheet_28_percent_gain_2022(self):
        # MFJ, taxable 600,000, qualified dividends 10,000, line 15 = 16 = 100,000, line 18 = 30,000.
        # 10 = 110,000, 13 = 80,000, 14 = 520,000, 21 = 490,000, 29 = 517,200 - 490,000 = 27,200,
        # 31 = 4,080, 33 = 52,800, 34 = 10,560, 42 = 600,000 - 570,000 = 30,000, 43 = 8,400.
        # 44: tax on 490,000 from the 2022 brackets = 98,671 + 58,100 x 35% = 119,006.
        # 46: 98,671 + 168,100 x 35% = 157,506. 47 = 4,080 + 10,560 + 8,400 + 119,006 = 142,046.
        sd = e.schedule_d(2022, "mfj", {"8b": {"d": "100000"}, "18": "30000"})
        w = e.schedule_d_tax_worksheet(2022, "mfj", "600000", "10000", sd)
        self.assertEqual([w[k] for k in ("21", "30", "33", "34", "42", "43", "44", "46", "47")],
                         [D("490000.00"), D("27200.00"), D("52800.00"), D("10560.00"), D("30000.00"),
                          D("8400.00"), D("119006.00"), D("157506.00"), D("142046.00")])

    def test_worksheet_2018_lines_18a_to_18c(self):
        # 2018 single, as the 2023 case: 18b = smaller of 200,000 or 157,500; 18c = 157,500; 19 = 157,500
        # (lines 19-21 here). 15% part 30,000 = 4,500; 36 = 50,000 + 157,500 - 200,000 = 7,500,
        # 37 = 20,000 - 7,500 = 12,500 at 25% = 3,125. Tax on 157,500 from the 2018 schedule:
        # 14,089.50 + 24% x 75,000 = 32,089.50; total 39,714.50 (tax on 200,000 is 45,689.50).
        sd = e.schedule_d(2018, "single", {"8b": {"d": "150000", "e": "100000"}, "19": "20000"})
        w = e.schedule_d_tax_worksheet(2018, "single", "200000", "0", sd)
        self.assertEqual([w[k] for k in ("21", "31", "38", "39", "40", "44", "46", "47")],
                         [D("157500.00"), D("4500.00"), D("7500.00"), D("12500.00"), D("3125.00"), D("32089.50"),
                          D("45689.50"), D("39714.50")])

    def test_into_form_1040(self):
        # 2023 single, wages 100,000, a 20,000 long-term gain (no 18/19): line 7 = 20,000, line 15 =
        # 120,000 - 13,850 = 106,150, taxed on the Qualified Dividends and Capital Gain Tax Worksheet.
        sd = e.schedule_d(2023, "single", {"8a": {"d": "30000", "e": "10000"}})
        r = e.form1040(2023, "single", lines={"1a": "100000"}, schedule_d_result=sd)
        self.assertEqual((r["lines"]["7"], r["lines"]["15"]), (D("20000.00"), D("106150.00")))
        self.assertEqual(r["lines"]["16"], e.qualified_dividends_tax(2023, "single", D("106150"), D("0"), D("20000")))
        # A loss goes on line 7 as the line 21 amount.
        loss = e.schedule_d(2023, "single", {"1b": {"e": "5000"}})
        self.assertEqual(e.form1040(2023, "single", lines={"1a": "100000"}, schedule_d_result=loss)["lines"]["7"],
                         D("-3000.00"))
        # Unrecaptured section 1250 gain sends the tax to the Schedule D Tax Worksheet.
        sd19 = e.schedule_d(2023, "single", {"8b": {"d": "50000"}, "19": "20000"})
        r = e.form1040(2023, "single", lines={"1a": "163850"}, schedule_d_result=sd19)
        self.assertEqual((r["lines"]["15"], r["lines"]["16"]), (D("200000.00"), D("38700.00")))
        # 2018: Schedule D goes to Schedule 1 line 13.
        sd18 = e.schedule_d(2018, "single", {"8a": {"d": "5000"}})
        r = e.form1040(2018, "single", lines={"1": "50000"}, schedule_d_result=sd18)
        self.assertEqual(r["schedules"][1]["13"], D("5000.00"))
        with self.assertRaisesRegex(e.PriorYearError, "another year"):
            e.form1040(2022, "single", lines={"1a": "1"}, schedule_d_result=sd)
        with self.assertRaisesRegex(e.PriorYearError, "do not also enter"):
            e.form1040(2023, "single", lines={"1a": "1", "7": "5"}, schedule_d_result=sd)

    def test_form_4952_alone_uses_the_worksheet(self):
        # 2023 single, taxable 60,000 with 10,000 qualified dividends; Form 4952 4g = 4e = 10,000, so
        # none is elected as investment income: line 5 = 0, line 6 = 10,000, line 8 = 10,000, line 9 = 0.
        w = e.schedule_d_tax_worksheet(2023, "single", "60000", "10000", None, form4952_4g="10000",
                                       form4952_4e="10000")
        self.assertEqual((w["6"], w["9"], w["10"]), (D("10000.00"), D("0.00"), D("10000.00")))
        self.assertEqual(w["47"], e.qualified_dividends_tax(2023, "single", D("60000"), D("10000"), D("0")))


if __name__ == "__main__":
    unittest.main()
