import os
import unittest
from unittest import mock

from taxora.state_registry import (
    STATE_CODES,
    StateRegistryError,
    available_states,
    jurisdiction_status,
)

NO_PACKAGE = ("NV", "NH", "SD", "WY")


class StateRegistryTests(unittest.TestCase):
    def test_all_states_and_dc_listed(self):
        self.assertEqual(len(STATE_CODES), 51)
        self.assertIn("TX", STATE_CODES)
        self.assertIn("MS", STATE_CODES)
        self.assertIn("LA", STATE_CODES)
        self.assertIn("DC", STATE_CODES)

    def test_every_package_code_is_built_and_no_package_code_is_unsupported(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            for code in STATE_CODES:
                info = jurisdiction_status(code, 2025)
                if code in NO_PACKAGE:
                    self.assertEqual(info["status"], "unsupported", code)
                    self.assertFalse(info["active"], code)
                elif code == "LA":
                    self.assertEqual(info["status"], "partial", code)
                    self.assertTrue(info["active"], code)
                else:
                    self.assertEqual(info["status"], "built", code)
                    self.assertTrue(info["active"], code)
                    self.assertFalse(info["return_complete"], code)
                    self.assertIn("review", info["reason"].lower())

    def test_unsupported_status_carries_reason(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            info = jurisdiction_status("NV", 2025)
        self.assertFalse(info["active"])
        self.assertTrue(info["reason"])
        self.assertIn("no 2025 state workpaper", info["reason"].lower())

    def test_other_years_are_unsupported_or_blocked(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            for code in STATE_CODES:
                if code == "PA":
                    self.assertEqual(jurisdiction_status(code, 2024)["status"], "partial", code)
                    self.assertTrue(jurisdiction_status(code, 2024)["active"], code)
                else:
                    self.assertEqual(jurisdiction_status(code, 2024)["status"], "blocked_source", code)
                    self.assertFalse(jurisdiction_status(code, 2024)["active"], code)
                self.assertEqual(jurisdiction_status(code, 2023)["status"], "unsupported", code)
                self.assertFalse(jurisdiction_status(code, 2023)["active"], code)

    def test_no_income_tax_notes_are_kept_and_do_not_imply_a_resident_return(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            for code in ("AK", "NV", "NH", "SD", "WA", "WY"):
                info = jurisdiction_status(code, 2025)
                self.assertIn("unverified", info["individual_income_tax_note"])
                self.assertIn("unverified", jurisdiction_status(code, 2024)["individual_income_tax_note"])
                self.assertNotIn("individual_income_tax_note", jurisdiction_status(code, 2023))
            self.assertIn("capital gains", jurisdiction_status("WA")["individual_income_tax_note"])
            self.assertNotIn("individual_income_tax_note", jurisdiction_status("OH", 2025))

    def test_unknown_code_refused(self):
        with self.assertRaises(StateRegistryError):
            jurisdiction_status("ZZ")

    def test_louisiana_2025_reports_bounded_partial_not_complete(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            info = jurisdiction_status("LA", 2025)
            self.assertEqual(info["status"], "partial")
            self.assertFalse(info["return_complete"])
            self.assertIn("Schedule H", info["scope"])
            self.assertIn("Cit620", " ".join(info["sources"]))
            self.assertEqual(jurisdiction_status("LA", 2024)["status"], "blocked_source")

    def test_mississippi_reports_built_workpaper(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            info = jurisdiction_status("MS", 2025)
            self.assertEqual(info["status"], "built")
            self.assertTrue(info["active"])
            self.assertEqual(jurisdiction_status("MS", 2024)["status"], "blocked_source")

    def test_available_states_lists_all_built_packages_in_2025(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": "1"}):
            codes = available_states(2025)
            self.assertEqual(len(codes), 47)
            for code in NO_PACKAGE:
                self.assertNotIn(code, codes)
            self.assertEqual(available_states(2024), ("PA",))


if __name__ == "__main__":
    unittest.main()
