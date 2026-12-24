"""Form 990-PF Parts V, IX, X, XI (taxora/form990pf_core.py). Synthetic values, hand-checked.
Source: f990pf--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form990pf_core import part1, part2, part3, part4, part5, part9, part10, part11, part12, part13

C0 = {"6a": "0", "6b": "0", "6c": "0", "6d": "0"}


def p5(**kw):
    a = dict(kind="domestic", line27b="100000.00", part1_line12b=None, line2="0", line4="0",
             credits=C0, line8="0", reviewed=True)
    a.update(kw)
    return part5(**a)


class Part1Tests(unittest.TestCase):
    def test_totals_and_line_27(self):
        # Revenue: contributions 50,000 (a); dividends 12,000 (a, b, c); net gain 6a -2,000 (a) and
        # capital gain net income 0 (b). Line 12: a 60,000, b 12,000, c 12,000.
        # Expenses: accounting 3,000 (a), 1,500 (b), 1,500 (d); grants paid 40,000 (a, d).
        # Line 26: a 43,000, b 1,500, d 41,500. 27a = 17,000; 27b = 10,500; 27c = 12,000.
        r = part1(entries={"1": {"a": "50000"}, "4": {"a": "12000", "b": "12000", "c": "12000"},
                           "6a": {"a": "-2000"},
                           "16b": {"a": "3000", "b": "1500", "d": "1500"},
                           "25": {"a": "40000", "d": "40000"}}, reviewed=True)
        self.assertEqual((r["12"]["a"], r["26"]["a"], r["26"]["d"], r["27a"], r["27b"], r["27c"]),
                         (D("60000.00"), D("43000.00"), D("41500.00"), D("17000.00"),
                          D("10500.00"), D("12000.00")))
        # Line 27b feeds Part V line 1b: 1.39% x 10,500 = 145.95.
        self.assertEqual(p5(line27b=str(r["27b"]))["1"], D("145.95"))
        with self.assertRaisesRegex(ValueError, "no column"):
            part1(entries={"4": {"d": "1"}}, reviewed=True)
        with self.assertRaisesRegex(ValueError, "negative"):
            part1(entries={"13": {"a": "-1"}}, reviewed=True)
        self.assertEqual(part1(entries={"4": {"a": "1", "d": None}}, reviewed=True)["12"]["a"],
                         D("1.00"))

    def test_rents(self):
        # Gross rents 20,000 on line 5a (a, b, c); rental expenses 8,000 on line 23 (a, b, c); the
        # net 12,000 goes on the 5b entry line only. 27a = 27b = 27c = 12,000.
        r = part1(entries={"5a": {"a": "20000", "b": "20000", "c": "20000"},
                           "23": {"a": "8000", "b": "8000", "c": "8000"}},
                  line5b="12000", reviewed=True)
        self.assertEqual((r["5b"], r["12"]["a"], r["27a"], r["27b"], r["27c"]),
                         (D("12000.00"), D("20000.00"), D("12000.00"), D("12000.00"),
                          D("12000.00")))
        with self.assertRaises(ValueError):
            part1(entries={"5b": {"a": "1"}}, reviewed=True)


class Part12Tests(unittest.TestCase):
    """f990pf--2025 Part XII; i990pf 2025 Part XII (lines 4a-10 and their two examples)."""

    def test_instructions_examples(self):
        # Distributable 110,000, qualifying 90,000, a 100,000 carryover from 5 years ago: 20,000
        # applies, 80,000 expires (line 8).
        r = part12(line1="110000", line2a="0", line2b="0", carryovers={2020: "100000"},
                   line4_qualifying="90000", reviewed=True)
        self.assertEqual((r["4d"], r["5"], r["6f"], r["8"], r["9"]),
                         (D("90000.00"), D("20000.00"), D("0.00"), D("80000.00"), D("0.00")))
        # Distributable 1,000, 800 elected out of corpus, carryovers 700: only 200 applies.
        r = part12(line1="1000", line2a="0", line2b="0", carryovers={2022: "700"},
                   line4_qualifying="800", election_4c="800", reviewed=True)
        self.assertEqual((r["5"], r["6a"], r["6f"], r["9"], r["10"]["2022"], r["10"]["2025"]),
                         (D("200.00"), D("1300.00"), D("800.00"), D("1300.00"), D("500.00"),
                          D("800.00")))

    def test_2024_undistributed_and_oldest_first(self):
        # 4a = 10,000 (the 2024 undistributed income); 4d = 35,000; line 5 = min(7,000, 50,000 -
        # 35,000) = 7,000, the 2021 carryover first; 6f = 50,000 - 35,000 - 7,000 = 8,000.
        r = part12(line1="50000", line2a="10000", line2b="0",
                   carryovers={2021: "3000", 2023: "4000"}, line4_qualifying="45000", reviewed=True)
        self.assertEqual((r["4a"], r["4d"], r["5"], r["6e"], r["6f"], r["9"]),
                         (D("10000.00"), D("35000.00"), D("7000.00"), D("0.00"), D("8000.00"),
                          D("0.00")))

    def test_excess_carried_to_2026(self):
        # Qualifying 30,000 over distributable 20,000: 4e 10,000; the 2020 carryover 5,000 isn't
        # needed and expires (line 8); line 9 = 15,000 - 5,000 = 10,000, all from 2025.
        r = part12(line1="20000", line2a="0", line2b="0", carryovers={2020: "5000"},
                   line4_qualifying="30000", reviewed=True)
        self.assertEqual((r["4e"], r["5"], r["6a"], r["8"], r["9"], r["10"]["2025"]),
                         (D("10000.00"), D("0.00"), D("15000.00"), D("5000.00"), D("10000.00"),
                          D("10000.00")))
        with self.assertRaises(ValueError):
            part12(line1="20000", line2a="0", line2b="0", carryovers={2019: "1"},
                   line4_qualifying="0", reviewed=True)
        with self.assertRaises(ValueError):
            part12(line1="20000", line2a="0", line2b="0", carryovers={}, line4_qualifying="100",
                   election_4c="101", reviewed=True)


def _yr(ani, mir, q, nd, **extra):
    return {"adjusted_net_income": ani, "minimum_investment_return": mir, "qualifying": q,
            "not_direct": nd, **extra}


class Part13Tests(unittest.TestCase):
    """f990pf--2025 Part XIII; i990pf 2025 Part XIII (income test 85%, assets 65%, endowment 2/3,
    support 85% / 25% / one-half; 3 of 4 years or the 4-year aggregate, one method for both)."""
    YEARS = {"2025": _yr("100000", "80000", "70000", "0"), "2024": _yr("90000", "80000", "60000", "0"),
             "2023": _yr("80000", "80000", "70000", "0"), "2022": _yr("80000", "80000", "69000", "1000")}

    def test_income_and_endowment(self):
        # 2a 80,000 and 2b 68,000 each year; 2e 70,000, 60,000, 70,000, 68,000: the income test
        # fails only in 2024, so 3 of 4 years pass. 3b = 2/3 x 80,000 = 53,333.33 each year.
        # Aggregate: 2e 268,000 is below 2b 272,000, so that method fails.
        r = part13(years=self.YEARS, alternative="endowment", method="three_of_four", reviewed=True)
        self.assertEqual([r["years"][y]["income_test"] for y in ("2025", "2024", "2023", "2022")],
                         [True, False, True, True])
        self.assertEqual(r["years"]["2025"]["3b"], D("53333.33"))
        self.assertTrue(r["operating_foundation_tests_met"])
        r = part13(years=self.YEARS, alternative="endowment", method="aggregate", reviewed=True)
        self.assertEqual((r["e"]["2b"], r["e"]["2e"]), (D("272000.00"), D("268000.00")))
        self.assertFalse(r["operating_foundation_tests_met"])

    def test_assets_and_support(self):
        assets = {y: {**v, "assets_total": "1000000", "assets_qualifying": "640000"}
                  for y, v in self.YEARS.items()}
        r = part13(years=assets, alternative="assets", method="three_of_four", reviewed=True)
        self.assertFalse(r["operating_foundation_tests_met"])  # 64% is below 65%
        support = {y: {**v, "support_other": "100000", "support_public": "90000",
                       "support_largest_exempt": "20000", "gross_investment_income": "50000"}
                   for y, v in self.YEARS.items()}
        r = part13(years=support, alternative="support", method="three_of_four", reviewed=True)
        self.assertTrue(r["years"]["2025"]["alternative_test"])
        support["2025"] = {**support["2025"], "support_largest_exempt": "30000"}  # over 25%
        r = part13(years=support, alternative="support", method="three_of_four", reviewed=True)
        self.assertFalse(r["years"]["2025"]["alternative_test"])
        with self.assertRaises(ValueError):
            part13(years={"2025": self.YEARS["2025"]}, alternative="assets", method="aggregate",
                   reviewed=True)

    def test_both_tests_in_the_same_three_years(self):
        # Income test fails in 2024 (above); the assets test fails in 2025: only 2023 and 2022 pass
        # both, so 3 of 4 years isn't met.
        assets = {y: {**v, "assets_total": "100", "assets_qualifying": "65"}
                  for y, v in self.YEARS.items()}
        assets["2025"] = {**assets["2025"], "assets_qualifying": "64"}
        r = part13(years=assets, alternative="assets", method="three_of_four", reviewed=True)
        self.assertFalse(r["operating_foundation_tests_met"])


class Part5Tests(unittest.TestCase):
    def test_form2220_penalty_feeds_line_8(self):
        # Line 5 1,390.00 is Form 2220 line 1; installments 347.50, first due May 15 (990-PF).
        # December 15 is unpaid until May 15, 2026: 16 days at 7% = 1.07, 90 days at 7% = 6.00,
        # 45 days at 6% = 2.57; line 8 = 9.64. Line 6a is the three payments, 1,042.50; line 9 =
        # 1,390 + 9.64 - 1,042.50 = 357.14.
        f2220 = {"tax_year_begins": "2025-01-01", "tax_year_ends": "2025-12-31", "camt": "0",
                 "section_338_tax": "0", "line_2a": "0", "line_2b": "0", "line_2c": "0",
                 "prior_year": None, "large_corporation": False,
                 "payments": [{"date": "2025-05-15", "amount": "347.50"},
                              {"date": "2025-06-16", "amount": "347.50"},
                              {"date": "2025-09-15", "amount": "347.50"}]}
        r = p5(credits={**C0, "6a": "1042.50"}, form_2220=f2220)
        self.assertEqual((r["form_2220"]["1"], r["8"], r["9"]),
                         (D("1390.00"), D("9.64"), D("357.14")))
        with self.assertRaises(ValueError):
            p5(line8="1", form_2220=f2220)
        with self.assertRaisesRegex(ValueError, "6a"):
            p5(credits={**C0, "6a": "1000.00"}, form_2220=f2220)

    def test_domestic_hand_case(self):
        # 1.39% x 100,000 = 1,390.00; payments 1,000 -> due 390.
        r = p5(credits={**C0, "6a": "1000.00"})
        self.assertEqual((r["1"], r["5"], r["7"], r["9"], r["10"]),
                         (D("1390.00"), D("1390.00"), D("1000.00"), D("390.00"), D("0.00")))

    def test_overpayment_and_penalty(self):
        r = p5(credits={**C0, "6a": "2000.00"}, line8="10.00")
        self.assertEqual((r["9"], r["10"]), (D("0.00"), D("600.00")))

    def test_foreign_and_exempt_operating(self):
        r = p5(kind="exempt_foreign", line27b=None, part1_line12b="25000.00")
        self.assertEqual(r["1"], D("1000.00"))
        r = p5(kind="exempt_operating", line27b=None)
        self.assertEqual(r["5"], D("0.00"))

    def test_taxable_foundation_subtracts_line_4(self):
        # line 1 = 139.00; line 2 = 50; line 4 subtitle A tax = 500 -> line 5 floors at 0.
        r = p5(line27b="10000.00", line2="50.00", line4="500.00")
        self.assertEqual((r["3"], r["5"]), (D("189.00"), D("0.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 12"):
            p5(kind="exempt_foreign", part1_line12b=None)
        with self.assertRaisesRegex(ValueError, "line 2"):
            p5(kind="exempt_operating", line2="1.00")
        with self.assertRaises(ValueError):
            p5(kind="trust")
        with self.assertRaises(ValueError):
            p5(reviewed=False)


class Part9to11Tests(unittest.TestCase):
    def test_minimum_investment_return(self):
        # 1d = 5,000,000 + 200,000 + 800,000 = 6,000,000; line 2 = 500,000 -> 3 = 5,500,000;
        # 4 = 82,500; 5 = 5,417,500; 6 = 270,875.00.
        r = part9(line1a="5000000.00", line1b="200000.00", line1c="800000.00", line2="500000.00",
                  reviewed=True)
        self.assertEqual((r["1d"], r["3"], r["4"], r["5"], r["6"]),
                         (D("6000000.00"), D("5500000.00"), D("82500.00"), D("5417500.00"),
                          D("270875.00")))

    def test_part9_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            part9(line1a="100.00", line1b="0", line1c="0", line2="100.01", reviewed=True)
        with self.assertRaisesRegex(ValueError, "1.5%"):
            part9(line1a="1000.00", line1b="0", line1c="0", line2="0",
                  line4_cash_deemed="15.01", reviewed=True)
        r = part9(line1a="1000.00", line1b="0", line1c="0", line2="0",
                  line4_cash_deemed="15.00", reviewed=True)
        self.assertEqual(r["4"], D("15.00"))
        # A larger amount is allowed with the attached explanation (i990pf Line 4); a smaller one isn't.
        r = part9(line1a="1000.00", line1b="0", line1c="0", line2="0", line4_cash_deemed="40.00",
                  greater_cash_statement="Grants payable next quarter.", reviewed=True)
        self.assertEqual((r["4"], r["5"], r["6"]), (D("40.00"), D("960.00"), D("48.00")))
        with self.assertRaises(ValueError):
            part9(line1a="1000.00", line1b="0", line1c="0", line2="0", line4_cash_deemed="14.00",
                  greater_cash_statement="x", reviewed=True)
        # Short period of 73 days: 5% x 73 / 365 = 1%; 985 x 1% = 9.85.
        r = part9(line1a="1000.00", line1b="0", line1c="0", line2="0", short_period_days=73, reviewed=True)
        self.assertEqual(r["6"], D("9.85"))

    def test_distributable_amount(self):
        # 270,875 - (1,390 + 0) = 269,485; + recoveries 1,000 = 270,485; less deduction 485 = 270,000.
        r = part10(line1="270875.00", line2a="1390.00", line2b="0", line4="1000.00",
                   line6="485.00", reviewed=True)
        self.assertEqual((r["2c"], r["3"], r["5"], r["7"]),
                         (D("1390.00"), D("269485.00"), D("270485.00"), D("270000.00")))

    def test_part10_refusals(self):
        with self.assertRaises(ValueError):
            part10(line1="10.00", line2a="10.01", line2b="0", line4="0", line6="0", reviewed=True)
        with self.assertRaises(ValueError):
            part10(line1="10.00", line2a="0", line2b="0", line4="0", line6="10.01", reviewed=True)

    def test_qualifying_distributions(self):
        r = part11(line1a="250000.00", line1b="10000.00", line2="5000.00", line3a="0",
                   line3b="20000.00", reviewed=True)
        self.assertEqual(r["4"], D("285000.00"))
        with self.assertRaises(ValueError):
            part11(line1a="-1.00", line1b="0", line2="0", line3a="0", line3b="0", reviewed=True)



def _sheet(**kw):
    # Beginning: cash 10,000, stock 90,000; grants payable 5,000; net assets 95,000.
    # End: cash 12,000, stock 100,000 (FMV 130,000), equipment 20,000 less 4,000 depreciation; grants
    # payable 6,000; net assets 122,000 (without donor restrictions 100,000, with 22,000).
    q = dict(entries={"1": {"a": "10000", "b": "12000", "c": "12000"},
                      "10b": {"a": "90000", "b": "100000", "c": "130000"},
                      "14": {"a": "0", "b": "16000", "c": "16000"},
                      "18": {"a": "5000", "b": "6000"},
                      "24": {"a": "80000", "b": "100000"}, "25": {"a": "15000", "b": "22000"}},
             method="asc958", under_5000=False, gross={"14": {"gross": "20000", "less": "4000"}},
             reviewed=True)
    q.update(kw)
    return part2(**q)


class Part2to4Tests(unittest.TestCase):
    def test_balance_sheet_totals(self):
        r = _sheet()
        self.assertEqual((r["16"], r["23"], r["29"], r["30"]),
                         ({"a": D("100000.00"), "b": D("128000.00"), "c": D("158000.00")},
                          {"a": D("5000.00"), "b": D("6000.00")},
                          {"a": D("95000.00"), "b": D("122000.00")},
                          {"a": D("100000.00"), "b": D("128000.00")}))
        self.assertEqual(r["item_i"], D("158000.00"))

    def test_balance_sheet_refusals(self):
        bad = ({"entries": {"1": {"a": "1", "b": "0", "c": "0"}}},  # line 30 doesn't equal line 16
               {"method": "other"},  # lines 24 and 25 belong to ASC 958
               {"gross": {"14": {"gross": "20000", "less": "5000"}}},
               {"under_5000": True})  # column (c) on lines 1-15
        for kw in bad:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                _sheet(**kw)

    def test_under_5000_enters_only_line_16_column_c(self):
        r = part2(entries={"1": {"a": "3000", "b": "4000"}, "16": {"c": "4000"},
                           "28": {"a": "3000", "b": "4000"}},
                  method="other", under_5000=True, reviewed=True)
        self.assertEqual((r["16"]["c"], r["29"]["b"]), (D("4000.00"), D("4000.00")))

    def test_part3_ties_to_part2(self):
        # 95,000 + 20,000 (Part I line 27a) + 9,000 unrealized gain (other increase) - 2,000 = 122,000.
        sheet = _sheet()
        r = part3(part2_result=sheet, part1_result={"27a": D("20000.00")}, line3="9000", line5="2000",
                  reviewed=True)
        self.assertEqual((r["1"], r["4"], r["6"]), (D("95000.00"), D("124000.00"), D("122000.00")))
        with self.assertRaisesRegex(ValueError, "line 29 column"):
            part3(part2_result=sheet, part1_result={"27a": D("20000.00")}, line3="0", line5="0", reviewed=True)

    def test_part4_capital_gains(self):
        # Publicly traded securities: 50,000 sold, 42,000 basis plus expense: gain 8,000. Land owned on
        # 12/31/69: sold 30,000, basis 5,000, FMV that day 12,000 against adjusted basis 5,000, so (k)
        # 7,000 and (l) 18,000. A building lost 4,000. Line 2 = 22,000.
        r = part4(rows=[{"description": "publicly traded securities", "e": "50000", "f": "0", "g": "42000"},
                        {"description": "land", "how_acquired": "D", "acquired": "1965-03-01",
                         "sold": "2025-06-30", "e": "30000", "f": "0", "g": "5000",
                         "dec_31_1969": {"i": "12000", "j": "5000"}},
                        {"description": "building", "how_acquired": "P", "e": "60000", "f": "10000",
                         "g": "74000"}],
                  line3="-1500", reviewed=True)
        self.assertEqual([x["l"] for x in r["rows"]], [D("8000.00"), D("18000.00"), D("-4000.00")])
        self.assertEqual((r["2"], r["part1_line7"], r["part1_line8c"]), (D("22000.00"), D("22000.00"), D("0.00")))
        loss = part4(rows=[{"description": "stock", "e": "1000", "f": "0", "g": "3000"}], line3="0",
                     reviewed=True)
        self.assertEqual((loss["2"], loss["part1_line7"]), (D("-2000.00"), D("0.00")))
        with self.assertRaises(ValueError):
            part4(rows=[{"description": "stock", "e": "1000", "f": "0", "g": "3000",
                         "dec_31_1969": {"i": "1", "j": "0"}}], line3="0", reviewed=True)


if __name__ == "__main__":
    unittest.main()


class Part15ATests(unittest.TestCase):
    """i990pf 2025 Part XV-A: the line-by-line comparison with Part I and the line 13 worksheet."""

    def _part1(self):
        from taxora.form990pf_core import part1
        # Part I column (a): 1 = 50,000; 3 = 2,000; 4 = 12,000; 5a = 20,000 (5b net 8,000); 6a = 5,000;
        # 11 = 3,000 (1,000 program revenue + 2,000 special-event gross); line 12 = 92,000.
        return part1(entries={"1": {"a": "50000"}, "3": {"a": "2000"}, "4": {"a": "12000"}, "5a": {"a": "20000"},
                              "6a": {"a": "5000"}, "11": {"a": "3000"}}, line5b="8000", reviewed=True)

    def test_ties_and_worksheet(self):
        from taxora.form990pf_core import part15a
        rows = {"3": {"d": "2000"}, "4": {"d": "12000"}, "5b": {"d": "8000"}, "8": {"d": "5000"},
                "1a": {"e": "1000"}, "9": {"b": "500"}}
        # Line 9 is net of the 1,500 special-event expenses: 1,000 + 500 = 3,000 - 1,500. Line 12: b 500,
        # d 27,000, e 1,000; 13 = 28,500. Worksheet: 28,500 - 8,000 + 50,000 + 20,000 + 1,500 = 92,000.
        r = part15a(rows=rows, part1_result=self._part1(), special_event_expenses="1500", reviewed=True)
        self.assertEqual((r["12"], r["13"], r["worksheet"]),
                         ({"b": D("500.00"), "d": D("27000.00"), "e": D("1000.00")}, D("28500.00"), D("92000.00")))
        bad = dict(rows, **{"4": {"d": "11000"}})
        with self.assertRaisesRegex(ValueError, "Part I line 4"):
            part15a(rows=bad, part1_result=self._part1(), special_event_expenses="1500", reviewed=True)
        with self.assertRaisesRegex(ValueError, "Part I line 11"):
            part15a(rows=rows, part1_result=self._part1(), reviewed=True)
