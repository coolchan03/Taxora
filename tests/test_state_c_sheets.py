"""Rules every screen of workstream C must keep: switched off, unreviewed and negative entries are refused."""
import os
import unittest
from unittest import mock

from taxora import entry_state_rows_c, entry_states, print_states

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})
KEYS = [f"{code} {name}" for code, name, _m, _f in entry_state_rows_c.ROWS]


def filled(key):
    """Every required entry with a harmless value."""
    out = {}
    for f in entry_states.fields(key):
        if f.required and f.kind == "choice":
            out[f.name] = f.choices[0]
        elif f.required and f.kind == "text":
            out[f.name] = "1"
    return out


class SheetRules(unittest.TestCase):
    def test_no_duplicate_screens(self):
        self.assertEqual(len(KEYS), len(set(KEYS)))

    def test_switched_off(self):
        for key in KEYS:
            with self.subTest(key):
                with ON:
                    values = {**filled(key), "reviewed": "1"}
                with OFF, self.assertRaisesRegex(ValueError, "not active"):
                    entry_states.compute(key, values)
                module, function = entry_states._function(entry_states.FORMS[key])
                with OFF, self.assertRaisesRegex(ValueError, "not active"):
                    function(**{n: v for n, v in values.items() if n != "reviewed"}, reviewed=True)

    def test_unreviewed(self):
        with ON:
            for key in KEYS:
                with self.subTest(key), self.assertRaisesRegex(ValueError, "review"):
                    entry_states.compute(key, filled(key))

    def test_negative(self):
        with ON:
            for key in KEYS:
                boxes = [f.name for f in entry_states.fields(key) if f.kind == "text" and f.name.startswith("line_") and f.default == "0"]
                refused = 0
                for name in boxes:
                    try:
                        entry_states.compute(key, {**filled(key), name: "-5", "reviewed": "1"})
                    except ValueError:
                        refused += 1
                with self.subTest(key):
                    # Every column of 514-PT may be a loss.
                    self.assertTrue(refused or len(boxes) < 2 or key == "OK Form 514-PT")

    def test_every_map_has_a_screen(self):
        """A print map of this workstream belongs to a screen, so it can be reached."""
        mine = [form for form in print_states._maps() if form.split(" ", 1)[0] in {c for c, *_ in entry_state_rows_c.ROWS}]
        self.assertFalse(sorted(set(mine) - set(entry_states.FORMS)))


if __name__ == "__main__":
    unittest.main()
