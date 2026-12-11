"""Form 2441 line 11 -> Schedule 3 line 2 (checklist 4.6a). Sources: f2441--2025.pdf line 11,
f1040s3--2025.pdf line 2. Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.form1040_wiring import route_form2441, WiringError


class Route2441(unittest.TestCase):
    def test_line11_routes_to_schedule3_line2(self):
        self.assertEqual(route_form2441({"11": "480.00"}, schedule3_line2="480.00"),
                         {"schedule3_line2": "480.00"})

    def test_mismatch_refused(self):
        with self.assertRaises(WiringError):
            route_form2441({"11": "480.00"}, schedule3_line2="400.00")

    def test_missing_refused(self):
        with self.assertRaises(WiringError):
            route_form2441({"11": "480.00"}, schedule3_line2=None)


if __name__ == "__main__":
    unittest.main()
