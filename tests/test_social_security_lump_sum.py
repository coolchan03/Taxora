"""Social Security lump-sum Worksheets 2, 3, 4 (Publication 915, 2025; checklist 4.6).
Source: references/federal/irs/2025/p915--2025.pdf (pages 13-15 filled-in examples, 17-19 blank worksheets).
Each test states its hand arithmetic."""
import unittest
from taxora.social_security_lump_sum import (worksheet2, worksheet3, worksheet4, LumpSumError)


class Worksheet2(unittest.TestCase):
    def test_printed_example_yields_zero(self):
        # Publication 915 page 13 example (earlier year 2024, single): line 1 = 2,000; line 2 = 1,000;
        # line 6 = 24,000; line 8 = 24,000; line 9 = 25,000; line 8 is not more than line 9 -> line 21 = -0-.
        self.assertEqual(worksheet2(lump_total="2000.00", agi="23000.00", status="single",
                                    prior_taxable="0.00"), "0.00")

    def test_hand_trace_above_base(self):
        # line 1 = 60,000; line 2 = 30,000; line 6 = line 8 = 30,000; line 10 = 5,000; line 11 = 9,000;
        # line 12 = 0; line 13 = 5,000; line 14 = 2,500; line 15 = min(30,000, 2,500) = 2,500;
        # line 16 = 0; line 17 = 2,500; line 18 = 85% x 60,000 = 51,000; line 19 = 2,500; line 21 = 2,500.
        self.assertEqual(worksheet2(lump_total="60000.00", agi="0.00", status="single",
                                    prior_taxable="0.00"), "2500.00")

    def test_prior_taxable_subtracted(self):
        self.assertEqual(worksheet2(lump_total="60000.00", agi="0.00", status="single",
                                    prior_taxable="1000.00"), "1500.00")

    def test_lump_zero_or_less_is_zero(self):
        self.assertEqual(worksheet2(lump_total="0.00", agi="0.00", status="single", prior_taxable="0.00"), "0.00")

    def test_mfs_living_with_spouse_refused(self):
        with self.assertRaises(LumpSumError):
            worksheet2(lump_total="60000.00", agi="0.00", status="mfs", prior_taxable="0.00")

    def test_negative_input_refused(self):
        with self.assertRaises(LumpSumError):
            worksheet2(lump_total="60000.00", agi="-1.00", status="single", prior_taxable="0.00")


class Worksheet3(unittest.TestCase):
    def test_hand_trace_before_1994(self):
        # line 1 = 80,000; line 2 = 40,000; line 6 = line 8 = 40,000; line 10 = 15,000; line 11 = 7,500;
        # line 12 = min(40,000, 7,500) = 7,500; line 14 = 7,500 - 0.
        self.assertEqual(worksheet3(lump_total="80000.00", agi="0.00", status="single",
                                    prior_taxable="0.00"), "7500.00")

    def test_below_base_is_zero(self):
        self.assertEqual(worksheet3(lump_total="10000.00", agi="0.00", status="single",
                                    prior_taxable="0.00"), "0.00")

    def test_mfj_base_is_32000(self):
        # line 1 = 80,000; line 2 = 40,000; line 8 = 40,000 > 32,000; line 10 = 8,000; line 11 = 4,000 -> 4,000.
        self.assertEqual(worksheet3(lump_total="80000.00", agi="0.00", status="mfj",
                                    prior_taxable="0.00"), "4000.00")


class Worksheet4(unittest.TestCase):
    def test_printed_example_line21(self):
        # Publication 915 page 14 (Terry Jackson, 2025): line 1 = 9,000; line 2 = 4,500;
        # line 3 = 25,500; line 6 = 30,000; line 8 = 30,000; line 9 = 25,000; line 10 = 5,000;
        # line 11 = 9,000; line 12 = 0; line 13 = 5,000; line 14 = 2,500; line 15 = 2,500;
        # line 17 = 2,500; line 18 = 7,650; line 19 = 2,500; line 20 = 0; line 21 = 2,500.
        r = worksheet4(box5_total="9000.00", lump_prior_years="0.00", w1_line3="25500.00",
                       w1_line4="0.00", w1_line5="0.00", w1_line7="0.00", status="single",
                       w1_line19="10000.00", earlier_totals="0.00")
        self.assertEqual((r["line1"], r["line19"], r["line21"]), ("9000.00", "2500.00", "2500.00"))
        self.assertEqual(r["form1040_line6a"], "9000.00")
        self.assertEqual(r["form1040_line6b"], "2500.00")
        self.assertTrue(r["elect"])

    def test_no_election_when_line21_not_smaller(self):
        r = worksheet4(box5_total="9000.00", lump_prior_years="0.00", w1_line3="25500.00",
                       w1_line4="0.00", w1_line5="0.00", w1_line7="0.00", status="single",
                       w1_line19="1000.00", earlier_totals="0.00")
        self.assertFalse(r["elect"])
        self.assertNotIn("form1040_line6b", r)

    def test_earlier_year_totals_added_to_line21(self):
        r = worksheet4(box5_total="9000.00", lump_prior_years="0.00", w1_line3="25500.00",
                       w1_line4="0.00", w1_line5="0.00", w1_line7="0.00", status="single",
                       w1_line19="10000.00", earlier_totals="700.00")
        self.assertEqual(r["line21"], "3200.00")

    def test_lump_prior_years_reduce_line1(self):
        r = worksheet4(box5_total="9000.00", lump_prior_years="9000.00", w1_line3="25500.00",
                       w1_line4="0.00", w1_line5="0.00", w1_line7="0.00", status="single",
                       w1_line19="10000.00", earlier_totals="0.00")
        self.assertEqual((r["line1"], r["line19"], r["line21"]), ("0.00", "0.00", "0.00"))

    def test_mfs_living_with_spouse_refused(self):
        with self.assertRaises(LumpSumError):
            worksheet4(box5_total="9000.00", lump_prior_years="0.00", w1_line3="0.00", w1_line4="0.00",
                       w1_line5="0.00", w1_line7="0.00", status="mfs", w1_line19="0.00", earlier_totals="0.00")


if __name__ == "__main__":
    unittest.main()
