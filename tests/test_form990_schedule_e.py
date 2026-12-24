"""Hand-checked synthetic tests for Schedule E (Form 990)."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_e import LINES, schedule_e


def answers(**over):
    a = {line: not line.startswith(("5", "6")) for line in LINES}
    a.update({k.lstrip("l"): v for k, v in over.items()})
    return a


class ScheduleETests(unittest.TestCase):
    def test_clean_school_only_needs_line_3(self):
        out = schedule_e(answers(), explanations={"3": "Homepage notice."}, reviewed=True)
        self.assertEqual(list(out["II"]), ["3"])

    def test_each_trigger_needs_its_explanation(self):
        base = {"3": "text"}
        for line, value, label in (("l4b", False, "4d"), ("l5c", True, "5h"), ("l6a", True, "6b"),
                                   ("l7", False, "7")):
            with self.subTest(label=label):
                with self.assertRaises(DiagnosticError):
                    schedule_e(answers(**{line: value}), explanations=base, reviewed=True)
                schedule_e(answers(**{line: value}), explanations=dict(base, **{label: "x"}), reviewed=True)

    def test_refusals(self):
        for a in (answers(l1=None), answers(l8=True)):
            with self.assertRaises(DiagnosticError):
                schedule_e(a, explanations={"3": "x"}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
