"""HOA screen view model tests (item 3.9). Synthetic amounts only; headless, no Tk."""
import unittest

from taxora.hoa_income_classification import IncomeItem
from taxora.hoa_screen import ASSOCIATION_TYPES, CATEGORY_CHOICES, build_view, reviewed_return_inputs


def item(category, amount, label="item"):
    return IncomeItem(label=label, category=category, amount=amount)


GOOD_ITEMS = [
    item("assessment_residential", "900.00", "monthly dues"),
    item("nonmember_payment", "100.00", "pool rental to outsiders"),
]


class BuildViewTests(unittest.TestCase):
    def test_qualifying_association_shows_income_tests_and_no_blockers(self):
        view = build_view("residential", GOOD_ITEMS, "1000.00", "950.00")
        self.assertEqual(view.status, "qualifies")
        self.assertEqual(view.gross_income, "1000.00")
        self.assertEqual(view.exempt_function_income, "900.00")
        self.assertEqual(view.nonexempt_income, "100.00")
        self.assertEqual([row.name for row in view.tests],
                         ["60% gross income test", "90% expenditure test"])
        self.assertTrue(all(row.met is True for row in view.tests))
        self.assertEqual(view.blockers, ())

    def test_income_rows_carry_category_exempt_flag_and_citation(self):
        view = build_view("residential", GOOD_ITEMS, "1000.00", "950.00")
        first, second = view.income_rows
        self.assertEqual((first.label, first.exempt, first.amount), ("monthly dues", True, "900.00"))
        self.assertIn("residential real estate management association", first.citation)
        self.assertFalse(second.exempt)

    def test_failing_income_test_reports_not_qualified_with_ratio(self):
        items = [item("assessment_residential", "500.00"), item("nonmember_payment", "500.00")]
        view = build_view("residential", items, "1000.00", "1000.00")
        self.assertEqual(view.status, "does_not_qualify")
        gross_row = view.tests[0]
        self.assertFalse(gross_row.met)
        self.assertEqual(gross_row.ratio, "0.5000")

    def test_unclassified_item_is_a_blocker_with_fix_and_tests_not_evaluated(self):
        view = build_view("residential", [item("miscellaneous", "10.00", "odd fee")], "100.00", "100.00")
        self.assertEqual(view.status, "blocked")
        self.assertEqual(view.income_rows, ())
        self.assertIsNone(view.gross_income)
        self.assertTrue(all(row.met is None for row in view.tests))
        self.assertTrue(all(row.detail.startswith("Not evaluated") for row in view.tests))
        blocker = view.blockers[0]
        self.assertEqual((blocker.form, blocker.line), ("Form 1120-H", "Item B"))
        self.assertIn("odd fee", blocker.message)
        self.assertTrue(blocker.fix)

    def test_every_bad_item_is_listed_not_just_the_first(self):
        items = [item("miscellaneous", "10.00", "a"), item("assessment_residential", "-1.00", "b")]
        view = build_view("residential", items, "100.00", "100.00")
        self.assertEqual(len(view.blockers), 2)
        self.assertIn("a", view.blockers[0].message)
        self.assertIn("b", view.blockers[1].message)

    def test_wrong_assessment_for_association_type_is_a_blocker(self):
        view = build_view("timeshare", [item("assessment_residential", "10.00", "dues")], "10.00", "10.00")
        self.assertEqual(view.status, "blocked")
        self.assertIn("does not match a timeshare", view.blockers[0].message)

    def test_empty_items_is_a_blocker_not_a_zero_result(self):
        view = build_view("residential", [], "100.00", "100.00")
        self.assertEqual(view.status, "blocked")
        self.assertIn("No income items", view.blockers[0].message)

    def test_missing_expenditures_is_a_blocker_on_item_c_and_income_still_shows(self):
        view = build_view("residential", GOOD_ITEMS, "1000.00", None)
        self.assertEqual(view.status, "blocked")
        self.assertEqual(view.gross_income, "1000.00")
        self.assertEqual(view.blockers[0].line, "Item C")
        self.assertIn("not zero", view.blockers[0].message)
        self.assertTrue(all(row.met is None for row in view.tests))
        self.assertTrue(all(row.detail.startswith("Not evaluated") for row in view.tests))

    def test_unknown_association_type_is_a_blocker(self):
        view = build_view("cooperative", GOOD_ITEMS, "1000.00", "1000.00")
        self.assertEqual(view.status, "blocked")
        self.assertIn("Unknown association type", view.blockers[0].message)

    def test_screen_never_claims_filing_readiness(self):
        view = build_view("residential", GOOD_ITEMS, "1000.00", "950.00")
        infos = [d for d in view.diagnostics if d.severity == "info"]
        self.assertTrue(any("not a filing decision" in d.message for d in infos))
        self.assertTrue(all(d.fix for d in view.diagnostics))

    def test_choices_cover_association_types_and_categories(self):
        self.assertEqual(ASSOCIATION_TYPES, ("condominium", "residential", "timeshare"))
        keys = [key for key, _label, _exempt in CATEGORY_CHOICES]
        self.assertIn("nonmember_payment", keys)
        self.assertIn("assessment_timeshare", keys)
        self.assertEqual(len(keys), len(set(keys)))

    def test_reviewed_return_inputs_excludes_exempt_and_preserves_unmapped_income(self):
        items = [item("assessment_residential", "900.00"),
                 item("sinking_fund_interest", "25.00"),
                 item("tax_exempt_interest", "10.00")]
        mapped = reviewed_return_inputs("residential", items)
        self.assertEqual(mapped["inputs"], {"interest": "25.00"})
        self.assertEqual(mapped["unmapped"][0]["category"], "tax_exempt_interest")


if __name__ == "__main__":
    unittest.main()
