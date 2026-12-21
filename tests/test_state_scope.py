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


class ReleaseScopeSwitchTests(unittest.TestCase):
    def test_default_is_federal_only(self):
        self.assertFalse(release_scope.states_active({}))
        self.assertEqual(release_scope.states_switch_state({}), "off")
        self.assertEqual(release_scope.scope_label({}), "Tax year 2025 · Federal")
        info = release_scope.scope_dict({})
        self.assertEqual(info["tax_year"], 2025)
        self.assertTrue(info["federal_only"])
        self.assertFalse(info["states_active"])
        self.assertEqual(info["scope"], "federal")
        self.assertEqual(info["states_switch"], "TAXORA_STATES")

    def test_truthy_values_turn_states_on(self):
        for raw in ("1", "true", "TRUE", "True", "on", "ON", "yes"):
            with self.subTest(raw=raw):
                self.assertTrue(release_scope.states_active({"TAXORA_STATES": raw}))
                self.assertEqual(release_scope.states_switch_state({"TAXORA_STATES": raw}), "on")
                self.assertEqual(release_scope.scope_label({"TAXORA_STATES": raw}), "Tax year 2025 · Federal and states")
                info = release_scope.scope_dict({"TAXORA_STATES": raw})
                self.assertFalse(info["federal_only"])
                self.assertTrue(info["states_active"])
                self.assertEqual(info["scope"], "federal-and-states")

    def test_falsy_and_unknown_values_stay_off(self):
        for raw in ("", "0", "false", "False", "off", "no", "maybe", "enabled"):
            with self.subTest(raw=raw):
                self.assertFalse(release_scope.states_active({"TAXORA_STATES": raw}))
        self.assertEqual(release_scope.states_switch_state({"TAXORA_STATES": "maybe"}), "invalid")

    def test_require_states_active_refuses_with_clear_fix(self):
        with self.assertRaises(ValueError) as caught:
            release_scope.require_states_active({})
        message = str(caught.exception)
        self.assertIn("TAXORA_STATES=1", message)
        self.assertIn("not active", message)
        self.assertIn("v1.0", message)
        self.assertIsNone(release_scope.require_states_active({"TAXORA_STATES": "on"}))

    def test_invalid_switch_value_is_named_in_the_refusal(self):
        with self.assertRaises(ValueError) as caught:
            release_scope.require_states_active({"TAXORA_STATES": "maybe"})
        self.assertIn("not recognised", str(caught.exception))


class StateRegistryActivationTests(unittest.TestCase):
    def test_states_are_inactive_by_default_even_with_a_reviewed_package(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("TAXORA_STATES", raising=False)
            info = jurisdiction_status("LA", 2025)
            self.assertEqual(info["status"], "partial")
            self.assertFalse(info["active"])
            self.assertFalse(info["states_switch_on"])
            self.assertIn("TAXORA_STATES=1", info["activation_note"])
            self.assertFalse(info["return_complete"])
            tx = jurisdiction_status("TX", 2025)
            self.assertEqual(tx["status"], "unsupported")
            self.assertFalse(tx["active"])
            self.assertEqual(available_states(2025), ())
            with self.assertRaises(StateRegistryError) as caught:
                require_jurisdiction("LA", 2025)
            self.assertIn("not active", str(caught.exception))
            self.assertIn("TAXORA_STATES=1", str(caught.exception))

    def test_switch_on_activates_only_reviewed_packages(self):
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("TAXORA_STATES", "true")
            self.assertTrue(jurisdiction_status("LA", 2025)["active"])
            self.assertFalse(jurisdiction_status("TX", 2025)["active"])
            self.assertFalse(jurisdiction_status("LA", 2024)["active"])
            self.assertEqual(available_states(2025), ("LA",))
            self.assertEqual(available_states(2024), ())
            info = require_jurisdiction("LA", 2025)
            self.assertEqual(info["status"], "partial")
            with self.assertRaises(StateRegistryError) as caught:
                require_jurisdiction("TX", 2025)
            self.assertIn("unsupported", str(caught.exception))
            with self.assertRaises(StateRegistryError):
                require_jurisdiction("ZZ", 2025)

    def test_every_state_and_dc_is_still_registered(self):
        self.assertEqual(len(STATE_CODES), 51)
        with pytest.MonkeyPatch.context() as mp:
            mp.delenv("TAXORA_STATES", raising=False)
            for code in STATE_CODES:
                info = jurisdiction_status(code, 2025)
                self.assertIn("active", info)
                self.assertFalse(info["active"])
                self.assertIn("activation_note", info)


if __name__ == "__main__":
    unittest.main()
