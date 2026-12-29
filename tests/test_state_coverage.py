"""Audit BUG-013: every state and DC gets one honest coverage status row; nothing is filing-ready."""
import os
import unittest
from unittest import mock

from taxora import state_coverage
from taxora.state_registry import NO_INDIVIDUAL_INCOME_TAX_2025, STATE_CODES

NO_PACKAGE = ("NV", "NH", "SD", "WY")


class StateCoverageTests(unittest.TestCase):
    def setUp(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            self.data = state_coverage.coverage(2025)
        self.rows = {row["code"]: row for row in self.data["states"]}

    def test_one_row_per_jurisdiction(self):
        self.assertEqual(len(self.data["states"]), len(STATE_CODES))
        self.assertEqual(set(self.rows), set(STATE_CODES))
        self.assertTrue(self.data["states_active"])

    def test_nothing_is_filing_ready(self):
        self.assertFalse(self.data["filing_ready"])
        self.assertIn("no state return is filing-ready", self.data["note"].lower())
        self.assertIn("no preparer sign-off", self.data["note"].lower())
        for row in self.data["states"]:
            self.assertFalse(row["filing_ready"], row["code"])
            self.assertIn(row["status"], ("built_unreviewed", "partial_unreviewed", "not_supported"))
            self.assertTrue(row["label"], row["code"])

    def test_louisiana_is_partial_and_unreviewed(self):
        la = self.rows["LA"]
        self.assertEqual(la["status"], "partial_unreviewed")
        self.assertTrue(la["active"])
        self.assertIn("not signed off", la["label"].lower())
        self.assertTrue(la["resident_return_built"])
        self.assertGreater(la["entry_forms"], 0)

    def test_other_package_states_are_built_review_copies(self):
        for code, row in self.rows.items():
            if code == "LA":
                continue
            if code in NO_PACKAGE:
                self.assertEqual(row["status"], "not_supported", code)
                self.assertFalse(row["active"], code)
                self.assertFalse(row["resident_return_built"], code)
            else:
                self.assertEqual(row["status"], "built_unreviewed", code)
                self.assertTrue(row["active"], code)
                self.assertIn("not signed off", row["label"].lower())
                self.assertTrue(row["resident_return_built"], code)

    def test_states_off_makes_every_row_inactive(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "0"}):
            data = state_coverage.coverage(2025)
        self.assertFalse(data["states_active"])
        self.assertFalse(data["filing_ready"])
        self.assertTrue(all(not row["active"] for row in data["states"]))
        self.assertTrue(all(not row["filing_ready"] for row in data["states"]))

    def test_notes_and_unverified_sources_are_reported(self):
        for code in ("WA", "NH", "NV"):
            self.assertIn(code, NO_INDIVIDUAL_INCOME_TAX_2025)
            self.assertTrue(self.rows[code]["individual_income_tax_note"], code)
        for code in ("MI",):
            self.assertTrue(self.rows[code]["unverified_sources"], code)
        for code in ("KY", "RI", "UT", "VT", "ME"):
            self.assertFalse(self.rows[code]["unverified_sources"], code)
        self.assertIsInstance(self.rows["TX"]["printing_forms"], int)


if __name__ == "__main__":
    unittest.main()
