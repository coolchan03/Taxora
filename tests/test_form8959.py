"""Form 8959 (2025) hand-checked cases. Source: f8959--2025.pdf lines 1-24
(thresholds $250,000 MFJ, $125,000 MFS, $200,000 others; 0.9%; 1.45% on line 21)."""
import unittest
from taxora.form8959 import form8959
from taxora.individual_payroll import WorkpaperError, form8959 as payroll_8959, cents, usd


class Form8959Tests(unittest.TestCase):
    def test_mfj_wages_tips_8919_and_se(self):
        r = form8959("mfj", medicare_wages="240000", unreported_tips="5000",
                     form8919_wages="10000", se_income="30000", medicare_withheld="3525")
        l = r["lines"]
        # line 4 255,000 - 250,000 = 5,000 x 0.9% = 45; line 11 = 0 so all 30,000 SE is taxed.
        self.assertEqual((l["4"], l["6"], l["7"]), ("255000.00", "5000.00", "45.00"))
        self.assertEqual((l["11"], l["12"], l["13"]), ("0.00", "30000.00", "270.00"))
        self.assertEqual(l["18"], "315.00")
        # 240,000 x 1.45% = 3,480 regular; 3,525 withheld leaves 45 additional.
        self.assertEqual((l["21"], l["22"], l["24"]), ("3480.00", "45.00", "45.00"))
        self.assertEqual(r["line_candidates"], {"schedule2.11": "315.00",
                         "1040.25c.additional_medicare_component": "45.00"})
        self.assertTrue(r["required"])

    def test_single_se_uses_threshold_left_after_wages(self):
        l = form8959("single", medicare_wages="150000", se_income="80000")["lines"]
        self.assertEqual((l["7"], l["11"], l["12"], l["13"], l["18"]),
                         ("0.00", "50000.00", "30000.00", "270.00", "270.00"))

    def test_mfs_rrta_part_iii(self):
        r = form8959("mfs", rrta_compensation="130000", rrta_additional_withheld="45")
        l = r["lines"]
        self.assertEqual((l["15"], l["16"], l["17"], l["18"], l["24"]),
                         ("125000.00", "5000.00", "45.00", "45.00", "45.00"))

    def test_se_loss_and_below_threshold(self):
        r = form8959("hoh", medicare_wages="90000", se_income="-5000", medicare_withheld="1305")
        self.assertEqual(r["lines"]["8"], "0.00")
        self.assertEqual(r["lines"]["18"], "0.00")
        self.assertFalse(r["required"])

    def test_cent_rounding_half_up(self):
        # 1.11 x 0.009 = 0.00999 -> 0.01
        self.assertEqual(form8959("single", medicare_wages="200001.11")["lines"]["7"], "0.01")

    def test_agrees_with_reviewed_payroll_path(self):
        for status, wages, se, wh in (("single", "210000", "15000", "3200"),
                                      ("mfj", "180000", "120000", "2610"),
                                      ("mfs", "125000.50", "0", "1812.51")):
            mine = form8959(status, medicare_wages=wages, se_income=se, medicare_withheld=wh)
            theirs, required, _ = payroll_8959(status, cents(wages), cents(se), cents(wh))
            self.assertEqual(mine["lines"], {str(k): usd(n) for k, n in theirs.items()})
            self.assertEqual(mine["required"], required)

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            form8959("widow", medicare_wages="1")
        with self.assertRaises(WorkpaperError):
            form8959("single", box12="1")
        with self.assertRaises(WorkpaperError):
            form8959("single", medicare_wages="-1")


if __name__ == "__main__":
    unittest.main()
