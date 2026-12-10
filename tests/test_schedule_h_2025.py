"""Schedule H (2025) rough draft: hand arithmetic from the printed rates in f1040sh--2025.pdf."""
import unittest

from taxora.schedule_h_2025 import ScheduleHError, household_employment as h


class ScheduleHDraft(unittest.TestCase):
    def test_section_a_taxes_and_line8(self):
        # wages 10,000: SS 1,240.00; Medicare 290.00; Additional Medicare 0 (5 = 0); withheld 0
        r = h(line1_ss_wages="10000.00", line3_medicare_wages="10000.00")
        self.assertEqual((r["2"], r["4"], r["8"]), ("1240.00", "290.00", "1530.00"))

    def test_additional_medicare_and_withholding(self):
        r = h(line1_ss_wages="0.00", line3_medicare_wages="250000.00", line5_addl_medicare_wages="50000.00",
              line7_withheld="100.00")
        # line 4 = 7,250.00; line 6 = 450.00; line 8 = 7,250 + 450 + 100 = 7,800.00
        self.assertEqual((r["4"], r["6"], r["8"]), ("7250.00", "450.00", "7800.00"))

    def test_futa_simple_path_and_line26(self):
        # line 15 = 7,000 -> line 16 = 42.00; line 25 = line 8 (1,530) -> line 26 = 1,572.00
        r = h(line1_ss_wages="10000.00", line3_medicare_wages="10000.00", line15_futa_wages="7000.00")
        self.assertEqual((r["16"], r["25"], r["26"]), ("42.00", "1530.00", "1572.00"))

    def test_line_c_yes_zeroes_line25(self):
        r = h(line1_ss_wages="10000.00", line3_medicare_wages="10000.00", line15_futa_wages="7000.00",
              line_c_yes_no_tax_on_line8=True)
        self.assertEqual((r["25"], r["26"]), ("0.00", "42.00"))

    def test_refusals(self):
        with self.assertRaises(ScheduleHError):
            h(line1_ss_wages="0", line3_medicare_wages="0", line9_threshold_yes=True)
        with self.assertRaises(ScheduleHError):
            h(line1_ss_wages="0", line3_medicare_wages="0", section_b_needed=True)
        with self.assertRaises(ScheduleHError):
            h(line1_ss_wages="-1", line3_medicare_wages="0")


if __name__ == "__main__":
    unittest.main()
