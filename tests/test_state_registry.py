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
