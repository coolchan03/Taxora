import unittest

from taxora.state_la_credits import (
    LouisianaCreditInputError,
    louisiana_earned_income_credit,
    louisiana_credit_for_taxes_paid_to_other_states,
    louisiana_schedule_c_additional_credits,
    louisiana_stillborn_child_credit,
    louisiana_school_expense_deductions,
    louisiana_schedule_e,
    nonrefundable_childcare_school_readiness,
    refundable_childcare_school_readiness,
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


class LouisianaRefundableChildcareTests(unittest.TestCase):
    def run_credit(self, **overrides):
        values = {
            "federal_agi": 15000,
            "joint_return": False,
            "taxpayer_earned_income": "20000.00",
            "spouse_earned_income": "0.00",
            "expenses_by_dependent": ["4000.00"],
            "qualified_star_counts": {"2": 0, "3": 0, "4": 0, "5": 1},
            "eligibility_reviewed": True,
            "star_evidence_reviewed": True,
        }
        values.update(overrides)
        return refundable_childcare_school_readiness(**values)

    def test_single_dependent_cap_rate_and_school_readiness_hand_case(self):
        result = self.run_credit()
        # $4,000 expenses cap to $3,000; earned-income limit $3,000;
        # 35% = $1,050; 50% = $525; one 5-star dependent doubles to $1,050.
        self.assertEqual(result["worksheet"], {
            "line3_allowed_expenses": "3000.00",
            "line6_allowable_expenses": "3000.00",
            "line8_rate": "0.35",
            "line9_income_adjusted_expenses": "1050.00",
            "line11_refundable_childcare_credit": "525.00",
            "line14a_qualified_expenses": "3000.00",
            "line14b_allowable_expenses": "3000.00",
            "line15_refundable_school_readiness_credit": "1050",
        })

    def test_two_dependents_shared_cap_and_joint_lower_earned_income(self):
        result = self.run_credit(
            federal_agi=23000, joint_return=True,
            taxpayer_earned_income="9000", spouse_earned_income="5000",
            expenses_by_dependent=["4000", "4000"],
            qualified_star_counts={"2": 1, "3": 0, "4": 0, "5": 1})
        # $8,000 caps to $6,000; joint earned-income limit is $5,000;
        # 31% = $1,550; 50% = $775; star factor 2.5 gives $1,937.50 -> $1,938.
        self.assertEqual(result["worksheet"]["line3_allowed_expenses"], "6000.00")
        self.assertEqual(result["worksheet"]["line6_allowable_expenses"], "5000.00")
        self.assertEqual(result["worksheet"]["line8_rate"], "0.31")
        self.assertEqual(result["worksheet"]["line11_refundable_childcare_credit"], "775.00")
        self.assertEqual(result["worksheet"]["line15_refundable_school_readiness_credit"], "1938")

    def test_readiness_counts_may_cover_only_under_six_subset_of_expense_dependents(self):
        result = self.run_credit(expenses_by_dependent=["2000", "2000"],
            qualified_star_counts={"2": 0, "3": 0, "4": 1, "5": 0})
        self.assertEqual(result["worksheet"]["line3_allowed_expenses"], "4000.00")
        self.assertEqual(result["worksheet"]["line15_refundable_school_readiness_credit"], "1050")

    def test_zero_to_25000_rate_boundaries_and_eligibility_refusals(self):
        expected = {0: "0.35", 15000: "0.35", 15001: "0.34", 17001: "0.33",
                    19001: "0.32", 21001: "0.31", 23001: "0.30", 25000: "0.30"}
        for agi, rate in expected.items():
            with self.subTest(agi=agi):
                result = self.run_credit(federal_agi=agi, expenses_by_dependent=["3000"],
                    qualified_star_counts={"2": 1, "3": 0, "4": 0, "5": 0})
                self.assertEqual(result["worksheet"]["line8_rate"], rate)
        for overrides in (
            {"federal_agi": 25001},
            {"joint_return": True, "taxpayer_earned_income": "0", "spouse_earned_income": "1000"},
            {"joint_return": False, "spouse_earned_income": "100"},
            {"eligibility_reviewed": False},
            {"star_evidence_reviewed": False},
        ):
            with self.subTest(refusal=overrides), self.assertRaises(LouisianaCreditInputError):
                self.run_credit(**overrides)

    def test_childcare_credit_does_not_require_a_school_readiness_rating(self):
        result = self.run_credit(qualified_star_counts={"2": 0, "3": 0, "4": 0, "5": 0})
        self.assertEqual(result["worksheet"]["line11_refundable_childcare_credit"], "525.00")
        self.assertEqual(result["worksheet"]["line15_refundable_school_readiness_credit"], "0")


class LouisianaScheduleETests(unittest.TestCase):
    def run_schedule(self, **overrides):
        values = {
            "federal_agi": "100000.00",
            "addbacks": {"2A": "100.00", "2B": "20.00", "2C": "0.00",
                         "2D": "500.00", "2E": "1000.00"},
            "exempt_income": [{"code": "01E", "amount": "300.00"},
                              {"code": "17E", "amount": "2000.00"}],
            "source_eligibility_reviewed": True,
        }
        values.update(overrides)
        return louisiana_schedule_e(**values)

    def test_schedule_e_hand_reconciliation(self):
        # $100,000 AGI + $1,620 add-backs - $2,300 exemptions = $99,320.
        r = self.run_schedule()["schedule_e"]
        self.assertFalse(r["line1_negative_checkbox"])
        self.assertEqual(r["line1_federal_agi_amount"], "100000.00")
        self.assertEqual(r["line3_total"], "101620.00")
        self.assertEqual(r["line4h_total"], "2300.00")
        self.assertEqual(r["line5_louisiana_agi"], "99320.00")
        self.assertEqual(r["form_it540_line7"], "99320.00")

    def test_negative_federal_agi_checkbox_and_zero_floor(self):
        r = self.run_schedule(federal_agi="-1000", addbacks={
            "2A": "0", "2B": "0", "2C": "0", "2D": "0", "2E": "0"},
            exempt_income=[])["schedule_e"]
        self.assertTrue(r["line1_negative_checkbox"])
        self.assertEqual(r["line1_federal_agi_amount"], "1000.00")
        self.assertEqual(r["line5_louisiana_agi"], "0.00")

    def test_schedule_e_rejects_unknown_code_duplicate_and_exemption_over_agi(self):
        for changes in (
            {"source_eligibility_reviewed": False},
            {"addbacks": {"2A": "0", "2B": "0", "2C": "0", "2D": "0"}},
            {"exempt_income": [{"code": "100", "amount": "10"}]},
            {"exempt_income": [{"code": "01E", "amount": "50000"},
                                {"code": "01E", "amount": "1"}]},
            {"exempt_income": [{"code": "01E", "amount": "100001"}]},
        ):
            with self.subTest(changes=changes), self.assertRaises(LouisianaCreditInputError):
                self.run_schedule(**changes)


class LouisianaSchoolExpenseTests(unittest.TestCase):
    def row(self, category, expense, **extra):
        return {"category": category, "qualified_expenses": expense,
                "eligibility_reviewed": True,
                "start_funds_excluded_reviewed": True, **extra}

    def test_three_categories_and_per_dependent_caps(self):
        result = louisiana_school_expense_deductions(dependents=[
            self.row("tuition", "7000"),
            self.row("home_school", "14000"),
            self.row("quality_public", "10000"),
        ])["school_expense_worksheet"]
        # Tuition is 100% to $6,000; the other two are 50%, each capped at $6,000.
        self.assertEqual(result["schedule_e_17e_tuition"], "6000.00")
        self.assertEqual(result["schedule_e_18e_home_school"], "6000.00")
        self.assertEqual(result["schedule_e_19e_quality_public"], "5000.00")

    def test_per_dependent_limits_are_applied_individually(self):
        result = louisiana_school_expense_deductions(dependents=[
            self.row("tuition", "4000"), self.row("tuition", "4000")])
        self.assertEqual(result["school_expense_worksheet"]["schedule_e_17e_tuition"], "8000.00")

    def test_unreviewed_qualification_or_start_funds_refused(self):
        for row in (self.row("tuition", "100", eligibility_reviewed=False),
                    self.row("home_school", "100", start_funds_excluded_reviewed=False),
                    self.row("other", "100"), self.row("tuition", "-1")):
            with self.subTest(row=row), self.assertRaises(LouisianaCreditInputError):
                louisiana_school_expense_deductions(dependents=[row])
        with self.assertRaises(LouisianaCreditInputError):
            louisiana_school_expense_deductions(dependents=[self.row("tuition", "1")] * 7)


class LouisianaScheduleCAdditionalCreditTests(unittest.TestCase):
    def test_playground_credit_36_percent_and_720_cap(self):
        r = louisiana_schedule_c_additional_credits(credits=[
            {"code": "150", "base_amount": "1000", "eligibility_reviewed": True},
            {"code": "155", "base_amount": "1000", "eligibility_reviewed": True},
        ])
        self.assertEqual(r["schedule_c_additional_credits"][0]["credit"], "360.00")
        self.assertEqual(r["schedule_c_additional_credits"][1]["credit"], "720.00")
        r = louisiana_schedule_c_additional_credits(credits=[
            {"code": "150", "base_amount": "5000", "eligibility_reviewed": True}])
        self.assertEqual(r["additional_priority1_credit_total"], "720.00")

    def test_maternal_wellness_credit_is_half_donation_and_tax_limit(self):
        r = louisiana_schedule_c_additional_credits(credits=[
            {"code": "190", "base_amount": "1000", "tax_liability": "600",
             "eligibility_reviewed": True}])
        self.assertEqual(r["additional_priority1_credit_total"], "300.00")
        r = louisiana_schedule_c_additional_credits(credits=[
            {"code": "190", "base_amount": "500", "tax_liability": "1000",
             "eligibility_reviewed": True}])
        self.assertEqual(r["additional_priority1_credit_total"], "250.00")

    def test_schedule_c_rejects_unknown_duplicate_and_unreviewed_credit(self):
        for credits in (
            [{"code": "199", "base_amount": "10", "eligibility_reviewed": True}],
            [{"code": "150", "base_amount": "10", "eligibility_reviewed": True}] * 2,
            [{"code": "155", "base_amount": "10", "eligibility_reviewed": False}],
            [{"code": "190", "base_amount": "10", "tax_liability": "-1", "eligibility_reviewed": True}],
        ):
            with self.subTest(credits=credits), self.assertRaises(LouisianaCreditInputError):
                louisiana_schedule_c_additional_credits(credits=credits)


class LouisianaStillbornCreditTests(unittest.TestCase):
    def test_claimant_mother_with_reviewed_2025_certificate_receives_fixed_credit(self):
        result = louisiana_stillborn_child_credit(stillbirth_in_2025=True,
            claimant_is_named_mother=True, fetal_death_certificate_reviewed=True)
        self.assertEqual(result["schedule_f_credit"], {"code": "76F", "amount": "2000.00"})
        self.assertFalse(result["can_file"])

    def test_each_claim_condition_fails_closed(self):
        for key in ("stillbirth_in_2025", "claimant_is_named_mother",
                    "fetal_death_certificate_reviewed"):
            values = {"stillbirth_in_2025": True, "claimant_is_named_mother": True,
                      "fetal_death_certificate_reviewed": True}
            values[key] = False
            with self.subTest(key=key), self.assertRaises(LouisianaCreditInputError):
                louisiana_stillborn_child_credit(**values)


class LouisianaOtherStateCreditTests(unittest.TestCase):
    def claim(self, **overrides):
        item = {"state": "TX", "net_tax_paid": "1000", "la_income_attributable": "25000",
            "tax_paid_reviewed": True, "withholding_excluded_reviewed": True,
            "other_state_return_filed_reviewed": True, "qualifying_state_reviewed": True,
            "source_records_reviewed": True}
        item.update(overrides)
        return item

    def test_credit_is_lesser_of_tax_paid_or_proportionate_louisiana_liability(self):
        r = louisiana_credit_for_taxes_paid_to_other_states(claims=[self.claim()],
            louisiana_tax_liability="2000", total_louisiana_taxable_income="100000")
        self.assertEqual(r["other_state_credits"][0]["la_proportionate_limit"], "500.00")
        self.assertEqual(r["schedule_c_line1b_candidate"], "500.00")
        r = louisiana_credit_for_taxes_paid_to_other_states(claims=[self.claim(net_tax_paid="100")],
            louisiana_tax_liability="2000", total_louisiana_taxable_income="100000")
        self.assertEqual(r["schedule_c_line1b_candidate"], "100.00")

    def test_zero_income_attributable_duplicate_and_nonqualifying_claims_refused(self):
        r = louisiana_credit_for_taxes_paid_to_other_states(claims=[
            self.claim(la_income_attributable="0")], louisiana_tax_liability="2000",
            total_louisiana_taxable_income="100000")
        self.assertEqual(r["schedule_c_line1b_candidate"], "0.00")
        for claims in (
            [self.claim(), self.claim()],
            [self.claim(state="LA")],
            [self.claim(state="ZZ")],
            [self.claim(qualifying_state_reviewed=False)],
            [self.claim(tax_paid_reviewed=False)],
            [self.claim(withholding_excluded_reviewed=False)],
            [self.claim(other_state_return_filed_reviewed=False)],
            [self.claim(source_records_reviewed=False)],
            [self.claim(la_income_attributable="100001")],
        ):
            with self.subTest(claims=claims), self.assertRaises(LouisianaCreditInputError):
                louisiana_credit_for_taxes_paid_to_other_states(claims=claims,
                    louisiana_tax_liability="2000", total_louisiana_taxable_income="100000")


if __name__ == "__main__":
    unittest.main()
