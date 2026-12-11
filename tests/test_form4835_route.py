"""Form 4835 line 32 -> Schedule E line 40 (checklist 4.1h). Sources: f4835--2025.pdf lines 32, 34c;
f1040se--2025.pdf line 40. Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.farm_rental_4835 import farm_rental_4835
from taxora.form1040_wiring import route_form4835, WiringError


class Route4835(unittest.TestCase):
    def test_income_routes_to_schedule_e_line40(self):
        r = farm_rental_4835(income={"1": "5000.00"}, expenses={"9": "1200.00"})
        self.assertEqual(r["line32"], "3800.00")
        self.assertEqual(route_form4835(r, schedule_e_line40="3800.00"), {"schedule_e_line40": "3800.00"})

    def test_income_mismatch_refused(self):
        r = farm_rental_4835(income={"1": "5000.00"}, expenses={"9": "1200.00"})
        with self.assertRaises(WiringError):
            route_form4835(r, schedule_e_line40="3000.00")

    def test_loss_requires_line34c(self):
        r = farm_rental_4835(income={"1": "1000.00"}, expenses={"9": "1500.00"})
        self.assertEqual(r["line32"], "-500.00")
        with self.assertRaises(WiringError):
            route_form4835(r, schedule_e_line40="-500.00")

    def test_loss_routes_with_line34c(self):
        r = farm_rental_4835(income={"1": "1000.00"}, expenses={"9": "1500.00"})
        out = route_form4835(r, schedule_e_line40="-500.00", line34c="-500.00")
        self.assertEqual(out["schedule_e_line40"], "-500.00")

    def test_line34c_on_income_refused(self):
        r = farm_rental_4835(income={"1": "5000.00"}, expenses={"9": "1200.00"})
        with self.assertRaises(WiringError):
            route_form4835(r, schedule_e_line40="3800.00", line34c="100.00")


if __name__ == "__main__":
    unittest.main()
