"""Every diagnostic from the HOA and balance-check modules names an input screen and field.

Synthetic data only. The target is plain data (screen id, field id) for the UI to consume later.
"""
import unittest

from taxora.balance_check import check_balance_sheet, check_trial_balance
from taxora.diagnostics import DiagnosticError, Target, make, navigation_target
from taxora.hoa_income_classification import IncomeItem, classify, qualification
from taxora.hoa_payments import settle
from taxora.hoa_qualification import evaluate

HOA_OK = dict(gross_income="1000.00", exempt_function_income="700.00",
              expenditures="500.00", qualifying_expenditures="450.00")


def _raised(fn):
    try:
        fn()
    except DiagnosticError as exc:
        return exc.diagnostic
    raise AssertionError("expected a DiagnosticError")


def _hoa_cases():
    items_ok = [IncomeItem(label="Dues", category="assessment_condominium", amount="100.00")]
    return {
        "missing gross income": lambda: evaluate(**{**HOA_OK, "gross_income": None}),
        "invalid gross income": lambda: evaluate(**{**HOA_OK, "gross_income": "abc"}),
        "negative expenditures": lambda: evaluate(**{**HOA_OK, "expenditures": "-1.00"}),
        "exempt above gross": lambda: evaluate(**{**HOA_OK, "exempt_function_income": "2000.00"}),
        "qualifying above total": lambda: evaluate(**{**HOA_OK, "qualifying_expenditures": "600.00"}),
        "settle missing line 22": lambda: settle(line22=None),
        "settle negative estimated": lambda: settle(line22="0.00", estimated="-5.00"),
        "settle negative backup": lambda: settle(line22="0.00", backup="-1.00"),
        "classify unknown type": lambda: classify("cooperative", items_ok),
        "classify empty items": lambda: classify("condominium", []),
        "classify unclassified item": lambda: classify(
            "condominium", [IncomeItem(label="Misc", category="bogus", amount="10.00")]),
        "classify wrong assessment": lambda: classify(
            "timeshare", [IncomeItem(label="Dues", category="assessment_condominium", amount="10.00")]),
        "classify invalid amount": lambda: classify(
            "condominium", [IncomeItem(label="Dues", category="assessment_condominium", amount="abc")]),
        "classify negative amount": lambda: classify(
            "condominium", [IncomeItem(label="Dues", category="assessment_condominium", amount="-10.00")]),
        "qualification refusal": lambda: qualification(
            "condominium", [IncomeItem(label="Misc", category="bogus", amount="10.00")], "5.00", "5.00"),
    }


class DiagnosticTargetDataTests(unittest.TestCase):
    def test_target_is_plain_data(self):
        t = Target("hoa_1120h", "gross_income")
        self.assertEqual(t.as_dict(), {"screen": "hoa_1120h", "field": "gross_income"})

    def test_diagnostic_target_is_optional(self):
        d = make("warning", "Form 1120-H", "5", "x", "y")
        self.assertIsNone(d.target)
        self.assertIsNone(navigation_target(d))

    def test_make_carries_target(self):
        t = Target("hoa_1120h", "line22")
        d = make("blocker", "Form 1120-H", "23", "x", "y", target=t)
        self.assertEqual(navigation_target(d), t)

    def test_target_must_name_screen_and_field(self):
        with self.assertRaises(ValueError):
            make("blocker", "Form 1120-H", "23", "x", "y", target=Target("", "line22"))
        with self.assertRaises(ValueError):
            make("blocker", "Form 1120-H", "23", "x", "y", target=Target("hoa_1120h", " "))

    def test_target_must_be_a_target(self):
        with self.assertRaises(ValueError):
            make("blocker", "Form 1120-H", "23", "x", "y", target={"screen": "a", "field": "b"})


class HoaAndBalanceDiagnosticTargetTests(unittest.TestCase):
    def test_every_hoa_diagnostic_carries_a_target(self):
        for name, fn in _hoa_cases().items():
            with self.subTest(case=name):
                d = _raised(fn)
                t = navigation_target(d)
                self.assertIsInstance(t, Target)
                self.assertTrue(t.screen.strip())
                self.assertTrue(t.field.strip())

    def test_hoa_targets_point_to_the_field_that_fixes_them(self):
        self.assertEqual(navigation_target(_raised(_hoa_cases()["missing gross income"])),
                         Target("hoa_1120h", "gross_income"))
        self.assertEqual(navigation_target(_raised(_hoa_cases()["exempt above gross"])),
                         Target("hoa_1120h", "exempt_function_income"))
        self.assertEqual(navigation_target(_raised(_hoa_cases()["qualifying above total"])),
                         Target("hoa_1120h", "qualifying_expenditures"))
        self.assertEqual(navigation_target(_raised(_hoa_cases()["settle negative backup"])),
                         Target("hoa_1120h", "backup"))
        self.assertEqual(navigation_target(_raised(_hoa_cases()["settle missing line 22"])),
                         Target("hoa_1120h", "line22"))
        self.assertEqual(navigation_target(_raised(_hoa_cases()["classify unknown type"])),
                         Target("hoa_1120h", "association_type"))

    def test_every_balance_diagnostic_carries_a_target(self):
        sheet = check_balance_sheet({"cash": "1200.00"}, {"ap": "1150.00"}, {})
        trial = check_trial_balance({"cash": "500.00"}, {"revenue": "450.00"})
        self.assertTrue(sheet.diagnostics and trial.diagnostics)
        for r in (sheet, trial):
            for d in r.diagnostics:
                with self.subTest(form=d.form):
                    t = navigation_target(d)
                    self.assertIsInstance(t, Target)
                    self.assertTrue(t.screen.strip())
                    self.assertTrue(t.field.strip())


if __name__ == "__main__":
    unittest.main()
