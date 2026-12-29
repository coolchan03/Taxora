"""Tax year 2024 state status: every jurisdiction is blocked_source, inactive and not filing-ready."""
import os
import unittest
from unittest import mock

from taxora import entry_states, state_2024, state_coverage
from taxora.state_registry import (
    NO_INDIVIDUAL_INCOME_TAX_2025,
    STATE_CODES,
    StateRegistryError,
    available_states,
    jurisdiction_status,
    require_jurisdiction,
)

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})


class State2024StatusTests(unittest.TestCase):
    def test_all_codes_have_a_blocked_2024_row(self):
        rows = state_2024.status_rows_2024()
        self.assertEqual([row["code"] for row in rows], list(STATE_CODES))
        for row in rows:
            self.assertEqual(row["year"], 2024)
            self.assertEqual(row["status"], "blocked_source")
            self.assertFalse(row["active"])
            self.assertFalse(row["filing_ready"])
            self.assertFalse(row["can_file"])
            self.assertFalse(row["can_efile"])
            self.assertIsNone(row["source_year"])
            self.assertIsNone(row["rules_tax_year"])
            self.assertIn("2024", row["reason"])
            self.assertTrue(row["unblock"])
            self.assertEqual(len(row["unblock"]), 4)
            if row["code"] in NO_INDIVIDUAL_INCOME_TAX_2025:
                self.assertIn("individual_income_tax_note", row)
                self.assertTrue(row["individual_income_tax_note"])
            else:
                self.assertNotIn("individual_income_tax_note", row)

    def test_new_hampshire_2024_note_does_not_say_no_interest_dividends_tax(self):
        note = state_2024.jurisdiction_status_2024("NH")["individual_income_tax_note"]
        self.assertIn("Interest and Dividends Tax", note)
        self.assertIn("periods beginning after December 31, 2024", note)
        self.assertIn("unverified", note)

    def test_unknown_code_is_refused_in_state_2024(self):
        with self.assertRaises(StateRegistryError):
            state_2024.jurisdiction_status_2024("ZZ")
        with self.assertRaises(StateRegistryError):
            state_2024.require_state_2024("ZZ")

    def test_require_state_2024_names_blocker_and_unblock_steps(self):
        with self.assertRaises(StateRegistryError) as caught:
            state_2024.require_state_2024("CA")
        text = str(caught.exception)
        self.assertIn("blocked_source", text)
        self.assertIn("2024", text)
        self.assertIn("Unblock steps", text)
        self.assertIn("SHA-256", text)
        self.assertIn("do not reuse 2025 amounts", text.lower())

    def test_registry_2024_is_blocked_for_every_code_and_never_reuses_2025(self):
        with ON:
            for code in STATE_CODES:
                info = jurisdiction_status(code, 2024)
                self.assertEqual(info["status"], "blocked_source", code)
                self.assertFalse(info["active"], code)
                self.assertFalse(info["can_file"], code)
                self.assertIsNone(info["source_year"], code)
                with self.assertRaises(StateRegistryError):
                    require_jurisdiction(code, 2024)
            self.assertEqual(available_states(2024), ())

    def test_registry_2024_refusal_names_unblock_steps(self):
        with ON:
            with self.assertRaises(StateRegistryError) as caught:
                require_jurisdiction("TX", 2024)
        text = str(caught.exception)
        self.assertIn("2024", text)
        self.assertIn("unblock", text.lower())
        self.assertIn("SHA-256", text)

    def test_2024_coverage_all_not_supported_and_zero_forms(self):
        with ON:
            data = state_coverage.coverage(2024)
        self.assertEqual(data["year"], 2024)
        self.assertFalse(data["filing_ready"])
        self.assertIn("no 2024 state package", data["note"].lower())
        self.assertIn("not filing-ready", data["note"].lower())
        self.assertEqual(len(data["states"]), len(STATE_CODES))
        for row in data["states"]:
            self.assertEqual(row["status"], "not_supported", row["code"])
            self.assertTrue(row["blocked_source"], row["code"])
            self.assertFalse(row["active"], row["code"])
            self.assertFalse(row["resident_return_built"], row["code"])
            self.assertEqual(row["entry_forms"], 0, row["code"])
            self.assertEqual(row["printing_forms"], 0, row["code"])
            self.assertFalse(row["filing_ready"], row["code"])
            self.assertIn("2024", row["label"])
            self.assertIn("2024", row["reason"])

    def test_coverage_2024_keeps_no_income_tax_notes(self):
        with ON:
            rows = {row["code"]: row for row in state_coverage.coverage(2024)["states"]}
        for code in NO_INDIVIDUAL_INCOME_TAX_2025:
            self.assertTrue(rows[code]["individual_income_tax_note"], code)
        self.assertEqual(rows["OH"]["individual_income_tax_note"], "")

    def test_review_saved_2024_refuses_every_form_with_2024_message(self):
        drafts = {key: {} for key in entry_states.FORMS}
        rows = entry_states.review_saved(drafts, 2024)
        self.assertEqual(len(rows), len(drafts))
        for record in rows.values():
            self.assertEqual(record["tax_year"], 2024)
            self.assertEqual(record["status"], "blocked")
            self.assertIsNone(record["result"])
            self.assertFalse(record["can_finalize"])
            self.assertFalse(record["can_file"])
            self.assertFalse(record["can_efile"])
            self.assertEqual(record["diagnostics"][0].severity, "blocker")
            self.assertIn("No 2024 state package", record["diagnostics"][0].message)
            self.assertIn("not reused for 2024", record["diagnostics"][0].message)

    def test_2025_spot_checks_stay_unchanged(self):
        with ON:
            self.assertEqual(jurisdiction_status("TX", 2025)["status"], "built")
            self.assertEqual(jurisdiction_status("MS", 2025)["status"], "built")
            self.assertEqual(jurisdiction_status("LA", 2025)["status"], "partial")
            self.assertEqual(jurisdiction_status("CA", 2025)["status"], "built")
            self.assertEqual(jurisdiction_status("NV", 2025)["status"], "unsupported")
            self.assertEqual(jurisdiction_status("CA", 2023)["status"], "unsupported")
            self.assertEqual(available_states(2025)[:2], ("AL", "AK"))
            self.assertIn("LA", available_states(2025))
        rows = entry_states.review_saved({"CA 540": {}}, 2025)
        self.assertEqual(rows["CA 540"]["tax_year"], 2025)
        self.assertNotIn("No 2024 state package", rows["CA 540"]["diagnostics"][0].message)


if __name__ == "__main__":
    unittest.main()
