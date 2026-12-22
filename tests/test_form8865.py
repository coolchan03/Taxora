"""Hand-checked synthetic tests for Form 8865."""
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import form8865
from taxora.diagnostics import DiagnosticError


def cats(**kw):
    args = {"interest": "0", "us_ten_percent_total": "0", "another_category1_filer": False,
            "contributed_section_721": False, "interest_after_contribution": "0",
            "value_contributed_12_months": "0", "direct_before": "0", "direct_after": "0", "reviewed": True, **kw}
    return form8865.categories(**args)["categories"]


class Test8865(unittest.TestCase):
    def test_pins(self):
        assert_pinned(self, form8865)

    def test_categories(self):
        self.assertEqual(cats(interest="50.01"), [1])
        self.assertEqual(cats(interest="10", us_ten_percent_total="60"), [2])
        self.assertEqual(cats(interest="10", us_ten_percent_total="60", another_category1_filer=True), [])
        self.assertEqual(cats(contributed_section_721=True, value_contributed_12_months="100000"), [])
        self.assertEqual(cats(contributed_section_721=True, value_contributed_12_months="100000.01"), [3])
        self.assertEqual(cats(direct_before="9", direct_after="10"), [4])
        self.assertEqual(cats(direct_before="11", direct_after="21"), [4])
        self.assertEqual(cats(direct_before="11", direct_after="20"), [])

    def test_schedules(self):
        b = form8865.schedule_b({"1a": "1000", "1b": "100", "2": "300", "7": "-50", "9": "200",
                                 "16a": "80", "16b": "30"}, reviewed=True)["lines"]
        self.assertEqual((b["8"], b["21"], b["22"]), (D("550"), D("250"), D("300")))
        m = form8865.schedules_m({"1": "-10", "4": "25", "6": "5"}, {"1": "100", "3": "-10", "6a": "40"},
                                 reviewed=True)
        self.assertEqual((m["m1"]["9"], m["m2"]["9"]), (D("10"), D("50")))
        n = form8865.schedule_n({"a": {"1": "5", "7": "2", "17": "3", "20": "99"}}, reviewed=True)["columns"]["a"]
        self.assertEqual((n["9"], n["19"]), (D("7"), D("3")))
        with self.assertRaises(DiagnosticError):
            form8865.schedule_b({"22": "1"}, reviewed=True)
