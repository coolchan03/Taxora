"""Schedule M-3 (Form 1120) Part II lines 1-25 row keys and sign rules. Synthetic amounts only.

Sources:
  - Form: references/federal/irs/2025/f1120sm3-2025.pdf, Schedule M-3 (Form 1120) Rev. December 2019
    (IRS current revision f1120sm3.pdf; no newer 2025 revision exists).
  - Instructions: references/federal/irs/2025/i1120sm3--2025.pdf, Rev. 6-2025.
    Line 26: "Combine lines 1 through 25 and enter the total on line 26."
    Line 27: "report ... the negative of the amounts reported on Part III, line 39 ... Report positive
    amounts as negative and negative amounts as positive."
"""
import unittest
from decimal import Decimal

from taxora.schedule_m3_part23 import PART2_ROWS, part2_totals

# Row keys transcribed from the Rev. 12-2019 form text: lines 1-22, 23a-g, 24, 25.
FORM_PART2_KEYS = [str(i) for i in range(1, 23)] + ["23a", "23b", "23c", "23d", "23e", "23f", "23g", "24", "25"]
COLS = {c: "0.00" for c in "abcd"}


class PartIIRowCaptionTests(unittest.TestCase):
    def test_row_keys_match_form_lines_1_through_25(self):
        self.assertEqual(PART2_ROWS, FORM_PART2_KEYS)

    def test_line27_is_negative_of_part3_line39_per_column(self):
        rows = {"1": {"a": "100.00", "b": "0.00", "c": "0.00", "d": "100.00"}}
        part3 = {"1": {"a": "40.00", "b": "-10.00", "c": "0.00", "d": "30.00"}}
        out = part2_totals(rows, part3)
        self.assertEqual(out["27"]["a"], Decimal("-40.00"))
        self.assertEqual(out["27"]["b"], Decimal("10.00"))
        self.assertEqual(out["30"]["a"], Decimal("60.00"))


if __name__ == "__main__":
    unittest.main()
