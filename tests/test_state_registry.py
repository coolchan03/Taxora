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

    def test_reviewed_2025_packages_are_reported_supported(self):
        for code in ("TX", "MS", "LA"):
            with self.subTest(code=code):
                info = jurisdiction_status(code, year=2025)
                self.assertEqual(info["status"], "pinned_2025")
                self.assertTrue(info["sources"])

    def test_reviewed_states_remain_unsupported_without_a_pinned_year(self):
        self.assertEqual(jurisdiction_status("LA", year=2024)["status"], "unsupported")

    def test_louisiana_2026_status_is_explicitly_partial(self):
        info = jurisdiction_status("LA", year=2026)
        self.assertEqual(info["status"], "partial_2026")
        self.assertIn("no complete", info["scope"])

    def test_unknown_code_refused(self):
        with self.assertRaises(StateRegistryError):
            jurisdiction_status("ZZ")

if __name__=="__main__":
    unittest.main()
