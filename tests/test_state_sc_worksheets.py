import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora import state_sc_sc1040_worksheets as s


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                s.retirement_and_age_deductions(people=[])
            with self.assertRaisesRegex(ValueError, "not active"):
                s.dependent_deductions(dependents=1)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WorksheetTests(unittest.TestCase):
    def one(self, age=67, other="0", military="0", **kw):
        return s.retirement_and_age_deductions(
            people=[{"age": age, "retirement_income": other, "military_income": military}], reviewed=True, **kw)

    def test_booklet_examples(self):
        for other, military, p1, p4, q1 in (("0", "0", 0, 0, 15000), ("14000", "0", 10000, 0, 5000),
                                            ("0", "13000", 0, 13000, 2000), ("0", "36000", 0, 36000, 0),
                                            ("8000", "16000", 0, 16000, 0)):
            r = self.one(other=other, military=military)
            self.assertEqual((r["p1"], r["p4"], r["q1"]), (D(p1), D(p4), D(q1)), (other, military))

    def test_under_65_and_surviving(self):
        r = self.one(age=60, other="9000", surviving=[{"deceased_age": 70, "retirement_income": "12000"},
                                                      {"deceased_age": 50, "retirement_income": "2000"}])
        self.assertEqual((r["p1"], r["p3"], r["q1"], r["total"]), (D(3000), D(12000), D(0), D(15000)))

    def test_dependents(self):
        r = s.dependent_deductions(dependents=3, dependents_under_6=1, reviewed=True)
        self.assertEqual((r["t"], r["w"]), (D(4930), D(14790)))
        with self.assertRaises(ValueError):
            s.dependent_deductions(dependents=1, dependents_under_6=2, reviewed=True)
        with self.assertRaises(ValueError):
            s.retirement_and_age_deductions(people=[{"age": 1}, {"age": 1}], reviewed=True)
