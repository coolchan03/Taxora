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

    def test_mississippi_2025_reports_bounded_resident_partial(self):
        info = jurisdiction_status("MS", 2025)
        self.assertEqual(info["status"], "partial")
        self.assertFalse(info["return_complete"])
        self.assertIn("resident 80-105", info["scope"])
        self.assertIn("80105258.pdf", " ".join(info["sources"]))
        self.assertEqual(jurisdiction_status("MS", 2024)["status"], "unsupported")

if __name__=="__main__":
    unittest.main()
