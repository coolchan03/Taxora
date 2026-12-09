import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form706 import compute, review_record


GROSS = {name: "0" for name in (
    "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
    "business_interests", "transfers", "annuities", "trusts", "other_property")}
DEDUCTIONS = {name: "0" for name in (
    "debts", "mortgages", "funeral_expenses", "administration_expenses",
    "charitable_deduction", "marital_deduction", "other_deductions")}
TAX_REVIEW = {
    "gift_tax_payable": "0.00",
    "state_death_tax_deduction": "0.00",
    "dsue_amount": "0.00",
    "restored_exclusion_amount": "0.00",
    "applicable_credit_adjustment": "0.00",
    "foreign_death_tax_credit": "0.00",
    "prior_transfer_credit": "0.00",
    "pre1977_gift_tax_credit": "0.00",
    "canadian_protocol_credit": "0.00",
    "prior_payments": "0.00",
}


class Form706Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"gross_estate":{k:"0.00" for k in GROSS},
                              "deductions":{k:"0.00" for k in DEDUCTIONS},"adjusted_taxable_gifts":"0.00",
                              "portability_election":False,"gst_tax":False,"valuation_method":None})
        self.assertEqual(result["taxable_estate"],Decimal("0.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({})

    def test_review_record_routes_optional_tax_review(self):
        record = {"tax_year": 2025, "gross_estate": dict(GROSS, real_estate="15000000"),
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0.00",
                  "portability_election": False, "gst_tax": False,
                  "valuation_method": None, "tax_review": TAX_REVIEW}
        self.assertEqual(review_record(record)["estate_tax"]["22"], Decimal("404000.00"))

    def test_portability_election_calculates_dsue_from_form_706_lines(self):
        record = {"tax_year": 2025, "gross_estate": dict(GROSS, real_estate="10000000"),
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0.00",
                  "portability_election": True, "gst_tax": False,
                  "valuation_method": None, "tax_review": dict(TAX_REVIEW),
                  "portability_review": {
                      "cumulative_gifts_taxed": "0.00", "qdot": False,
                      "filing_eligibility_confirmed": True,
                      "eligible_decedent_confirmed": True,
                  }}
        result = review_record(record)
        section_c = result["portability"]["section_c"]
        self.assertEqual(section_c["1"], Decimal("13990000.00"))
        self.assertEqual(section_c["5"], Decimal("0.00"))
        self.assertEqual(section_c["7"], Decimal("10000000.00"))
        self.assertEqual(section_c["10"], Decimal("3990000.00"))
        self.assertEqual(result["estate_tax"]["9b"], Decimal("0.00"))

    def test_portability_requires_reviewed_filing_eligibility_and_gifts(self):
        record = {"tax_year": 2025, "gross_estate": dict(GROSS, real_estate="10000000"),
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0.00",
                  "portability_election": True, "gst_tax": False,
                  "valuation_method": None, "tax_review": dict(TAX_REVIEW),
                  "portability_review": {
                      "cumulative_gifts_taxed": "0.00", "qdot": False,
                      "filing_eligibility_confirmed": False,
                      "eligible_decedent_confirmed": True,
                  }}
        with self.assertRaises(DiagnosticError):
            review_record(record)

    def test_qdot_portability_is_marked_preliminary(self):
        record = {"tax_year": 2025, "gross_estate": dict(GROSS, real_estate="10000000"),
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0.00",
                  "portability_election": True, "gst_tax": False,
                  "valuation_method": None, "tax_review": dict(TAX_REVIEW),
                  "portability_review": {
                      "cumulative_gifts_taxed": "0.00", "qdot": True,
                      "filing_eligibility_confirmed": True,
                      "eligible_decedent_confirmed": True,
                  }}
        result = review_record(record)
        self.assertTrue(result["portability"]["dsue_preliminary"])
        self.assertEqual(result["portability"]["dsue_amount"], Decimal("3990000.00"))

    def test_portability_gift_amount_cannot_exceed_form_706_taxable_gifts(self):
        record = {"tax_year": 2025, "gross_estate": dict(GROSS, real_estate="10000000"),
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "100.00",
                  "portability_election": True, "gst_tax": False,
                  "valuation_method": None, "tax_review": dict(TAX_REVIEW),
                  "portability_review": {
                      "cumulative_gifts_taxed": "101.00", "qdot": False,
                      "filing_eligibility_confirmed": True,
                      "eligible_decedent_confirmed": True,
                  }}
        with self.assertRaises(DiagnosticError):
            review_record(record)

    def test_prior_spouse_dsue_reconciles_section_d_and_part_ii_line_9b(self):
        history = {
            "decedent_date_of_death": "2025-12-31",
            "decedent_was_surviving_spouse_confirmed": True,
            "all_elected_prior_spouses_included": True,
            "spouses": [
                {"name": "First spouse", "date_of_death": "2015-10-01",
                 "portability_election": True, "dsue_received": "1000000.00",
                 "uses": [{"gift_date": "2016-06-01", "amount": "200000.00"}]},
                {"name": "Last spouse", "date_of_death": "2020-05-01",
                 "portability_election": True, "dsue_received": "2000000.00",
                 "uses": [{"gift_date": "2021-07-01", "amount": "300000.00"}]},
            ],
        }
        tax_review = dict(TAX_REVIEW, dsue_amount="2200000.00")
        record = {"tax_year": 2025, "gross_estate": GROSS,
                  "deductions": DEDUCTIONS, "adjusted_taxable_gifts": "0.00",
                  "portability_election": False, "gst_tax": False,
                  "valuation_method": None, "tax_review": tax_review,
                  "prior_dsue_review": history}
        result = review_record(record)
        section_d = result["prior_dsue"]["section_d"]
        self.assertEqual(section_d["1"]["D"], Decimal("2000000.00"))
        self.assertEqual(section_d["1"]["E"], Decimal("300000.00"))
        self.assertEqual(section_d["1"]["G"], Decimal("1700000.00"))
        self.assertEqual(section_d["2"][0]["E"], Decimal("200000.00"))
        self.assertEqual(section_d["3"], Decimal("200000.00"))
        self.assertEqual(section_d["4"], Decimal("2200000.00"))
        self.assertEqual(result["estate_tax"]["9b"], Decimal("2200000.00"))
        self.assertEqual(result["estate_tax"]["9d"], Decimal("16190000.00"))

    def test_prior_spouse_dsue_refuses_use_after_a_later_spouse_died(self):
        history = {
            "decedent_date_of_death": "2025-12-31",
            "decedent_was_surviving_spouse_confirmed": True,
            "all_elected_prior_spouses_included": True,
            "spouses": [
                {"name": "First spouse", "date_of_death": "2015-10-01",
                 "portability_election": True, "dsue_received": "1000000.00",
                 "uses": [{"gift_date": "2022-06-01", "amount": "200000.00"}]},
                {"name": "Last spouse", "date_of_death": "2020-05-01",
                 "portability_election": True, "dsue_received": "2000000.00",
                 "uses": []},
            ],
        }
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0.00", tax_review=dict(TAX_REVIEW),
                    prior_dsue_review=history)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 706")

    def test_prior_spouse_dsue_requires_line_9b_to_match_section_d(self):
        history = {
            "decedent_date_of_death": "2025-12-31",
            "decedent_was_surviving_spouse_confirmed": True,
            "all_elected_prior_spouses_included": True,
            "spouses": [{"name": "Last spouse", "date_of_death": "2020-05-01",
                         "portability_election": True, "dsue_received": "2000000.00",
                         "uses": []}],
        }
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0.00", tax_review=dict(TAX_REVIEW),
                    prior_dsue_review=history)
        self.assertEqual(ctx.exception.diagnostic.line, "Part II line 9b")

    def test_later_spouse_without_portability_cuts_off_unused_prior_dsue(self):
        history = {
            "decedent_date_of_death": "2025-12-31",
            "decedent_was_surviving_spouse_confirmed": True,
            "all_elected_prior_spouses_included": True,
            "spouses": [
                {"name": "Earlier spouse", "date_of_death": "2015-10-01",
                 "portability_election": True, "dsue_received": "1000000.00",
                 "uses": [{"gift_date": "2016-06-01", "amount": "200000.00"}]},
                {"name": "Later spouse", "date_of_death": "2020-05-01",
                 "portability_election": False, "dsue_received": "0.00", "uses": []},
            ],
        }
        tax_review = dict(TAX_REVIEW, dsue_amount="200000.00")
        result = compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="0.00", tax_review=tax_review,
                         prior_dsue_review=history)
        section_d = result["prior_dsue"]["section_d"]
        self.assertEqual(section_d["1"]["A"], "Later spouse")
        self.assertEqual(section_d["1"]["D"], Decimal("0.00"))
        self.assertEqual(section_d["3"], Decimal("200000.00"))
        self.assertEqual(result["estate_tax"]["9b"], Decimal("200000.00"))
    def test_gross_and_taxable_estate_arithmetic(self):
        gross = dict(GROSS, real_estate="1000000", cash="250000")
        deductions = dict(DEDUCTIONS, debts="50000", charitable_deduction="100000")
        result = compute(tax_year=2025, gross_estate=gross, deductions=deductions,
                         adjusted_taxable_gifts="200000")
        self.assertEqual(result["gross_estate_total"], Decimal("1250000.00"))
        self.assertEqual(result["deductions_total"], Decimal("150000.00"))
        self.assertEqual(result["taxable_estate"], Decimal("1100000.00"))
        self.assertEqual(result["taxable_base_before_credits"], Decimal("1300000.00"))

    def test_zero_floor_is_applied(self):
        result = compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="0")
        self.assertEqual(result["taxable_estate"], Decimal("0.00"))

    def test_unsupported_paths_are_structured(self):
        for kwargs in (
            {"tax_year": 2024},
            {"tax_year": 2025, "portability_election": True},
            {"tax_year": 2025, "gst_tax": True},
            {"tax_year": 2025, "valuation_method": "alternate"},
        ):
            args = dict(gross_estate=GROSS, deductions=DEDUCTIONS,
                        adjusted_taxable_gifts="0", **kwargs)
            with self.assertRaises(DiagnosticError) as ctx:
                compute(**args)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 706")

    def test_missing_category_is_blocked(self):
        incomplete = dict(GROSS)
        del incomplete["cash"]
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gross_estate=incomplete, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0")

    def test_non_string_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=dict(GROSS, cash=1.25),
                    deductions=DEDUCTIONS, adjusted_taxable_gifts="0")
        self.assertEqual(ctx.exception.diagnostic.line, "gross estate cash")

    def test_estate_tax_uses_2025_unified_rates_and_basic_credit(self):
        gross = dict(GROSS, real_estate="15000000.00")
        result = compute(tax_year=2025, gross_estate=gross, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="0.00", tax_review=TAX_REVIEW)
        tax = result["estate_tax"]
        self.assertEqual(tax["6"], Decimal("5945800.00"))
        self.assertEqual(tax["9e"], Decimal("5541800.00"))
        self.assertEqual(tax["12"], Decimal("404000.00"))
        self.assertEqual(tax["22"], Decimal("404000.00"))

    def test_estate_tax_accepts_reviewed_deductions_credits_and_payments(self):
        gross = dict(GROSS, real_estate="15000000.00")
        tax_review = dict(TAX_REVIEW, state_death_tax_deduction="100000.00",
                          foreign_death_tax_credit="10000.00", prior_payments="5000.00")
        result = compute(tax_year=2025, gross_estate=gross, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="0.00", tax_review=tax_review)
        tax = result["estate_tax"]
        self.assertEqual(tax["3c"], Decimal("14900000.00"))
        self.assertEqual(tax["18"], Decimal("354000.00"))
        self.assertEqual(tax["22"], Decimal("349000.00"))

    def test_estate_tax_uses_reviewed_line_7_gift_tax_payable(self):
        gross = dict(GROSS, real_estate="15000000")
        review = dict(TAX_REVIEW, gift_tax_payable="100000")
        result = compute(tax_year=2025, gross_estate=gross, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="1000000", tax_review=review)
        self.assertEqual(result["estate_tax"]["4"], Decimal("1000000.00"))
        self.assertEqual(result["estate_tax"]["5"], Decimal("16000000.00"))
        self.assertEqual(result["estate_tax"]["6"], Decimal("6345800.00"))
        self.assertEqual(result["estate_tax"]["7"], Decimal("100000.00"))
        self.assertEqual(result["estate_tax"]["8"], Decimal("6245800.00"))
        self.assertEqual(result["estate_tax"]["22"], Decimal("704000.00"))

    def test_line_7_history_computes_gift_tax_and_portability_gift_base(self):
        review = dict(TAX_REVIEW, gift_tax_payable="0.00")
        result = compute(
            tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
            adjusted_taxable_gifts="15000000.00", tax_review=review,
            portability_election=True,
            portability_review={"cumulative_gifts_taxed": "1010000.00", "qdot": False,
                                "filing_eligibility_confirmed": True,
                                "eligible_decedent_confirmed": True},
            line7_review={"pre1977_specific_exemption": "0.00",
                          "pre1977_taxable_gifts": "0.00",
                          "special_gift_tax_adjustments_confirmed_zero": True,
                          "periods": [
                {"period": "2025", "taxable_gifts": "15000000.00",
                 "dsue_restored_exclusion_applied": "0.00"}
            ]})
        self.assertEqual(result["estate_tax"]["7"], Decimal("404000.00"))
        self.assertEqual(result["line7_workpaper"]["cumulative_taxable_gifts_taxed"],
                         Decimal("1010000.00"))
        self.assertEqual(result["line7_workpaper"]["part_a"][0]["o"],
                         Decimal("404000.00"))
        self.assertEqual(result["portability"]["section_c"]["2"],
                         Decimal("1010000.00"))
        self.assertEqual(result["portability"]["dsue_amount"],
                         Decimal("0.00"))

    def test_line_7_history_refuses_gift_total_that_does_not_reconcile(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="100000.00", tax_review=dict(TAX_REVIEW),
                    line7_review={"pre1977_specific_exemption": "0.00",
                                  "pre1977_taxable_gifts": "0.00",
                                  "special_gift_tax_adjustments_confirmed_zero": True,
                                  "periods": [
                        {"period": "2025", "taxable_gifts": "90000.00",
                         "dsue_restored_exclusion_applied": "0.00"}
                    ]})
        self.assertEqual(ctx.exception.diagnostic.line, "Line 7 worksheet")

    def test_line_7_history_includes_pre1977_gifts_in_later_cumulative_tax_base(self):
        result = compute(
            tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
            adjusted_taxable_gifts="1000000.00", tax_review=dict(TAX_REVIEW),
            line7_review={"pre1977_specific_exemption": "0.00",
                          "pre1977_taxable_gifts": "100000.00",
                          "special_gift_tax_adjustments_confirmed_zero": True,
                          "periods": [{"period": "2025", "taxable_gifts": "1000000.00",
                                       "dsue_restored_exclusion_applied": "0.00"}]})
        row = result["line7_workpaper"]["part_a"][0]
        self.assertEqual(row["c"], Decimal("100000.00"))
        self.assertEqual(row["e"], Decimal("23800.00"))
        self.assertEqual(row["o"], Decimal("0.00"))

    def test_line_7_history_uses_quarter_periods_and_carries_credit_before_1982(self):
        result = compute(
            tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
            adjusted_taxable_gifts="140000.00", tax_review=dict(TAX_REVIEW),
            line7_review={"pre1977_specific_exemption": "0.00",
                          "pre1977_taxable_gifts": "0.00",
                          "special_gift_tax_adjustments_confirmed_zero": True,
                          "periods": [
                {"period": "1978-Q1", "taxable_gifts": "70000.00",
                 "dsue_restored_exclusion_applied": "0.00"},
                {"period": "1978-Q2", "taxable_gifts": "70000.00",
                 "dsue_restored_exclusion_applied": "0.00"},
            ]})
        first, second = result["line7_workpaper"]["part_a"]
        self.assertEqual(first["k"], Decimal("34000.00"))
        self.assertEqual(second["k"], Decimal("34000.00"))
        self.assertEqual(second["l"], Decimal("15600.00"))
        self.assertEqual(result["estate_tax"]["7"], Decimal("1800.00"))

    def test_line_7_history_requires_confirmation_of_no_special_split_gift_adjustments(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0.00", tax_review=dict(TAX_REVIEW),
                    line7_review={"pre1977_specific_exemption": "0.00",
                                  "pre1977_taxable_gifts": "0.00",
                                  "special_gift_tax_adjustments_confirmed_zero": False,
                                  "periods": []})
        self.assertEqual(ctx.exception.diagnostic.line, "Line 7 worksheet")
        self.assertIn("special treatment", ctx.exception.diagnostic.message)

    def test_line_7_gift_tax_payable_cannot_exceed_line_6(self):
        review = dict(TAX_REVIEW, gift_tax_payable="1")
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0", tax_review=review)
