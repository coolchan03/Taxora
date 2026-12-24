"""2025 Form 1118 Schedule B math; pinned Form 1118 and instructions pp. 2-3, 13-15."""
import unittest
from decimal import Decimal

from taxora.form1118 import compute


def empty_schedule_k(code="PAS"):
    return {
        "schema": "taxora/form1118-schedule-k-carryforward/1", "tax_year": 2025,
        "category": code,
        "opening_vintages": [dict(origin_year=year, amount="0", source_id=f"prior-K-{year}",
                                   reviewed=True) for year in range(2015, 2025)],
        "adjustments": [], "adjustments_reviewed": True, "adjustments_source_id": "no-adjustments-review",
        "carryback_to_prior_year": dict(amount="0", prior_year_excess_limitation="0",
                                         source_id="no-carryback-review", reviewed=True),
        "reviewed": True,
    }


def category(code="PAS", **changes):
    row = {
        "code": code, "schedule_a_line17": "30000", "taxes_paid_accrued": "8000",
        "taxes_suspended_909": "0", "taxes_deemed_paid": "0", "schedule_g_reductions": "0",
        "high_tax_reclass": "0", "carrybacks_carryovers": "0", "worldwide_taxable_income": "100000",
        "line8b_adjustment": "0", "limitation_increase_960c": "0", "schedule_j_required": False,
        "source_id": f"workpaper-{code}", "reviewed": True,
        "schedule_k": empty_schedule_k(code),
    }
    row.update(changes)
    return row


def request(categories=None, *, tax="21000", boycott="0"):
    categories = [category()] if categories is None else categories
    from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS
    rows = []
    country_codes = ("CA", "GB", "FR")
    for index, item in enumerate(categories):
        income = dict.fromkeys(INCOME_COLUMNS, "0")
        income["sales"] = str(item["schedule_a_line17"])
        rows.append({"category": item["code"], "foreign_taxpayer_id": "Unrelated code",
                     "country_code": country_codes[index],
                     "currency_gain_code": None, "currency_loss_code": None, "income": income,
                     "deductions": dict.fromkeys(DEDUCTION_COLUMNS, "0"),
                     "apportioned_deductions": "0", "net_operating_loss_deduction": "0",
                     "source_id": f"foreign-ledger-{index}", "reviewed": True})
    return {"tax_year": 2025, "reviewed": True, "us_tax_liability": tax,
            "categories": categories, "schedule_a_rows": rows,
            "boycott_reduction": boycott, "boycott_reviewed": True, "boycott_source_id": "review-5713"}


