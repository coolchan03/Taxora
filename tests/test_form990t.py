"""Form 990-T (2025) and Schedule A (taxora/form990t.py), hand-checked.

Sources: f990t--2025.pdf, f990tsa--2025.pdf, i990t--2025.pdf (Part I lines 1, 6, 8, 11;
Schedule A lines 17-18 and Part V line 6; Appendix B; Tax Rate Schedule for Trusts).
"""
import unittest
from decimal import Decimal as D

from taxora.form990t import form990t, schedule_a, specific_deduction


def gift_shop():
    # Sales 50,000; COGS 5,000 + 20,000 - 3,000 = 22,000; gross profit 28,000.
    # Deductions: wages 10,000, depreciation 2,000, other 1,000 = 13,000; line 16 15,000.
    # Post-2017 NOL 20,000 limited to 80% x 15,000 = 12,000; line 18 3,000.
    return schedule_a(part1={"1a": "50000"}, cogs={"1": "5000", "2": "20000", "7": "3000"},
                      part2={"2": "10000", "7": "2000", "14": "1000"}, nol_carryover="20000")


def rental():
    # Debt-financed: income 30,000, deductions 6,000 + 4,000; debt 400,000 / basis
    # 1,000,000 = 40%; line 7 12,000, line 9 4,000; line 18 8,000.
    return schedule_a(debt_financed=[{"2": "30000", "3a": "6000", "3b": "4000",
                                      "4": "400000", "5": "1000000"}])


def losing():
    return schedule_a(part1={"12": "1000"}, part2={"14": "5000"})


class ScheduleA(unittest.TestCase):
    def test_gift_shop(self):
        s = gift_shop()
        self.assertEqual((s["2"], s["3"], s["part2"]["15"], s["16"], s["17"], s["18"],
                          s["nol_carryover_left"]),
                         (D("22000.00"), D("28000.00"), D("13000.00"), D("15000.00"),
                          D("12000.00"), D("3000.00"), D("8000.00")))

    def test_debt_financed(self):
        s = rental()
        r = s["debt_financed"]["rows"][0]
        self.assertEqual((r["6"], r["7"], r["9"]), (D("0.4"), D("12000.00"), D("4000.00")))
        self.assertEqual((s["part1"]["7"]["C"], s["18"]), (D("8000.00"), D("8000.00")))

    def test_debt_percentage_capped_at_100(self):
        s = schedule_a(debt_financed=[{"2": "1000", "4": "500", "5": "250"}])
        self.assertEqual(s["debt_financed"]["rows"][0]["7"], D("1000.00"))

    def test_rents_and_columns(self):
        s = schedule_a(rents=[{"2a": "1000", "2b": "500", "4": "300"}],
                       part1={"11": {"A": "4000", "B": "1500"}})
        self.assertEqual((s["part1"]["6"]["C"], s["part1"]["11"]["C"], s["13"]["C"]),
                         (D("1200.00"), D("2500.00"), D("3700.00")))

    def test_no_nol_on_a_loss(self):
        s = schedule_a(part1={"12": "1000"}, part2={"14": "5000"}, nol_carryover="100")
        self.assertEqual((s["17"], s["18"]), (D("0.00"), D("-4000.00")))


