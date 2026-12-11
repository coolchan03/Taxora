"""Item 14 draft: Form 461 line 16 excess to Schedule 1 line 8p and Form 1040 line 8.
Source: f461--2025.pdf line 16; f1040s1--2025.pdf lines 8, 10."""
import unittest
from taxora.form1040_wiring import route_form461, WiringError


class Form461Route(unittest.TestCase):
    def test_excess_routes_to_line8p_and_line8(self):
        r = route_form461({"schedule1_line8p_candidate": "5000.00"},
                          schedule1_income={"3": "20000.00", "5": "0.00", "8p": "5000.00"},
                          form1040_line8="25000.00")
        self.assertEqual(r["schedule1_line8p"], "5000.00")
        self.assertEqual(r["form1040_line8"], "25000.00")

    def test_line8p_must_match_excess(self):
        with self.assertRaises(WiringError):
            route_form461({"schedule1_line8p_candidate": "5000.00"},
                          schedule1_income={"3": "20000.00", "8p": "4000.00"})

    def test_line8_must_reconcile(self):
        with self.assertRaises(WiringError):
            route_form461({"schedule1_line8p_candidate": "5000.00"},
                          schedule1_income={"3": "20000.00", "8p": "5000.00"},
                          form1040_line8="20000.00")

    def test_zero_excess_zero_line8p(self):
        r = route_form461({"schedule1_line8p_candidate": "0.00"},
                          schedule1_income={"3": "20000.00", "8p": "0.00"})
        self.assertEqual(r["form1040_line8"], "20000.00")


if __name__ == "__main__":
    unittest.main()
