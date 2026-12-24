"""Tests for the non-operative state template. They run only when TAXORA_STATES is on."""
import unittest

from taxora import release_scope
from taxora import state_template

STATES_ON = release_scope.states_active()


@unittest.skipUnless(STATES_ON, "run with TAXORA_STATES=1")
class StateTemplateTests(unittest.TestCase):
    def test_rate_schedule_refuses_with_not_built_message(self):
        with self.assertRaisesRegex(ValueError, "rate schedule is not built"):
            state_template.template_rate_schedule("1000")

    def test_return_refuses_unreviewed_input_first(self):
        with self.assertRaisesRegex(ValueError, "must be reviewed"):
            state_template.compute_state_return(reviewed=False)

    def test_return_refuses_reviewed_input_as_not_built(self):
        with self.assertRaisesRegex(ValueError, "return calculation is not built"):
            state_template.compute_state_return(reviewed=True, federal_agi="50000")

    def test_template_is_not_a_registered_state_code(self):
        from taxora.state_registry import STATE_CODES
        self.assertNotIn(state_template.STATE_CODE, STATE_CODES)


if __name__ == "__main__":
    unittest.main()
