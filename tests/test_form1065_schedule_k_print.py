"""Schedule K print and the Analysis of Net Income (Loss) (synthetic)."""
import unittest
from decimal import Decimal

from taxora.form1065_print import render_text
from taxora.form1065_schedule_k_print import CAPTIONS, analysis, render_analysis, schedule_k

ZERO_COLS = {c: "0.00" for c in ("corporate", "individual_active", "individual_passive", "partnership",
                                 "exempt_organization", "nominee_other")}


def full(**kw):
    a = {k: "0.00" for k in CAPTIONS}
    a.update(kw)
    return a


class ScheduleK(unittest.TestCase):
    def test_subtotals_and_analysis(self):
        m = schedule_k(full(**{"1": "10000.00", "3a": "500.00", "3b": "200.00", "3c": None, "4a": "1000.00",
                               "4b": "500.00", "4c": None, "6a": "300.00", "6b": "200.00", "9a": "50.00",
                               "9c": "20.00", "12": "100.00", "13a": "40.00", "21": "10.00"}))
        self.assertEqual(m["values"]["3c"], Decimal("300.00"))
        self.assertEqual(m["values"]["4c"], Decimal("1500.00"))
        self.assertTrue(m["print"].complete)
        # 10,000 + 300 + 1,500 + 300 + 50 - 100 - 40 - 10 = 12,000 (6b and 9c not added again).
        a = analysis(m, {"general": dict(ZERO_COLS, individual_active="12000.00"), "limited": ZERO_COLS})
        self.assertEqual(a["line1"], Decimal("12000.00"))
        self.assertIn("(vi) Nominee/Other", render_analysis(a))
        self.assertIn("Ordinary business income (loss) (page 1, line 23)", render_text(m["print"]))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            schedule_k(full(**{"3a": "5.00", "3b": "1.00", "3c": "5.00"}))
        with self.assertRaises(ValueError):
            schedule_k(full(**{"11": "5.00"}))
        with self.assertRaises(ValueError):
            schedule_k(full(), checkboxes={"16a": True, "16b": True})
        m = schedule_k(full(**{"1": "5.00"}))
        with self.assertRaises(ValueError):
            analysis(m, {"general": ZERO_COLS, "limited": ZERO_COLS})
        with self.assertRaises(ValueError):
            analysis(schedule_k(full(**{"6c": "1.00"})), {"general": ZERO_COLS, "limited": ZERO_COLS})

    def test_typed_line_and_missing(self):
        a = full(**{"11": "5.00"})
        del a["20c"]
        m = schedule_k(a, types={"11": "Other portfolio income"})
        self.assertIn("Type: Other portfolio income", render_text(m["print"]))
        self.assertFalse(m["print"].complete)


if __name__ == "__main__":
    unittest.main()
