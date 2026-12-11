"""Schedule C line 31 -> Schedule 1 line 3; Schedule E line 41 -> Schedule 1 line 5; Schedule 1 line 10
-> Form 1040 line 8 (checklist 4.1e). Sources: f1040s1--2025.pdf (lines 3, 5, 10), f1040sc--2025.pdf
(line 31), f1040se--2025.pdf (line 41 = 26, 32, 37, 39, 40). Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.schedule_e import schedule_e_total
from taxora.form1040_wiring import route_schedule1_business_rental, WiringError


def _e(line26="500.00", line39="0.00", line40="0.00"):
    return schedule_e_total(part1=dict(line26=line26), partnerships=[], estates_trusts=[],
                            farm_4835_line32=line40, remic_line39=line39)


class Route(unittest.TestCase):
    def test_line41_includes_line39(self):
        self.assertEqual(_e(line26="500.00", line39="250.00")["line41"], "750.00")

    def test_line41_includes_line40(self):
        self.assertEqual(_e(line26="500.00", line40="100.00")["line41"], "600.00")

    def test_routes_c_and_e_to_schedule1(self):
        c = {"line31": "1000.00"}
        e = _e(line26="500.00")
        out = route_schedule1_business_rental(schedule_c=c, schedule_e=e,
                                              schedule1_income={"3": "1000.00", "5": "500.00"},
                                              form1040_line8="1500.00")
        self.assertEqual(out["form1040_line8"], "1500.00")

    def test_line10_includes_line9_other_income(self):
        out = route_schedule1_business_rental(schedule_c={"line31": "1000.00"}, schedule_e=_e(line26="500.00"),
                                              schedule1_income={"3": "1000.00", "5": "500.00", "8a": "200.00"},
                                              form1040_line8="1700.00")
        self.assertEqual(out["form1040_line8"], "1700.00")

    def test_schedule1_line3_conflict_refused(self):
        with self.assertRaises(WiringError):
            route_schedule1_business_rental(schedule_c={"line31": "1000.00"}, schedule_e=_e(),
                                            schedule1_income={"3": "900.00", "5": "500.00"})

    def test_line8_mismatch_refused(self):
        with self.assertRaises(WiringError):
            route_schedule1_business_rental(schedule_c={"line31": "1000.00"}, schedule_e=_e(),
                                            schedule1_income={"3": "1000.00", "5": "500.00"},
                                            form1040_line8="1400.00")

    def test_missing_schedule1_line5_refused(self):
        with self.assertRaises(WiringError):
            route_schedule1_business_rental(schedule_c={"line31": "1000.00"}, schedule_e=_e(),
                                            schedule1_income={"3": "1000.00"})


if __name__ == "__main__":
    unittest.main()
