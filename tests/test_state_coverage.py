"""Audit BUG-013: every state and DC gets one honest coverage status row; nothing is filing-ready."""
import unittest

from taxora import state_coverage
from taxora.state_registry import NO_INDIVIDUAL_INCOME_TAX_2025, STATE_CODES


class StateCoverageTests(unittest.TestCase):
    def setUp(self):
        self.data = state_coverage.coverage(2025)
        self.rows = {row["code"]: row for row in self.data["states"]}

    def test_one_row_per_jurisdiction(self):
        self.assertEqual(len(self.data["states"]), len(STATE_CODES))
        self.assertEqual(set(self.rows), set(STATE_CODES))

    def test_nothing_is_filing_ready(self):
        self.assertFalse(self.data["filing_ready"])
        self.assertIn("no state return is filing-ready", self.data["note"].lower())
        for row in self.data["states"]:
            self.assertFalse(row["filing_ready"], row["code"])
            self.assertIn(row["status"], ("partial_unreviewed", "not_supported"))
            self.assertTrue(row["label"], row["code"])

    def test_louisiana_is_partial_and_unreviewed(self):
        la = self.rows["LA"]
        self.assertEqual(la["status"], "partial_unreviewed")
        self.assertIn("not reviewed", la["label"].lower())
        self.assertGreater(la["entry_forms"], 0)

    def test_other_states_are_not_supported(self):
        for code, row in self.rows.items():
            if code != "LA":
                self.assertEqual(row["status"], "not_supported", code)
                self.assertFalse(row["active"], code)

    def test_notes_and_unverified_sources_are_reported(self):
        for code in ("WA", "NH", "NV"):
            self.assertIn(code, NO_INDIVIDUAL_INCOME_TAX_2025)
            self.assertTrue(self.rows[code]["individual_income_tax_note"], code)
        for code in ("KY", "MI", "VT", "ME", "RI", "UT"):
            self.assertTrue(self.rows[code]["unverified_sources"], code)
        self.assertIsInstance(self.rows["TX"]["printing_forms"], int)


if __name__ == "__main__":
    unittest.main()
