"""Schedule B lines 4 and 6 route to Form 1040 lines 2b and 3b (checklist 4.1d).
Source: f1040sb--2025.pdf (lines 4 and 6), f1040--2025.pdf page 1 (lines 2b, 3b). Synthetic values."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from taxora.schedule_b import schedule_b
from taxora.form1040_wiring import route_schedule_b, WiringError


def _sb(interest=(("bank", "1200.00"),), excludable="0.00", dividends=(("fund", "800.00"),)):
    return schedule_b(interest=list(interest), excludable=excludable, dividends=list(dividends),
                      part3=None)


class ScheduleBRoute(unittest.TestCase):
    def test_lines_route_to_2b_and_3b(self):
        out = route_schedule_b(_sb(), {"2b": "1200.00", "3b": "800.00"})
        self.assertEqual(out, {"2b": "1200.00", "3b": "800.00"})

    def test_excludable_interest_reduces_line_2b(self):
        sb = _sb(excludable="200.00")
        out = route_schedule_b(sb, {"2b": "1000.00", "3b": "800.00"})
        self.assertEqual(out["2b"], "1000.00")

    def test_conflict_with_reviewed_income_refused(self):
        with self.assertRaises(WiringError):
            route_schedule_b(_sb(), {"2b": "1300.00", "3b": "800.00"})

    def test_missing_income_line_refused(self):
        with self.assertRaises(WiringError):
            route_schedule_b(_sb(), {"2b": "1200.00"})

    def test_over_1500_requires_part3(self):
        from taxora.schedule_b import ScheduleBError
        with self.assertRaises(ScheduleBError):
            schedule_b(interest=[("bank", "1600.00")], excludable="0.00", dividends=[], part3=None)


if __name__ == "__main__":
    unittest.main()
