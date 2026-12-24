import unittest
from taxora.state_registry import jurisdiction_status, STATE_CODES, StateRegistryError

class StateRegistryTests(unittest.TestCase):
    def test_all_states_and_dc_listed(self):
        self.assertEqual(len(STATE_CODES),51)
        self.assertIn("TX",STATE_CODES);self.assertIn("MS",STATE_CODES);self.assertIn("LA",STATE_CODES);self.assertIn("DC",STATE_CODES)

    def test_nothing_is_supported_yet(self):
        for code in STATE_CODES:
            self.assertEqual(jurisdiction_status(code)["status"],"unsupported")

    def test_unsupported_status_carries_reason(self):
        info=jurisdiction_status("TX")
        self.assertTrue(info["reason"])
        self.assertIn("no reviewed",info["reason"].lower())

    def test_no_income_tax_notes_do_not_grant_support(self):
        for code in ("AK", "NV", "NH", "SD", "WA", "WY"):
            info = jurisdiction_status(code, 2025)
            self.assertEqual(info["status"], "unsupported")
            self.assertIn("unverified", info["individual_income_tax_note"])
            self.assertNotIn("individual_income_tax_note", jurisdiction_status(code, 2024))
        self.assertIn("capital gains", jurisdiction_status("WA")["individual_income_tax_note"])
        self.assertNotIn("individual_income_tax_note", jurisdiction_status("OH", 2025))

    def test_unknown_code_refused(self):
        with self.assertRaises(StateRegistryError):
            jurisdiction_status("ZZ")

    def test_louisiana_2025_reports_bounded_partial_not_complete(self):
        info = jurisdiction_status("LA", 2025)
        self.assertEqual(info["status"], "partial")
        self.assertFalse(info["return_complete"])
        self.assertIn("Schedule H", info["scope"])
        self.assertIn("Cit620", " ".join(info["sources"]))
        self.assertEqual(jurisdiction_status("LA", 2024)["status"], "unsupported")

    def test_mississippi_stays_unsupported_until_full_source_and_return_gate(self):
        self.assertEqual(jurisdiction_status("MS", 2025)["status"], "unsupported")
        self.assertEqual(jurisdiction_status("MS", 2024)["status"], "unsupported")

if __name__=="__main__":
    unittest.main()