class Form1118Tests(unittest.TestCase):
    def test_category_limitation_and_part_iii_summary(self):
        result = compute(request())
        row = result["categories"][0]
        self.assertEqual((row["line6"], row["line9"], row["line11"], row["line14"]),
                         (Decimal("8000.00"), Decimal("0.300000"), Decimal("6300.00"), Decimal("6300.00")))
        self.assertEqual((result["part_iii_line7"], result["part_iii_line10"]),
                         (Decimal("6300.00"), Decimal("6300.00")))

    def test_schedule_a_calculated_line17_must_tie_to_each_schedule_b_category(self):
        from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS
        data = request()
        income = dict.fromkeys(INCOME_COLUMNS, "0")
        income["sales"] = "30000"
        data["schedule_a_rows"] = [{
            "category": "PAS", "foreign_taxpayer_id": "Unrelated code", "country_code": "CA",
            "currency_gain_code": None, "currency_loss_code": None, "income": income,
            "deductions": dict.fromkeys(DEDUCTION_COLUMNS, "0"),
            "apportioned_deductions": "0", "net_operating_loss_deduction": "0",
            "source_id": "foreign-sales-ledger", "reviewed": True,
        }]
        result = compute(data)
        self.assertEqual(result["schedule_a"]["categories"]["PAS"]["line17"], Decimal("30000.00"))
        data["categories"][0]["schedule_a_line17"] = "29999"
        with self.assertRaisesRegex(ValueError, "must match the Schedule B input"):
            compute(data)

    def test_schedule_h_asset_allocations_reconcile_to_schedule_a_column14(self):
        from tests.test_form1118_schedule_h_assets import request as h_request
        data = request([category("PAS", schedule_a_line17="29960"),
                        category("GEN", schedule_a_line17="29960")])
        for row in data["schedule_a_rows"]:
            row["income"]["sales"] = "30000"
        data["schedule_a_rows"][0]["apportioned_deductions"] = "40"
        data["schedule_a_rows"][1]["apportioned_deductions"] = "40"
        data["schedule_h_assets"] = h_request()
        result = compute(data)
        self.assertEqual(result["schedule_h_assets"]["foreign_deductions_by_category"],
                         {"PAS": Decimal("40.00"), "GEN": Decimal("40.00")})
        self.assertEqual(result["categories"][0]["line8b"], Decimal("-40.00"))
        self.assertEqual(result["categories"][0]["line8c"], Decimal("100040.00"))
        data["schedule_a_rows"][0]["apportioned_deductions"] = "39"
        with self.assertRaisesRegex(ValueError, "column 14 must match Schedule H"):
            compute(data)

    def test_schedule_h_interest_flows_into_schedule_a_and_line8b(self):
        from tests.test_form1118_schedule_h_assets import group, request as h_request
        data = request([category("PAS"), category("GEN")])
        for row in data["schedule_a_rows"]:
            row["income"]["sales"] = "30350"
            row["apportioned_deductions"] = "350"
        h = h_request()
        h["financial_asset_total"] = "1000"
        h["interest_nonfinancial_total"] = "1000"
        h["interest_financial_total"] = "500"
        h["stewardship_deductions"] = "0"
        h["industrial_investor_damages"] = "0"
        h["other_asset_based_deductions"] = "0"
        h["groups"] = [group("PAS", "100", "300", "0", "100"),
                        group("GEN", "0", "200", "0", "300"),
                        group("US", "100", "300", "0", "600")]
        data["schedule_h_assets"] = h
        result = compute(data)
        self.assertEqual(result["schedule_a"]["categories"]["PAS"]["line17"], Decimal("30000.00"))
        self.assertEqual(result["schedule_a"]["categories"]["GEN"]["line17"], Decimal("30000.00"))
        self.assertEqual(result["schedule_h_assets"]["foreign_deductions_by_category"], {
            "PAS": Decimal("350.00"), "GEN": Decimal("350.00")})
        self.assertEqual([item["line8b"] for item in result["categories"]],
                         [Decimal("-200.00"), Decimal("-200.00")])

    def test_schedule_h_specific_interest_is_schedule_a_allocable_deduction(self):
        from tests.test_form1118_schedule_h_assets import group, request as h_request
        data = request([category("PAS"), category("GEN")])
        for row in data["schedule_a_rows"]:
            row["income"]["sales"] = "30000"
        data["schedule_a_rows"][1]["income"]["sales"] = "30025"
        h = h_request()
        h["nonfinancial_asset_total"] = "1200"
        h["nonfinancial_related_party_assets"] = "100"
        h["nonfinancial_specific_assets"] = "100"
        h["interest_nonfinancial_total"] = "50"
        h["interest_nonfinancial_related_party"] = "50"
        h["stewardship_deductions"] = "0"
        h["industrial_investor_damages"] = "0"
        h["other_asset_based_deductions"] = "0"
        h["groups"] = [group("PAS", "100", "200"), group("GEN", "0", "200"),
                        group("US", "100", "400")]
        h["groups"][0]["assets_nonfinancial_related_party_245a"] = "50"
        h["groups"][1]["assets_nonfinancial_related_party_other"] = "50"
        h["groups"][1]["assets_nonfinancial_specific_other"] = "100"
        data["schedule_h_assets"] = h
        result = compute(data)
        self.assertEqual(result["schedule_a"]["categories"]["PAS"]["line17"],
                         Decimal("30000.00"))
        self.assertEqual(result["schedule_a"]["categories"]["GEN"]["line13k"],
                         Decimal("25.00"))
        self.assertEqual(result["schedule_a"]["categories"]["GEN"]["line17"],
                         Decimal("30000.00"))
        self.assertEqual([item["line8b"] for item in result["categories"]],
                         [Decimal("-25.00"), Decimal("-25.00")])

    def test_schedule_h_part_iii_product_damages_reconcile_to_schedule_a_column14(self):
        from tests.test_form1118_schedule_h_part_iii import request as damages_request
        data = request([category("PAS"), category("GEN")])
        for row, income, deduction in zip(data["schedule_a_rows"], ("30250", "30125"), ("250", "125")):
            row["income"]["sales"] = income
            row["apportioned_deductions"] = deduction
        data["schedule_h_part_iii"] = damages_request()
        result = compute(data)
        self.assertEqual(result["schedule_h_part_iii"]["foreign_deductions_by_category"], {
            "PAS": Decimal("250.00"), "GEN": Decimal("125.00")})
        self.assertEqual(result["schedule_a"]["categories"]["PAS"]["line17"], Decimal("30000.00"))
        self.assertEqual(result["schedule_a"]["categories"]["GEN"]["line17"], Decimal("30000.00"))
        self.assertEqual(result["schedule_h_schedule_a"]["foreign_deductions_by_category"], {
            "PAS": Decimal("250.00"), "GEN": Decimal("125.00")})
        data["schedule_a_rows"][0]["apportioned_deductions"] = "249"
        with self.assertRaisesRegex(ValueError, "column 14 must match Schedule H Part II/III"):
            compute(data)

    def test_schedule_h_officer_compensation_flows_to_schedule_a_and_line8b(self):
        from tests.test_form1118_schedule_h_part_iii import request as h_part_iii_request
        data = request([category("PAS", schedule_a_line17="29812.50"),
                        category("GEN", schedule_a_line17="29875.00")])
        for row, income, deduction in zip(data["schedule_a_rows"], ("30000", "30000"),
                                          ("187.50", "125")):
            row["income"]["sales"] = income
            row["apportioned_deductions"] = deduction
        h = h_part_iii_request()
        h["claims"] = [{
            "claim_id": "officer-comp-1", "claim_type": "officers_compensation",
            "income_class": "all gross income supported by officer services",
            "expense": "1000", "gross_income_by_group": {
                "PAS": "2000", "GEN": "1000", "US": "5000"},
            "section_245a_gross_income_by_group": {"PAS": "500", "GEN": "0", "US": "2500"},
            "reasonable_method_reviewed": True, "source_id": "payroll-1",
            "gross_income_source_id": "income-1", "reviewed": True,
        }]
        data["schedule_h_part_iii"] = h
        result = compute(data)
        self.assertEqual(result["categories"][0]["line8b"], Decimal("-375.00"))
        self.assertEqual(result["categories"][0]["line8c"], Decimal("100375.00"))
        self.assertEqual(result["schedule_a"]["categories"]["PAS"]["line14"], Decimal("187.50"))
        self.assertEqual(result["schedule_a"]["categories"]["GEN"]["line14"], Decimal("125.00"))

    def test_schedule_k_fifo_carryover_is_reconciled_to_schedule_b_line5(self):
        data = request([category(taxes_paid_accrued="5000", carrybacks_carryovers="100")])
        data["categories"][0]["schedule_k"]["opening_vintages"][0]["amount"] = "100"
        result = compute(data)
        self.assertEqual(result["categories"][0]["line5"], Decimal("100.00"))
        self.assertEqual(result["categories"][0]["schedule_k"]["line4_total"], Decimal("-100.00"))
        self.assertEqual(result["categories"][0]["schedule_k"]["line8_total"], Decimal("0.00"))
        data["categories"][0]["carrybacks_carryovers"] = "99"
        with self.assertRaisesRegex(ValueError, "line 5 must equal Schedule K"):
            compute(data)

    def test_credit_is_limited_by_foreign_tax_paid(self):
        result = compute(request([category(taxes_paid_accrued="1000")]))
        self.assertEqual(result["categories"][0]["line14"], Decimal("1000.00"))

    def test_part_three_caps_sum_of_category_credits_at_us_tax(self):
        result = compute(request([category("PAS", schedule_a_line17="40000"),
                                  category("GEN", schedule_a_line17="40000"),
                                  category("FB", schedule_a_line17="40000")], tax="10000"))
        self.assertEqual(result["part_iii_line7"], Decimal("12000.00"))
        self.assertEqual(result["part_iii_line8"], Decimal("10000.00"))
        self.assertEqual(result["part_iii_line10"], Decimal("10000.00"))

    def test_boycott_reduction_applies_after_overall_limit(self):
        result = compute(request(boycott="125"))
        self.assertEqual(result["part_iii_line10"], Decimal("6175.00"))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute(request(boycott="7000"))

    def test_negative_line8b_adjustment_increases_worldwide_denominator(self):
        result = compute(request([category(line8b_adjustment="-10000")]))
        row = result["categories"][0]
        self.assertEqual(row["line8c"], Decimal("110000.00"))
        self.assertEqual(row["line9"], Decimal("0.272727"))

    def test_refuses_schedule_j_loss_or_recharacterization_adjustment(self):
        with self.assertRaisesRegex(ValueError, "give schedule_j"):
            compute(request([category(schedule_j_required=True)]))

    def test_schedule_j_odl_recapture_sets_line_7(self):
        # PAS 30,000 of 100,000; U.S. source 70,000; ODL 20,000 in PAS is recaptured (50% of 70,000 = 35,000
        # is enough): line 7 = 50,000, fraction 0.5, line 11 = 10,500; line 14 = taxes 8,000.
        q = request([category(schedule_j_required=True)])
        q["schedule_j"] = {"line8c": "100000", "odl_balances": {"PAS": "20000"}}
        row = compute(q)["categories"][0]
        self.assertEqual((row["line7"], row["line11"], row["line14"]),
                         (Decimal("50000.00"), Decimal("10500.00"), Decimal("8000.00")))

    def test_refuses_unsupported_category_instead_of_treating_it_as_general(self):
        with self.assertRaisesRegex(ValueError, "PAS, GEN"):
            compute(request([category("901j")]))

    def test_line9_is_capped_at_one_when_foreign_income_exceeds_worldwide(self):
        result = compute(request([category(schedule_a_line17="150000")]))
        self.assertEqual(result["categories"][0]["line9"], Decimal("1"))
        self.assertEqual(result["categories"][0]["line11"], Decimal("21000.00"))

    def test_malformed_category_code_fails_with_validation_error(self):
        with self.assertRaisesRegex(ValueError, "PAS, GEN"):
            compute(request([category(code=["PAS"])]))

    def test_unknown_root_fields_and_unreviewed_boycott_decision_fail_closed(self):
        data = request()
        data["foreign_tax_credit"] = "6300"
        with self.assertRaisesRegex(ValueError, "complete 2025 Form 1118"):
            compute(data)
        data = request()
        data["boycott_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "boycott reduction"):
            compute(data)
        data = request()
        del data["schedule_a_rows"]
        with self.assertRaisesRegex(ValueError, "Schedule A and Schedule B"):
            compute(data)


if __name__ == "__main__":
    unittest.main()


class ScheduleCWiringTests(unittest.TestCase):
    def test_taxes_deemed_paid_tie_to_schedule_c(self):
        rows = [{"reference_id": "100011", "column6": "1000000", "column7": "5000", "column8a": "800000"}]
        ok = category(taxes_deemed_paid="4000")
        ok["schedule_c"] = rows
        self.assertIsNotNone(compute(request([ok])))
        bad = category(taxes_deemed_paid="3999")
        bad["schedule_c"] = rows
        with self.assertRaisesRegex(ValueError, "Schedule C column 10"):
            compute(request([bad]))


class Category951ATests(unittest.TestCase):
    def test_951a_category_with_schedule_d_and_no_carryover(self):
        # 951A: 30,000 of 100,000 -> limit 6,300; taxes deemed paid = Schedule D column 4: 60,000 x 80% (GILTI
        # 400,000 / 500,000) = 48,000 x 80% = 38,400 -- capped by the limit; no Schedule K.
        sched_d = {"part1": [{"reference_id": "1", "column5": "300000", "column6": "1000000", "column8": "100000"},
                             {"reference_id": "2", "column5": "200000", "column6": "400000", "column8": "60000"}],
                   "gilti": "400000"}
        row = category("951A", taxes_paid_accrued="0", taxes_deemed_paid="38400", schedule_k=None)
        row["schedule_d"] = sched_d
        result = compute(request([row]))["categories"][0]
        self.assertEqual((result["line2"], result["line11"], result["line14"]),
                         (Decimal("38400.00"), Decimal("6300.00"), Decimal("6300.00")))
        with self.assertRaisesRegex(ValueError, "904"):
            compute(request([category("951A", carrybacks_carryovers="1", schedule_k=None)]))
