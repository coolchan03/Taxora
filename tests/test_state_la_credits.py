import unittest

from taxora.state_la_credits import (
    LouisianaCreditInputError,
    louisiana_earned_income_credit,
    nonrefundable_childcare_school_readiness,
)


def run(**overrides):
    inputs = {
        "federal_agi": 30000,
        "federal_childcare_credit": "2000.00",
        "childcare_eligibility_reviewed": True,
        "claimed_louisiana_childcare_credit": True,
        "qualified_star_counts": {"2": 0, "3": 0, "4": 0, "5": 1},
        "star_evidence_reviewed": True,
        "prior_childcare_carryforward": "200.00",
        "prior_school_readiness_carryforward": "300.00",
        "tax_available": "1000.00",
    }
    inputs.update(overrides)
    return nonrefundable_childcare_school_readiness(**inputs)


class LouisianaPriority3CreditTests(unittest.TestCase):
    def test_childcare_and_school_readiness_oldest_credit_order(self):
        result = run()
        self.assertEqual(result["childcare_rate"], "0.30")
        self.assertEqual(result["childcare_credit_available"], "600.00")
        self.assertEqual(result["schedule_j"], {
            "2_current_childcare": "600.00",
            "3_childcare_carryforward": "200.00",
            "4_current_school_readiness": "0.00",
            "5_school_readiness_carryforward": "200.00",
            "total": "1000.00",
        })
        self.assertEqual(result["carryforward_to_2026"], {
            "childcare": "0.00", "school_readiness": "1300.00",
        })

    def test_school_readiness_weighting_and_dollar_rounding(self):
        result = run(federal_agi=40000, federal_childcare_credit="1000.00",
                     prior_childcare_carryforward="0.00",
                     prior_school_readiness_carryforward="0.00",
                     qualified_star_counts={"2": 1, "3": 1, "4": 1, "5": 1},
                     tax_available="10000.00")
        # $100 x (0.5 + 1 + 1.5 + 2) = $500.
        self.assertEqual(result["schedule_j"]["2_current_childcare"], "100.00")
        self.assertEqual(result["schedule_j"]["4_current_school_readiness"], "500.00")

    def test_high_income_childcare_credit_has_25_dollar_cap(self):
        result = run(federal_agi=70000, federal_childcare_credit="1000.00",
                     prior_childcare_carryforward="0", prior_school_readiness_carryforward="0",
                     qualified_star_counts={"2": 0, "3": 0, "4": 0, "5": 0},
                     tax_available="1000")
        self.assertEqual(result["childcare_rate"], "0.10")
        self.assertEqual(result["childcare_credit_available"], "25.00")

    def test_prior_credit_exceeding_tax_carries_current_credit_forward(self):
        result = run(prior_childcare_carryforward="150.00", tax_available="100.00",
                     qualified_star_counts={"2": 0, "3": 0, "4": 0, "5": 0})
        self.assertEqual(result["schedule_j"]["2_current_childcare"], "0.00")
        self.assertEqual(result["schedule_j"]["3_childcare_carryforward"], "100.00")
        self.assertEqual(result["carryforward_to_2026"]["childcare"], "650.00")

    def test_zero_tax_carries_both_current_and_prior_credits(self):
        result = run(tax_available="0.00")
        self.assertEqual(result["schedule_j"]["total"], "0.00")
        self.assertEqual(result["carryforward_to_2026"], {
            "childcare": "800.00", "school_readiness": "1500.00",
        })

    def test_threshold_and_missing_review_evidence_refused(self):
        for inputs in (
            {"federal_agi": 25000},
            {"childcare_eligibility_reviewed": False},
            {"claimed_louisiana_childcare_credit": None},
            {"star_evidence_reviewed": False},
            {"qualified_star_counts": {"5": 1}},
            {"qualified_star_counts": {"2": -1, "3": 0, "4": 0, "5": 0}},
            {"prior_childcare_carryforward": "-1"},
        ):
            with self.subTest(inputs=inputs), self.assertRaises(LouisianaCreditInputError):
                run(**inputs)

    def test_school_readiness_uses_available_credit_even_when_childcare_tax_limited(self):
        result = run(federal_agi=40000, federal_childcare_credit="1000.00",
                     prior_childcare_carryforward="0.00",
                     prior_school_readiness_carryforward="0.00",
                     qualified_star_counts={"2": 0, "3": 0, "4": 0, "5": 1},
                     tax_available="50.00")
        # Worksheet line 4 uses available $100 credit x 2; only $50 can be used on Schedule J.
        self.assertEqual(result["childcare_credit_available"], "100.00")
        self.assertEqual(result["schedule_j"]["2_current_childcare"], "50.00")
        self.assertEqual(result["schedule_j"]["4_current_school_readiness"], "0.00")
        self.assertEqual(result["carryforward_to_2026"]["school_readiness"], "200.00")

    def test_prior_school_readiness_carryforward_precedes_current_credit(self):
        result = run(federal_agi=40000, federal_childcare_credit="1000.00",
                     prior_childcare_carryforward="0.00",
                     prior_school_readiness_carryforward="300.00",
                     qualified_star_counts={"2": 0, "3": 0, "4": 0, "5": 1},
                     tax_available="250.00")
        self.assertEqual(result["schedule_j"]["5_school_readiness_carryforward"], "150.00")
        self.assertEqual(result["schedule_j"]["4_current_school_readiness"], "0.00")
        self.assertEqual(result["carryforward_to_2026"]["school_readiness"], "350.00")

    def test_louisiana_eic_is_five_percent_of_claimed_federal_eic_rounded_to_dollar(self):
        self.assertEqual(louisiana_earned_income_credit(
            federal_eic="3120.00", federal_eic_received=True)["schedule_f_line_8"], "156")
        self.assertEqual(louisiana_earned_income_credit(
            federal_eic="3121.00", federal_eic_received=True)["schedule_f_line_8"], "156")

    def test_louisiana_eic_requires_federal_claim(self):
        with self.assertRaises(LouisianaCreditInputError):
            louisiana_earned_income_credit(federal_eic="100", federal_eic_received=False)


if __name__ == "__main__":
    unittest.main()
