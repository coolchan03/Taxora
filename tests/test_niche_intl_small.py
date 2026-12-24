"""Hand-checked synthetic tests for the smaller niche information forms."""
import datetime
import unittest
from decimal import Decimal as D

from niche_pins import assert_pinned
from taxora import (disclosure_forms, form1041a, form1065x, form5768, form5884c, form8843, form8872,
                    form8971)
from taxora.diagnostics import DiagnosticError


class Pins(unittest.TestCase):
    def test_pins(self):
        for module in (disclosure_forms, form1041a, form1065x, form5768, form5884c, form8843, form8872,
                       form8971):
            assert_pinned(self, module)


class Calculations(unittest.TestCase):
    def test_5884c(self):
        v = form5884c.credit({"4a": "10000", "5a": "4000", "9": "40000"}, qualified_organization=True,
                             reviewed=True)["lines"]
        self.assertEqual((v["6"], v["10"], v["11"]), (D("3250"), D("2480"), D("2480")))
        over = form5884c.credit({"4a": "100", "7": "30"}, qualified_organization=True, reviewed=True)["lines"]
        self.assertEqual(over["12"], D("4"))

    def test_1041a_and_voucher(self):
        v = form1041a.information_return({"1": "30000", "16": "100", "17a": "40", "20": "10"},
                                         reviewed=True)["lines"]
        self.assertEqual((v["9"], v["19"], v["21"]), (D("30000"), D("60"), D("70")))
        sheet = form1041a.balance_sheet({"25": "50", "34a": "100", "34b": "30", "39": "20", "43": "100"},
                                        reviewed=True)["lines"]
        self.assertEqual(sheet["38"], D("120"))
        with self.assertRaises(DiagnosticError):
            form1041a.voucher(ein="00-0000000", estate_or_trust_name="T", fiduciary="F", address="A",
                              payment="0", reviewed=True)

    def test_1065x(self):
        out = form1065x.adjustments({"1": ("100", "-130")}, explanations={"1": "why"}, reviewed=True)
        self.assertEqual(out["lines"]["1"]["c"], D("-30"))
        with self.assertRaises(DiagnosticError):
            form1065x.adjustments({"1": ("100", "1")}, reviewed=True)

    def test_8872(self):
        self.assertEqual(form8872.totals(contributions=["200", "300"], expenditures=[], reviewed=True)["9"],
                         D("500"))
        self.assertEqual(form8872.due_date("year_end", year=2025), datetime.date(2026, 2, 2))
        self.assertEqual(form8872.due_date("pre_election", year=2026, election_date="2026-11-03"),
                         datetime.date(2026, 10, 22))
        with self.assertRaises(DiagnosticError):
            form8872.due_date("q1", year=2025)

    def test_5768_and_8971(self):
        args = {"first_year_start": "2025-01-01", "first_year_end": "2025-12-31", "eligible": True,
                "reviewed": True}
        self.assertTrue(form5768.election(action="elect", postmarked="2025-12-31", **args)["timely"])
        self.assertFalse(form5768.election(action="revoke", postmarked="2025-01-01", **args)["timely"])
        out = form8971.report(beneficiary_values=["10"], schedule_a_values=["4", "6"], return_due="2025-09-02",
                              return_filed="2025-08-01", reviewed=True)
        self.assertEqual(out["due"], datetime.date(2025, 9, 1))

    def test_8843(self):
        run = lambda **kw: form8843.statement(days_2025=300, excluded_days=300, reviewed=True, **kw)
        self.assertEqual(run(category="teacher_trainee", exempt_years_prior=2)["countable_days_2025"], 300)
        self.assertEqual(run(category="teacher_trainee", exempt_years_prior=1)["countable_days_2025"], 0)
        self.assertTrue(run(category="student", exempt_years_prior=5)["statement_of_intent_required"])

    def test_disclosures(self):
        entries = {k: "x" for k in disclosure_forms.REQUIRED["Form 8833"]}
        out = disclosure_forms.record("Form 8833", entries, reviewed=True, corporation=True)
        self.assertEqual(out["penalty_if_not_disclosed"], 10000)
        with self.assertRaises(DiagnosticError):
            disclosure_forms.record("Form 8821", {}, reviewed=True)
        slip = {**{k: "x" for k in disclosure_forms.REQUIRED["Form 8288-A"]}, "amount_realized": "100",
                "tax_withheld": "101", "section": "1445"}
        with self.assertRaises(DiagnosticError):
            disclosure_forms.record("Form 8288-A", slip, reviewed=True)
