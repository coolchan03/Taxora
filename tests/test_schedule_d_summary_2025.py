"""Schedule D (2025) summary rough draft: hand arithmetic from f1040sd--2025.pdf lines 7, 15, 16, 21."""
import unittest

from taxora.schedule_d_summary_2025 import ScheduleDError, summary


class ScheduleDSummary(unittest.TestCase):
    def test_net_loss_capped_at_3000(self):
        r = summary(line7="-1000.00", line15="-5000.00")
        # line 16 = -6000; line 21 = -3000 (limit); carryover needed
        self.assertEqual((r["16"], r["21"], r["form1040_line7a"], r["carryover_needed"]),
                         ("-6000.00", "-3000.00", "-3000.00", True))

    def test_small_net_loss_fully_allowed(self):
        r = summary(line7="200.00", line15="-700.00")
        self.assertEqual((r["16"], r["21"], r["carryover_needed"]), ("-500.00", "-500.00", False))

    def test_mfs_limit_1500(self):
        r = summary(line7="0.00", line15="-2000.00", filing_status="mfs")
        self.assertEqual(r["21"], "-1500.00")

    def test_net_gain_no_line21(self):
        r = summary(line7="1000.00", line15="-300.00")  # line 15 is a loss, so line 17 is No
        self.assertEqual((r["16"], r["21"]), ("700.00", "0.00"))

    def test_refusals(self):
        with self.assertRaises(ScheduleDError):
            summary(line7="100.00", line15="500.00")  # both gains: Part III not built
        with self.assertRaises(ScheduleDError):
            summary(line7="0.00", line15="0.00", line18="10.00")
        with self.assertRaises(ScheduleDError):
            summary(line7="0.00", line15="0.00", filing_status="xyz")


if __name__ == "__main__":
    unittest.main()
