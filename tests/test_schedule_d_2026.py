"""2026 Schedule D lines 1a-16 and 21 (synthetic inputs; hand-checked). Pinned: f1040sd--2026.pdf only."""
import json
import unittest
from pathlib import Path

from taxora.individual_payroll import WorkpaperError
from taxora.schedule_d_2026 import (BOTH_GAINS_REFUSAL, SCHEDULE_D_2026_REFUSAL, schedule_d_2026)

ROOT = Path(__file__).resolve().parents[1]


class ScheduleD2026Test(unittest.TestCase):
    def test_loss_at_limit_single(self):
        # Hand check: 1b -1,000 + 8b -4,000 = line 16 -5,000 -> line 21 smaller of 5,000 or 3,000 = -3,000.
        r = schedule_d_2026(filing_status="single", line1b="-1000", line8b="-4000")
        self.assertEqual(r["lines"]["7"], "-1000.00")
        self.assertEqual(r["lines"]["15"], "-4000.00")
        self.assertEqual(r["lines"]["16"], "-5000.00")
        self.assertEqual(r["lines"]["21"], "-3000.00")
        self.assertEqual(r["form1040_line7a"], "-3000.00")
        self.assertTrue(r["carryover_worksheet_required"])
        self.assertFalse(r["tax_on_line22_computed"])

    def test_loss_under_limit_no_carryover_flag(self):
        # Hand check: -2,000 - 500 = -2,500, under $3,000, so the whole loss is line 21.
        r = schedule_d_2026(filing_status="mfj", line1b="-2000", line8b="-500")
        self.assertEqual(r["form1040_line7a"], "-2500.00")
        self.assertFalse(r["carryover_worksheet_required"])

    def test_mfs_loss_limit_is_1500(self):
        # Hand check: -5,000 total, married filing separately limit 1,500.
        r = schedule_d_2026(filing_status="mfs", line1b="-2000", line8b="-3000")
        self.assertEqual(r["form1040_line7a"], "-1500.00")
        self.assertTrue(r["carryover_worksheet_required"])

    def test_gain_with_long_term_loss_goes_to_line_22(self):
        # Hand check: 1b 2,000 gain, 8b -500 loss: line 7 = 2,000, line 15 = -500, line 16 = 1,500 (line 17 No).
        r = schedule_d_2026(filing_status="single", line1b="2000", line8b="-500")
        self.assertEqual(r["lines"]["16"], "1500.00")
        self.assertEqual(r["questions"]["17"], "no")
        self.assertEqual(r["form1040_line7a"], "1500.00")
        self.assertTrue(r["line22_required"])

    def test_zero_net_result(self):
        # Hand check: 1,000 - 1,000 = 0 on line 16; 7a is zero.
        r = schedule_d_2026(filing_status="single", line1b="1000", line8b="-1000")
        self.assertEqual(r["lines"]["16"], "0.00")
        self.assertEqual(r["form1040_line7a"], "0.00")

    def test_both_gains_is_refused(self):
        # Hand check: 1b -1,000 loss, 8b 5,000 gain -> line 7 -1,000, line 15 5,000, line 16 4,000.
        # Lines 15 and 16 are both gains, so lines 18-20 need unpinned worksheets: refuse.
        with self.assertRaises(WorkpaperError) as cm:
            schedule_d_2026(filing_status="single", line1b="-1000", line8b="5000")
        self.assertEqual(str(cm.exception), BOTH_GAINS_REFUSAL)

    def test_carryover_line6_reduces_short_term(self):
        # Hand check: 1b 1,000 gain less line 6 carryover 2,000 = line 7 -1,000; line 16 -1,000, line 21 -1,000.
        r = schedule_d_2026(filing_status="single", line1b="1000", carryover={"line6": "2000", "line14": "0"})
        self.assertEqual(r["lines"]["7"], "-1000.00")
        self.assertEqual(r["lines"]["6"], "-2000.00")
        self.assertEqual(r["form1040_line7a"], "-1000.00")

    def test_carryover_line14_reduces_long_term(self):
        # Hand check: 8b 500 gain less line 14 carryover 800 = line 15 -300; line 16 -300.
        r = schedule_d_2026(filing_status="hoh", line8b="500", carryover={"line6": "0", "line14": "800"})
        self.assertEqual(r["lines"]["15"], "-300.00")
        self.assertEqual(r["lines"]["14"], "-800.00")
        self.assertEqual(r["form1040_line7a"], "-300.00")

    def test_negative_carryover_refused(self):
        with self.assertRaises(WorkpaperError):
            schedule_d_2026(filing_status="single", carryover={"line6": "-5", "line14": "0"})

    def test_carryover_keys_required(self):
        with self.assertRaises(WorkpaperError):
            schedule_d_2026(filing_status="single", carryover={"line6": "0"})

    def test_bad_filing_status_refused(self):
        with self.assertRaises(WorkpaperError):
            schedule_d_2026(filing_status="dependent", line1b="1")

    def test_bad_amount_refused(self):
        with self.assertRaises(WorkpaperError):
            schedule_d_2026(filing_status="single", line1b="12.345")

    def test_guard_text_names_unpinned_sources(self):
        for name in ("f8949--2026.pdf", "i1040sd--2026.pdf", "Schedule D Tax Worksheet"):
            self.assertIn(name, SCHEDULE_D_2026_REFUSAL)

    def test_pins_match_source_manifest(self):
        pins = json.loads((ROOT / "data" / "irs-2026-pdf-sha256.json").read_text())
        names = {f["file"]: f["sha256"] for f in pins["files"]}
        self.assertEqual(names["f1040sd--2026.pdf"],
                         "740d5abb79630ef1ef30e2b199e53685b666f9ec8aaf3137b221204eca6d0f9e")
        self.assertNotIn("f8949--2026.pdf", names)
        self.assertNotIn("i1040sd--2026.pdf", names)


if __name__ == "__main__":
    unittest.main()
