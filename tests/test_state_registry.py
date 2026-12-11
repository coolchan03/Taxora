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

if __name__=="__main__":
    unittest.main()


class YearAwareStatus(unittest.TestCase):
    # Item 85 draft. Packages: taxora/state_tx_franchise.py, state_ms_80105_2025.py, state_la.py.
    def test_pinned_2025_partial(self):
        from taxora.state_registry import jurisdiction_status
        for code in ("TX", "MS", "LA"):
            r = jurisdiction_status(code, 2025)
            self.assertEqual(r["status"], "partial")
            self.assertTrue(r["package"])

    def test_la_2026_bounded_partial(self):
        from taxora.state_registry import jurisdiction_status
        self.assertEqual(jurisdiction_status("LA", 2026)["status"], "partial_2026")

    def test_other_states_and_years_unsupported(self):
        from taxora.state_registry import jurisdiction_status
        self.assertEqual(jurisdiction_status("CA", 2025)["status"], "unsupported")
        self.assertEqual(jurisdiction_status("TX", 2026)["status"], "unsupported")
        self.assertEqual(jurisdiction_status("TX")["status"], "unsupported")

    def test_louisiana_2025_scope_includes_other_state_credit_workpaper(self):
        result = jurisdiction_status("LA", 2025)
        self.assertIn("state_la_schedules.py", result["package"])
        self.assertIn("R-10606", result["scope"])