class Form990T(unittest.TestCase):
    def test_corporation(self):
        # Line 1 = 3,000 + 8,000 (the 4,000 loss is left out). Pre-2018 NOL 500 on line 6.
        # Contributions 2,000 limited to 10% x (11,000 - 500) = 1,050; carryover 950.
        # Line 5 9,950; line 7 9,450; line 8 1,000; line 11 8,450; tax 21% = 1,774.50;
        # estimated tax 1,500; tax due 274.50.
        r = form990t(entity="corporation", schedules=[gift_shop(), rental(), losing()],
                     contributions="2000", pre2018_nol="500", payments={"6b": "1500"})
        self.assertEqual((r["J"], r["1"], r["4"], r["contributions_carryover"], r["5"],
                          r["6"], r["7"], r["11"]),
                         (3, D("11000.00"), D("1050.00"), D("950.00"), D("9950.00"),
                          D("500.00"), D("9450.00"), D("8450.00")))
        self.assertEqual((r["part2"]["1"], r["part2"]["7"], r["part3"]["4"],
                          r["part3"]["9"], r["part3"]["10"]),
                         (D("1774.50"), D("1774.50"), D("1774.50"), D("274.50"),
                          D("0.00")))

    def test_trust_rates(self):
        # UBTI 21,000 - 1,000 = 20,000; 3,777 + 37% x 4,350 = 5,386.50.
        r = form990t(entity="trust",
                     schedules=[schedule_a(part1={"12": "21000"})],
                     payments={"6b": "6000"}, credited_to_next_year="100")
        self.assertEqual((r["11"], r["part2"]["2"], r["part3"]["10"],
                          r["part3"]["11_refunded"]),
                         (D("20000.00"), D("5386.50"), D("613.50"), D("513.50")))

    def test_trust_schedule_d_rates(self):
        # UBTI 20,000 with 10,000 net long-term gain included: Schedule D (Form 1041) Part V: 0% to 3,250 is
        # used up by the 10,000 ordinary; 15% on 5,900 (up to 15,900) = 885; 20% on 4,100 = 820; trust rates on
        # 10,000 = 315 + 24% x 6,850 = 1,959; line 45 = 3,664 (less than 5,386.50 on the whole 20,000).
        r = form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     trust_schedule_d_tax={"sd_18a_col2": "10000", "sd_18b_col2": "0", "sd_18c_col2": "0",
                                           "sd_19_col2": "10000", "qualified_dividends": "0"})
        self.assertEqual((r["part2"]["2"], r["part2"]["2_method"]), (D("3664.00"), "Schedule D (Form 1041)"))
        self.assertEqual(r["part2"]["schedule_d_part_v"]["44"], D("5386.50"))
        # Unrecaptured section 1250 gain on line 18b sends the trust to the Schedule D Tax Worksheet.
        r = form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     trust_schedule_d_tax={"sd_18a_col2": "10000", "sd_18b_col2": "4000", "sd_18c_col2": "0",
                                           "sd_19_col2": "10000", "qualified_dividends": "0"})
        self.assertEqual(r["part2"]["2_method"], "Schedule D Tax Worksheet")
        self.assertGreater(r["part2"]["2"], D("3664.00"))

    def test_specific_deduction_units_and_floor(self):
        self.assertEqual(specific_deduction(["400", "2500"]), D("1400.00"))
        r = form990t(entity="corporation", schedules=[schedule_a(part1={"12": "600"})])
        self.assertEqual((r["11"], r["part2"]["1"]), (D("0.00"), D("0.00")))

    def test_trust_contributions(self):
        # Appendix B, trusts. Base = line 3 21,000 - line 6 0 = 21,000; 50% = 10,500, 30% = 6,300.
        # 12,000 to (b)(1)(A) organizations: 10,500 allowed. 5,000 to others: smaller of 6,300
        # or 10,500 - 10,500 = 0. Line 4 10,500; carryover 1,500 + 5,000 = 6,500.
        # Line 11 = 21,000 - 10,500 - 1,000 = 9,500; tax 315 + 24% x 6,350 = 1,839.
        r = form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     trust_contributions_50="12000", trust_contributions_other="5000")
        self.assertEqual((r["4"], r["contributions_carryover"], r["11"], r["part2"]["2"]),
                         (D("10500.00"), D("6500.00"), D("9500.00"), D("1839.00")))
        # 2,000 to (b)(1)(A) and 8,000 to others: other limit = smaller of 6,300 or
        # 10,500 - 2,000 = 8,500, so 6,300; line 4 8,300; carryover 1,700.
        r = form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     trust_contributions_50="2000", trust_contributions_other="8000")
        self.assertEqual((r["4"], r["contributions_carryover"]), (D("8300.00"), D("1700.00")))

    def test_form2220_penalty_feeds_line_8(self):
        # Tax 1,774.50 (see test_corporation) plus proxy tax 200 = Part III line 4 1,974.50; Form
        # 2220 line 1 leaves the proxy tax out: 1,774.50, installments 443.63. The December 15
        # installment is unpaid until May 15, 2026 (990-T: 5th month): 16 days at 7% = 1.36,
        # 90 days at 7% = 7.66, 45 days at 6% = 3.28; line 8 = 12.30. Line 6b is the three
        # payments, 1,330.89.
        f2220 = {"tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-31", "camt": "0",
                 "section_338_tax": "0", "line_2a": "0", "line_2b": "0", "line_2c": "0",
                 "prior_year": None, "large_corporation": False,
                 "payments": [{"date": "2025-04-15", "amount": "443.63"},
                              {"date": "2025-06-16", "amount": "443.63"},
                              {"date": "2025-09-15", "amount": "443.63"}]}
        r = form990t(entity="corporation", schedules=[gift_shop(), rental(), losing()],
                     contributions="2000", pre2018_nol="500", payments={"6b": "1330.89"},
                     part2={"3": "200"}, form_2220=f2220)
        # Line 9 = 1,974.50 + 12.30 - 1,330.89 = 655.91.
        self.assertEqual((r["form_2220"]["1"], r["part3"]["4"], r["part3"]["8"], r["part3"]["9"]),
                         (D("1774.50"), D("1974.50"), D("12.30"), D("655.91")))
        with self.assertRaisesRegex(ValueError, "6a and 6b"):
            form990t(entity="corporation", schedules=[gift_shop(), rental(), losing()],
                     contributions="2000", pre2018_nol="500", payments={"6b": "1500"},
                     part2={"3": "200"}, form_2220=f2220)
        with self.assertRaises(ValueError):
            form990t(entity="corporation", schedules=[gift_shop()], penalty="1", form_2220=f2220)

    def test_trust_schedule_d_tax_and_199a(self):
        r = form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     section199a="500", trust_schedule_d_tax="4000")
        self.assertEqual((r["10"], r["11"], r["part2"]["2"], r["part2"]["7"]),
                         (D("1500.00"), D("19500.00"), D("4000.00"), D("4000.00")))
        with self.assertRaises(ValueError):  # more than line 7 - line 8 = 20,000
            form990t(entity="trust", schedules=[schedule_a(part1={"12": "21000"})],
                     section199a="20001")

    def test_refusals(self):
        s = [schedule_a(part1={"12": "5000"})]
        for kw in (dict(entity="partnership"), dict(entity="trust", contributions="10"),
                   dict(section199a="10"), dict(part3={"1a": "99999"}),
                   dict(part2={"9": "1"}), dict(trust_contributions_50="10"),
                   dict(trust_schedule_d_tax="10"),
                   dict(schedules=[schedule_a(part1={"12": "5000", "4c": "100"})])):
            args = dict(entity="corporation", schedules=s)
            args.update(kw)
            with self.assertRaises(ValueError):
                form990t(**args)
        with self.assertRaises(ValueError):
            schedule_a(part2={"7": "100", "8a": "200"})
        with self.assertRaises(ValueError):
            schedule_a(part1={"13": "1"})



