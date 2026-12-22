"""Hand-checked synthetic tests for Form 5471."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form5471
from taxora.diagnostics import DiagnosticError


def cats(**kw):
    args = {"held_after": "0", "held_before": "0", "acquired_alone": "0", "control_percent": "0",
            "officer_or_director": False, "us_person_reportable_acquisition": False,
            "section_953c_or_became_us_person": False, "sfc_last_day": False, "cfc_last_day": False,
            "foreign_controlled": False, "owns_958a_stock": True, "related": False, "reviewed": True, **kw}
    return form5471.categories(**args)["categories"]


class Test5471(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form5471)

    def test_categories(self):
        held = {"held_after": "60", "held_before": "60", "control_percent": "60", "cfc_last_day": True}
        self.assertEqual(cats(**held), ["4", "5a"])
        self.assertEqual(cats(held_after="10", held_before="9", acquired_alone="1"), ["3"])
        self.assertEqual(cats(held_after="9", held_before="12"), ["3"])
        self.assertEqual(cats(held_after="15", held_before="15", cfc_last_day=True, foreign_controlled=True),
                         ["5b"])
        self.assertEqual(cats(held_after="15", held_before="15", sfc_last_day=True, foreign_controlled=True,
                              owns_958a_stock=False, related=True), ["1c"])
        self.assertEqual(cats(held_after="15", held_before="15", cfc_last_day=True, foreign_controlled=True,
                              owns_958a_stock=False), [])
        self.assertEqual(cats(officer_or_director=True, us_person_reportable_acquisition=True), ["2"])

    def test_schedules(self):
        c = form5471.schedule_c({"1a": "500", "1b": "20", "2": "180", "8a": "-10", "11": "90", "20": "-5",
                                 "21a": "40", "23a": "7", "23c": "2"}, reviewed=True)["lines"]
        self.assertEqual((c["10"], c["19"], c["22"], c["24"]), (D("290"), D("200"), D("155"), D("5")))
        f = {"1": "100", "9a": "50", "9b": "20", "15": "40", "20b": "100", "22": "-5", "23": "5"}
        self.assertEqual(form5471.schedule_f(f, reviewed=True)["lines"]["14"], D("130"))
        with self.assertRaises(DiagnosticError):
            form5471.schedule_f({"1": "1"}, reviewed=True)
