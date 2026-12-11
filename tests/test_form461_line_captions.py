"""Form 461 lines 2-8 mapping used by the excess business loss bridge (checklist 4.11).
Captions read from references/federal/irs/2025/f461--2025.pdf (sha256 f143e18a...):
line 2 = Schedule 1 line 3; line 3 = Form 1040 line 7a; line 4 = Schedule 1 line 4;
line 5 = Schedule 1 line 5; line 6 = Schedule 1 line 6; line 8 = other business income not on lines 1-7.
Schedule C -> line 2; Schedule E / K-1 ordinary -> line 5; Form 4797 ordinary -> line 4."""
import unittest
from taxora.excess_business_loss import PART_I, ACTIVITY_LINES, KIND_LINES


class Form461Captions(unittest.TestCase):
    def test_part_i_lines(self):
        self.assertEqual(PART_I, ("2", "3", "4", "5", "6", "8"))

    def test_schedule_c_maps_to_line2(self):
        self.assertEqual(ACTIVITY_LINES["schedule_c"], "2")

    def test_schedule_e_and_k1_map_to_line5(self):
        for k in ("schedule_e_rental", "schedule_e_k1_ordinary", "schedule_e_k1_rental"):
            self.assertEqual(ACTIVITY_LINES[k], "5")

    def test_form4797_ordinary_maps_to_line4(self):
        self.assertEqual(KIND_LINES["ordinary_form4797"], "4")

    def test_other_business_income_maps_to_line8(self):
        self.assertEqual(KIND_LINES["other_business_income"], "8")


if __name__ == "__main__":
    unittest.main()
