"""Blocking-diagnostic gate (TAXORA_REMAINING item 2.1). A blocker stops print or export;
warnings and info do not. Source: none (internal control); line references come from each form."""
import unittest
from taxora.diagnostics import make, blockers, require_clear, DiagnosticError


class BlockingGate(unittest.TestCase):
    def test_warning_and_info_do_not_block(self):
        ds = [make("warning", "1040", "1a", "Check wages.", "Review W-2."),
              make("info", "1040", "24", "Estimate.", "None.")]
        self.assertEqual(blockers(ds), ())
        require_clear(ds)  # no exception

    def test_blocker_refuses_print(self):
        ds = [make("warning", "1040", "1a", "Check wages.", "Review W-2."),
              make("blocker", "Schedule 1", "10", "Rental does not tie.", "Enter line 10 from Schedule E.")]
        self.assertEqual(len(blockers(ds)), 1)
        with self.assertRaises(DiagnosticError) as cm:
            require_clear(ds)
        self.assertIn("Schedule 1 line 10", str(cm.exception))

    def test_non_diagnostic_refused(self):
        with self.assertRaises(ValueError):
            blockers(["not a diagnostic"])

    def test_empty_is_clear(self):
        require_clear([])


if __name__ == "__main__":
    unittest.main()
