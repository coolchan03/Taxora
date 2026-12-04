"""Schedule L end-of-year tie-out. Synthetic amounts only."""
import unittest

from taxora.schedule_l import tie_out


class ScheduleLTests(unittest.TestCase):
    def test_balanced_schedule_has_no_diagnostics(self):
        ok, diags = tie_out({"cash": "1000.00"}, {"ap": "400.00"}, {"stock": "600.00"})
        self.assertTrue(ok)
        self.assertEqual(diags, [])

    def test_mismatch_names_lines_and_difference(self):
        ok, diags = tie_out({"cash": "1200.00"}, {"ap": "1150.00"}, {})
        self.assertFalse(ok)
        self.assertEqual(len(diags), 1)
        d = diags[0]
        self.assertEqual(d.form, "Schedule L")
        self.assertEqual(d.line, "14 / 27")
        self.assertIn("difference 50.00", d.message)
        self.assertTrue(d.fix)


if __name__ == "__main__":
    unittest.main()
