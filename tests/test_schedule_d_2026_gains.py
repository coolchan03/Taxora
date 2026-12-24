"""2026 Schedule D gain path (f1040sd--2026.pdf Part III text, pinned 2026-12-22). Hand-checked synthetic inputs.

Printed flow used: line 16 gain -> enter on Form 1040 line 7a, go to line 17; line 17 applies only when lines 15 and
16 are both gains; otherwise skip 18-21 and go to line 22. Line 22 tax is figured with Form 1040 line 16 (LINE22_NOTE).
"""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.schedule_d_2026 import BOTH_GAINS_REFUSAL, LINE22_NOTE, schedule_d_2026


class GainPath2026(unittest.TestCase):
    def test_short_term_gain_only_is_line17_no(self):
        # Hand check: 1b 2,000; 8b 0. Line 15 is zero (not a gain), so line 17 is No; 7a = 2,000.
        r = schedule_d_2026(filing_status="single", line1b="2000")
        self.assertEqual(r["lines"]["15"], "0.00")
        self.assertEqual(r["lines"]["16"], "2000.00")
        self.assertEqual(r["questions"]["17"], "no")
        self.assertEqual(r["questions"]["21"], "skipped")
        self.assertEqual(r["lines"]["21"], "0.00")
        self.assertEqual(r["form1040_line7a"], "2000.00")
        self.assertTrue(r["line22_required"])

    def test_long_term_gain_only_is_both_gains_refused(self):
        # Hand check: 8b 3,500 gain, 1b 0; line 15 = 3,500 and line 16 = 3,500 are both gains -> line 17 Yes: refused.
        with self.assertRaises(WorkpaperError) as cm:
            schedule_d_2026(filing_status="single", line8b="3500")
        self.assertEqual(str(cm.exception), BOTH_GAINS_REFUSAL)

    def test_gain_with_line15_loss_is_line17_no(self):
        # Hand check: 1b 4,000; 8b -1,000. Line 15 = -1,000 (loss), line 16 = 3,000 gain -> line 17 No, 7a = 3,000.
        r = schedule_d_2026(filing_status="mfj", line1b="4000", line8b="-1000")
        self.assertEqual(r["lines"]["15"], "-1000.00")
        self.assertEqual(r["lines"]["16"], "3000.00")
        self.assertEqual(r["questions"]["17"], "no")
        self.assertEqual(r["form1040_line7a"], "3000.00")

    def test_carryover_turns_line15_into_gain_and_refuses(self):
        # Hand check: 8b 3,000 gain less line 14 carryover 1,000 = line 15 2,000 (gain); 1b 1,000 gain: line 16 3,000.
        # Both gains -> line 17 Yes -> refused.
        with self.assertRaises(WorkpaperError):
            schedule_d_2026(filing_status="single", line1b="1000", line8b="3000",
                            carryover={"line6": "0", "line14": "1000"})

    def test_line22_status_is_explicit_and_not_computed(self):
        r = schedule_d_2026(filing_status="single", line1b="2000", line8b="-500")
        self.assertFalse(r["tax_on_line22_computed"])
        self.assertFalse(r["line22"]["computed"])
        self.assertEqual(r["line22"]["reason"], LINE22_NOTE)

    def test_zero_result_still_reaches_line22(self):
        # Hand check: 1b 700, 8b -700: line 16 = 0, line 7a = 0, skip 17-21, go to line 22.
        r = schedule_d_2026(filing_status="hoh", line1b="700", line8b="-700")
        self.assertEqual(r["form1040_line7a"], "0.00")
        self.assertEqual(r["questions"]["17"], "skipped")
        self.assertTrue(r["line22_required"])


if __name__ == "__main__":
    unittest.main()
