import unittest

from taxora.diagnostics import DiagnosticError
from taxora.state_la_2026 import (
    SOURCES,
    Louisiana2026Error,
    corporate_tax_2026,
    franchise_tax_2026,
    individual_return_2026,
    individual_tax_2026,
    s_corporation_treatment_2026,
)


class LouisianaIndividual2026Tests(unittest.TestCase):
    def test_three_percent_rate_on_reviewed_base(self):
        result = individual_tax_2026(50000)
        self.assertEqual(result["tax"], 1500)
        self.assertEqual(result["rate"], "0.03")
        self.assertFalse(result["can_file"])

    def test_rounds_half_up(self):
        self.assertEqual(individual_tax_2026(50)["tax"], 2)

    def test_negative_base_refused_with_diagnostic(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            individual_tax_2026(-1)
        self.assertIsInstance(ctx.exception, DiagnosticError)
        self.assertEqual(ctx.exception.diagnostic.line, "taxable income")
        self.assertTrue(ctx.exception.diagnostic.fix)

    def test_non_whole_dollar_refused(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            individual_tax_2026(100.5)
        self.assertEqual(ctx.exception.diagnostic.line, "reviewed Louisiana taxable income")

    def test_complete_individual_return_is_refused_due_to_unpublished_form(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            individual_return_2026({"taxable_income": 50000})
        self.assertEqual(ctx.exception.diagnostic.form, "Louisiana IT-540")
        self.assertIn("2026 individual forms index", ctx.exception.diagnostic.message)


class LouisianaCorporate2026Tests(unittest.TestCase):
    def test_c_corporation_income_tax_and_franchise_repeal(self):
        result = corporate_tax_2026(2026, "c_corporation", 100000)
        self.assertEqual(result["income_tax"], 5500)
        self.assertEqual(result["rate"], "0.055")
        self.assertEqual(result["franchise_tax"], 0)
        self.assertFalse(result["can_file"])

    def test_negative_corporate_taxable_income_has_no_current_tax(self):
        result = corporate_tax_2026(2026, "c_corporation", -10000)
        self.assertEqual(result["income_tax"], 0)
        self.assertTrue(result["negative_taxable_income"])

    def test_s_corporation_entity_tax_is_refused(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            corporate_tax_2026(2026, "s_corporation", 100000)
        self.assertEqual(ctx.exception.diagnostic.line, "S corporation information return")
        self.assertIn("flow through", ctx.exception.diagnostic.message)

    def test_s_corporation_information_treatment_and_election_limit(self):
        result = s_corporation_treatment_2026()
        self.assertFalse(result["entity_income_tax"])
        self.assertTrue(result["annual_information_return"])
        self.assertTrue(result["items_flow_through_to_shareholders"])
        self.assertTrue(result["composite_return_available_for_nonresident_shareholders"])
        self.assertTrue(result["composite_and_pte_election_mutually_exclusive"])

    def test_franchise_tax_is_zero_for_2026_start_only(self):
        self.assertEqual(franchise_tax_2026(2026)["franchise_tax"], 0)
        with self.assertRaises(Louisiana2026Error):
            franchise_tax_2026(2025)

    def test_only_2026_periods_supported(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            corporate_tax_2026(2025, "c_corporation", 100000)
        self.assertEqual(ctx.exception.diagnostic.line, "tax period")

    def test_unknown_entity_type_refused(self):
        with self.assertRaises(Louisiana2026Error) as ctx:
            corporate_tax_2026(2026, "partnership", 1000)
        self.assertEqual(ctx.exception.diagnostic.line, "entity type")


class Louisiana2026SourceTests(unittest.TestCase):
    def test_source_evidence_is_official_and_has_claim_scope(self):
        self.assertGreaterEqual(len(SOURCES), 5)
        self.assertTrue(all(item["url"].startswith("https://") and item["supports"] for item in SOURCES))
        self.assertTrue(all("louisiana.gov" in item["url"] or "ldr.la.gov" in item["url"] for item in SOURCES))


if __name__ == "__main__":
    unittest.main()
