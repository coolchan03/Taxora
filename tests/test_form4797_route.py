"""Form 4797 line 18b -> Schedule 1 line 4; nonzero line 9 must match Schedule D line 11 (checklist 4.1g).
Sources: f4797--2025.pdf (lines 9, 18b), f1040sd--2025.pdf (line 11), f1040s1--2025.pdf (line 4).
Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.form4797 import form4797
from taxora.form1040_wiring import route_form4797, WiringError


def _gain():
    return form4797(part1=[dict(proceeds="10000.00", cost="6000.00", depreciation="1000.00")])


class Route4797(unittest.TestCase):
    def test_line9_matches_schedule_d_line11(self):
        r = _gain()
        self.assertEqual(r["lines"]["9"], "5000.00")
        out = route_form4797(r, schedule_d_line11="5000.00", schedule1_line4=r["lines"]["18b"])
        self.assertEqual(out["schedule_d_line11"], "5000.00")

    def test_schedule_d_mismatch_refused(self):
        with self.assertRaises(WiringError):
            route_form4797(_gain(), schedule_d_line11="4000.00", schedule1_line4="5000.00")

    def test_zero_line9_requires_zero_schedule_d(self):
        r = form4797(part1=[])
        with self.assertRaises(WiringError):
            route_form4797(r, schedule_d_line11="100.00", schedule1_line4="0.00")

    def test_schedule1_line4_mismatch_refused(self):
        with self.assertRaises(WiringError):
            route_form4797(_gain(), schedule_d_line11="5000.00", schedule1_line4="4999.00")


if __name__ == "__main__":
    unittest.main()
