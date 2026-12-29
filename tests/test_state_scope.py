import unittest

import pytest

from taxora import release_scope
from taxora.state_registry import (
    STATE_CODES,
    StateRegistryError,
    available_states,
    jurisdiction_status,
    require_jurisdiction,
)

PACKAGE_CODES = tuple(code for code in STATE_CODES if code not in {"NV", "NH", "SD", "WY"})


class ReleaseScopeSwitchTests(unittest.TestCase):
    def test_default_is_federal_and_states(self):
        self.assertTrue(release_scope.states_active({}))
        self.assertEqual(release_scope.states_switch_state({}), "on")
        self.assertEqual(release_scope.scope_label({}), "Tax year 2025 · Federal and states")
        info = release_scope.scope_dict({})
        self.assertEqual(info["tax_year"], 2025)
        self.assertFalse(info["federal_only"])
        self.assertTrue(info["states_active"])
        self.assertEqual(info["scope"], "federal-and-states")
        self.assertEqual(info["states_switch"], "TAXORA_STATES")

    def test_truthy_values_keep_states_on(self):
        for raw in ("1", "true", "TRUE", "True", "on", "ON", "yes"):
            with self.subTest(raw=raw):
                self.assertTrue(release_scope.states_active({"TAXORA_STATES": raw}))
                self.assertEqual(release_scope.states_switch_state({"TAXORA_STATES": raw}), "on")
                self.assertEqual(release_scope.scope_label({"TAXORA_STATES": raw}), "Tax year 2025 · Federal and states")
                info = release_scope.scope_dict({"TAXORA_STATES": raw})
                self.assertFalse(info["federal_only"])
                self.assertTrue(info["states_active"])
                self.assertEqual(info["scope"], "federal-and-states")

    def test_falsy_values_turn_states_off(self):
        for raw in ("", "0", "false", "False", "off", "no"):
            with self.subTest(raw=raw):
                self.assertFalse(release_scope.states_active({"TAXORA_STATES": raw}))
                self.assertEqual(release_scope.states_switch_state({"TAXORA_STATES": raw}), "off")
                self.assertEqual(release_scope.scope_label({"TAXORA_STATES": raw}), "Tax year 2025 · Federal")
                info = release_scope.scope_dict({"TAXORA_STATES": raw})
                self.assertTrue(info["federal_only"])
                self.assertFalse(info["states_active"])
                self.assertEqual(info["scope"], "federal")

    def test_unknown_values_stay_off(self):
        for raw in ("maybe", "enabled"):
            with self.subTest(raw=raw):
                self.assertFalse(release_scope.states_active({"TAXORA_STATES": raw}))
                self.assertEqual(release_scope.states_switch_state({"TAXORA_STATES": raw}), "invalid")
                self.assertEqual(release_scope.scope_label({"TAXORA_STATES": raw}), "Tax year 2025 · Federal")

    def test_require_states_active_refuses_with_clear_fix(self):
        self.assertIsNone(release_scope.require_states_active({}))
        self.assertIsNone(release_scope.require_states_active({"TAXORA_STATES": "on"}))
        with self.assertRaises(ValueError) as caught:
            release_scope.require_states_active({"TAXORA_STATES": "0"})
        message = str(caught.exception)
        self.assertIn("not active", message)
        self.assertIn("TAXORA_STATES", message)
        self.assertIn("Remove TAXORA_STATES", message)

    def test_invalid_switch_value_is_named_in_the_refusal(self):
        with self.assertRaises(ValueError) as caught:
            release_scope.require_states_active({"TAXORA_STATES": "maybe"})
        self.assertIn("not recognised", str(caught.exception))


class StateRegistryActivationTests(unittest.TestCase):
    def test_states_are_active_by_default(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("TAXORA_STATES", raising=False)
            la = jurisdiction_status("LA", 2025)
            self.assertEqual(la["status"], "partial")
            self.assertTrue(la["active"])
            self.assertTrue(la["states_switch_on"])
            self.assertIn("review", la["activation_note"].lower())
            self.assertFalse(la["return_complete"])
            tx = jurisdiction_status("TX", 2025)
            self.assertEqual(tx["status"], "built")
            self.assertTrue(tx["active"])
            self.assertFalse(tx["return_complete"])
            self.assertEqual(available_states(2025), PACKAGE_CODES)
            self.assertEqual(available_states(2024), ("PA",))
            info = require_jurisdiction("LA", 2025)
            self.assertEqual(info["status"], "partial")
            with self.assertRaises(StateRegistryError):
                require_jurisdiction("NV", 2025)
            with self.assertRaises(StateRegistryError):
                require_jurisdiction("ZZ", 2025)

    def test_switch_off_deactivates_every_state(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("TAXORA_STATES", "0")
            self.assertFalse(jurisdiction_status("LA", 2025)["active"])
            self.assertFalse(jurisdiction_status("TX", 2025)["active"])
            self.assertEqual(available_states(2025), ())
            with self.assertRaises(StateRegistryError) as caught:
                require_jurisdiction("TX", 2025)
            self.assertIn("not active", str(caught.exception))
            self.assertIn("TAXORA_STATES", str(caught.exception))

    def test_unsupported_codes_have_no_package(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("TAXORA_STATES", raising=False)
            for code in ("NV", "NH", "SD", "WY"):
                info = jurisdiction_status(code, 2025)
                self.assertEqual(info["status"], "unsupported")
                self.assertFalse(info["active"])
                with self.assertRaises(StateRegistryError):
                    require_jurisdiction(code, 2025)
            for code in PACKAGE_CODES:
                expected = "partial" if code == "LA" else "built"
                self.assertEqual(jurisdiction_status(code, 2025)["status"], expected, code)

    def test_every_state_and_dc_is_still_registered(self):
        self.assertEqual(len(STATE_CODES), 51)
        self.assertEqual(len(PACKAGE_CODES), 47)
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("TAXORA_STATES", "0")
            for code in STATE_CODES:
                info = jurisdiction_status(code, 2025)
                self.assertIn("active", info)
                self.assertFalse(info["active"])
                self.assertIn("activation_note", info)
            for code in STATE_CODES:
                expected_2024 = "partial" if code == "PA" else "blocked_source"
                self.assertEqual(jurisdiction_status(code, 2024)["status"], expected_2024, code)


if __name__ == "__main__":
    unittest.main()