class ScheduleAPartsVIToIXTests(unittest.TestCase):
    def test_parts_fill_lines_8_to_13(self):
        from taxora.form990t import schedule_a
        from decimal import Decimal as D
        out = schedule_a(
            controlled={"exempt": [{"name": "Sub A", "3": "1000", "4": "5000", "5": "4000", "6": "500"}],
                        "nonexempt": [{"name": "Sub B", "7": "9000", "8": "2000", "9": "3000", "10": "1000",
                                       "11": "200"}]},
            investment=[{"description": "Dividends", "2": "8000", "3": "500", "4": "1500"}],
            # Exploited: 6,000 - 2,000 = 4,000 gain; exempt expenses 3,000 over 1,000 income = 2,000 allowed.
            exploited={"description": "Journal", "2": "6000", "3": "2000", "5": "1000", "6": "3000"},
            # Ads: 10,000 - 4,000 = 6,000 gain; readership 9,000 less circulation 2,000 = 7,000, limited to 6,000.
            advertising=[{"name": "Magazine", "2": "10000", "3": "4000", "5": "9000", "6": "2000"}])
        p1 = out["part1"]
        self.assertEqual((p1["8"]["A"], p1["8"]["B"], p1["9"]["A"], p1["9"]["B"]),
                         (D("5000.00"), D("700.00"), D("8000.00"), D("2000.00")))
        self.assertEqual((p1["10"]["C"], p1["11"]["C"]), (D("4000.00"), D("6000.00")))
        self.assertEqual((out["part2"]["12"], out["part2"]["13"]), (D("2000.00"), D("6000.00")))
        # Line 13 (C) = 4,300 + 6,000 + 4,000 + 6,000 = 20,300; line 16 = 20,300 - 8,000 = 12,300.
        self.assertEqual(out["16"], D("12300.00"))

    def test_refusals(self):
        from taxora.form990t import schedule_a
        with self.assertRaises(ValueError):  # a loss on Part VIII line 4 leaves lines 5-7 blank
            schedule_a(exploited={"2": "1000", "3": "2000", "5": "0", "6": "500"})
        with self.assertRaises(ValueError):
            schedule_a(part1={"8": {"A": "1"}}, controlled={"exempt": [], "nonexempt": []})
        with self.assertRaises(ValueError):
            schedule_a(controlled={"exempt": [{"name": "X", "4": "100", "5": "200"}]})
        with self.assertRaises(ValueError):
            schedule_a(controlled={"other": []})
        with self.assertRaises(ValueError):  # set-aside above net investment income
            schedule_a(investment=[{"2": "1000", "3": "200", "4": "900"}])
        with self.assertRaises(ValueError):
            schedule_a(investment=[], debt_financed=[{"2": "1", "3a": "0", "3b": "0", "4": "1", "5": "2"}])


class SchedulePartXTests(unittest.TestCase):
    def test_officers_total_to_part2_line1(self):
        out = schedule_a(part1={"1a": "50000"}, officers=[{"name": "Pat", "title": "Director", "percent": "20",
                                                           "4": "12000"}])
        self.assertEqual((out["part2"]["1"], out["16"]), (D("12000.00"), D("38000.00")))
        with self.assertRaises(ValueError):
            schedule_a(part2={"1": "5"}, officers=[])


if __name__ == "__main__":
    unittest.main()
