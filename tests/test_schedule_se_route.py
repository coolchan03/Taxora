"""Schedule SE lines 12/13 reconcile to the digest-bound employment-tax workpaper and route to
Schedule 2 line 4 and Schedule 1 line 15 (checklist 4.1f). Sources: f1040sse--2025.pdf (lines 12, 13),
f1040s1--2025.pdf (line 15), f1040s2--2025.pdf (line 4). Fixtures are the payroll tests' synthetic ones."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.individual_payroll import calculate, digest
from taxora.form1040_wiring import route_schedule_se, WiringError
from test_individual_payroll import req, a, w, ret


def _payroll():
    d = req(aa=[a("c", "p1", "100000")])
    return calculate(d, digest(d))


class ScheduleSERoute(unittest.TestCase):
    def test_routes_matching_amounts(self):
        r = _payroll()
        out = route_schedule_se(r, schedule1_15=ret(r, "schedule1.15"), schedule2_4=ret(r, "schedule2.4"))
        self.assertEqual(out["schedule2_line4"], ret(r, "schedule2.4"))
        self.assertEqual(out["schedule1_line15"], ret(r, "schedule1.15"))

    def test_schedule1_15_mismatch_refused(self):
        r = _payroll()
        with self.assertRaises(WiringError):
            route_schedule_se(r, schedule1_15="1.00", schedule2_4=ret(r, "schedule2.4"))

    def test_schedule2_4_mismatch_refused(self):
        r = _payroll()
        with self.assertRaises(WiringError):
            route_schedule_se(r, schedule1_15=ret(r, "schedule1.15"), schedule2_4="1.00")

    def test_undigested_workpaper_refused(self):
        r = dict(_payroll())
        r["input_digest"] = None
        with self.assertRaises(WiringError):
            route_schedule_se(r, schedule1_15="0.00", schedule2_4="0.00")


if __name__ == "__main__":
    unittest.main()
