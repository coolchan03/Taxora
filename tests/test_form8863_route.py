"""Form 8863 line 19 -> Schedule 3 line 3; line 8 -> Form 1040 line 29 (checklist 4.4).
Sources: f8863--2025.pdf (lines 8, 19), f1040s3--2025.pdf (line 3), f1040--2025.pdf (line 29). Synthetic."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.form1040_wiring import route_form8863, WiringError


class Route8863(unittest.TestCase):
    def test_matching_amounts_route(self):
        r = {"19": "300.00", "8": "1000.00"}
        out = route_form8863(r, schedule3_line3="300.00", form1040_line29="1000.00")
        self.assertEqual(out, {"schedule3_line3": "300.00", "form1040_line29": "1000.00"})

    def test_schedule3_line3_conflict_refused(self):
        with self.assertRaises(WiringError):
            route_form8863({"19": "300.00", "8": "1000.00"}, schedule3_line3="250.00", form1040_line29="1000.00")

    def test_line29_conflict_refused(self):
        with self.assertRaises(WiringError):
            route_form8863({"19": "300.00", "8": "1000.00"}, schedule3_line3="300.00", form1040_line29="900.00")

    def test_missing_inputs_refused(self):
        with self.assertRaises(WiringError):
            route_form8863({"19": "300.00", "8": "1000.00"}, schedule3_line3=None, form1040_line29="1000.00")


if __name__ == "__main__":
    unittest.main()
