"""Form 990-PF Parts V, IX, X, XI (taxora/form990pf_core.py). Synthetic values, hand-checked.
Source: f990pf--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form990pf_core import part5, part9, part10, part11, part12

C0 = {"6a": "0", "6b": "0", "6c": "0", "6d": "0"}


def p5(**kw):
    a = dict(kind="domestic", line27b="100000.00", part1_line12b=None, line2="0", line4="0",
             credits=C0, line8="0", reviewed=True)
    a.update(kw)
    return part5(**a)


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


if __name__ == "__main__":
    unittest.main()
