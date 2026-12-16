"""Schedule H asset apportionment uses pinned 2025 Form 1118 instructions."""
import unittest
from decimal import Decimal

from taxora.form1118_schedule_h_assets import compute


def group(code, nf_245a="0", nf_other="0", fin_245a="0", fin_other="0"):
    return {"code": code, "assets_nonfinancial_245a": nf_245a,
            "assets_nonfinancial_other": nf_other, "assets_financial_245a": fin_245a,
            "assets_financial_other": fin_other, "reviewed": True,
            **{f"assets_{kind}_{purpose}_{asset_type}": "0"
               for kind in ("nonfinancial", "financial")
               for purpose in ("related_party", "specific")
               for asset_type in ("245a", "other")},
            "source_id": f"assets-{code.lower()}-2025"}


def request():
    return {
        "tax_year": 2025, "reviewed": True, "asset_value_method": "tax_book",
        "nonfinancial_asset_total": "1000", "nonfinancial_related_party_assets": "0",
        "nonfinancial_specific_assets": "0", "nonfinancial_excluded_assets": "0",
        "financial_asset_total": "0", "financial_related_party_assets": "0",
        "financial_specific_assets": "0", "financial_excluded_assets": "0",
        "interest_nonfinancial_total": "0", "interest_nonfinancial_related_party": "0",
        "interest_nonfinancial_specific": "0", "interest_financial_total": "0",
        "interest_financial_related_party": "0", "interest_financial_specific": "0",
        "stewardship_deductions": "100", "industrial_investor_damages": "50",
        "other_asset_based_deductions": "50",
        "groups": [group("PAS", "100", "200"), group("GEN", "0", "200"),
                   group("US", "100", "400")], "source_id": "corp-asset-ledger-2025",
    }


class Form1118ScheduleHAssetTests(unittest.TestCase):
    def test_assets_apportion_expenses_and_separate_245a_residual(self):
        result = compute(request())
        self.assertEqual(result["foreign_deductions_by_category"], {"PAS": 40, "GEN": 40})
        self.assertEqual(result["foreign_deductions_by_type"], {
            "stewardship": 40, "industrial_investor_damages": 20, "other_asset_based": 20,
            "interest_nonfinancial": 0, "interest_financial": 0})
        self.assertEqual(result["section_245a_deductions"], 40)
        self.assertEqual(result["schedule_b_line8b_adjustment"], -40)
        self.assertEqual(sum(row["stewardship"] for row in result["groups"]), 100)
        self.assertEqual(sum(row["industrial_investor_damages"] for row in result["groups"]), 50)
        self.assertEqual(sum(row["other_asset_based"] for row in result["groups"]), 50)

    def test_financial_and_nonfinancial_asset_denominators_reconcile_independently(self):
        data = request()
        data["nonfinancial_asset_total"] = "800"
        data["financial_asset_total"] = "300"
        data["groups"] = [group("PAS", "0", "200", "100", "0"),
                          group("GEN", "0", "200", "0", "100"),
                          group("US", "0", "400", "0", "100")]
        result = compute(data)
        self.assertEqual(sum(row["assets_nonfinancial"] for row in result["groups"]), 800)
        self.assertEqual(sum(row["assets_financial"] for row in result["groups"]), 300)
        self.assertEqual(result["foreign_deductions_by_category"], {
            "PAS": Decimal("36.36"), "GEN": Decimal("54.55")})

    def test_refuses_unbalanced_assets_missing_residual_and_unreviewed_groups(self):
        data = request()
        data["groups"][0]["assets_nonfinancial_other"] = "199"
        with self.assertRaisesRegex(ValueError, "grouping assets must reconcile"):
            compute(data)
        data = request()
        data["groups"] = data["groups"][:2]
        with self.assertRaisesRegex(ValueError, "must include the U.S. source residual"):
            compute(data)
        data = request()
        data["groups"][0]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "reviewed asset detail"):
            compute(data)

    def test_rejects_245a_assets_in_foreign_branch_category(self):
        data = request()
        data["groups"] = [group("FB", "10", "190"), group("GEN", "0", "200"),
                          group("US", "90", "510")]
        with self.assertRaisesRegex(ValueError, "cannot include section 245A"):
            compute(data)

    def test_interest_uses_separate_financial_bases_and_245a_asset_rows(self):
        data = request()
        data["financial_asset_total"] = "1000"
        data["interest_nonfinancial_total"] = "1000"
        data["interest_financial_total"] = "500"
        data["stewardship_deductions"] = "0"
        data["industrial_investor_damages"] = "0"
        data["other_asset_based_deductions"] = "0"
        data["groups"] = [group("PAS", "100", "300", "0", "100"),
                          group("GEN", "0", "200", "0", "300"),
                          group("US", "100", "300", "0", "600")]
        result = compute(data)
        self.assertEqual(result["foreign_deductions_by_category"], {
            "PAS": Decimal("350.00"), "GEN": Decimal("350.00")})
        self.assertEqual(result["section_245a_deductions"], Decimal("200.00"))
        self.assertEqual(result["form_lines"]["1a"]["interest_nonfinancial"], Decimal("1000.00"))
        self.assertEqual(result["form_lines"]["1a"]["interest_financial"], Decimal("500.00"))

    def test_line_1b_interest_allocates_to_schedule_a_and_245a_by_related_assets(self):
        data = request()
        data["nonfinancial_asset_total"] = "1200"
        data["nonfinancial_related_party_assets"] = "100"
        data["nonfinancial_specific_assets"] = "100"
        data["interest_nonfinancial_total"] = "50"
        data["interest_nonfinancial_related_party"] = "50"
        data["groups"] = [group("PAS", "100", "200"), group("GEN", "0", "200"),
                          group("US", "100", "400")]
        data["groups"][0]["assets_nonfinancial_related_party_245a"] = "50"
        data["groups"][1]["assets_nonfinancial_related_party_other"] = "50"
        data["groups"][1]["assets_nonfinancial_specific_other"] = "100"
        result = compute(data)
        self.assertEqual(result["foreign_direct_interest_by_category"], {
            "PAS": Decimal("0.00"), "GEN": Decimal("25.00")})
        self.assertEqual(result["foreign_deductions_by_category"], {
            "PAS": Decimal("40.00"), "GEN": Decimal("40.00")})
        self.assertEqual(result["section_245a_deductions"], Decimal("65.00"))
        self.assertEqual(result["groups"][0]["interest_nonfinancial"], Decimal("25.00"))
        self.assertEqual(result["groups"][1]["interest_nonfinancial"], Decimal("25.00"))
        self.assertEqual(result["form_lines"]["2"]["interest_nonfinancial"], Decimal("0.00"))
        self.assertEqual(result["form_lines"]["1b"]["interest_nonfinancial"], Decimal("50.00"))
        self.assertEqual(result["form_lines"]["1c"]["interest_nonfinancial"], Decimal("0.00"))

    def test_line_1c_interest_refuses_without_direct_income_source_workpaper(self):
        data = request()
        data["nonfinancial_specific_assets"] = "100"
        data["groups"][0]["assets_nonfinancial_other"] = "100"
        data["groups"][1]["assets_nonfinancial_specific_other"] = "100"
        data["interest_nonfinancial_total"] = "50"
        data["interest_nonfinancial_specific"] = "50"
        with self.assertRaisesRegex(ValueError, "line 1c interest needs its direct-income"):
            compute(data)

    def test_related_party_interest_cannot_exceed_line_1a_total(self):
        data = request()
        data["nonfinancial_asset_total"] = "1100"
        data["nonfinancial_related_party_assets"] = "100"
        data["interest_nonfinancial_total"] = "10"
        data["interest_nonfinancial_related_party"] = "20"
        data["groups"][0]["assets_nonfinancial_related_party_other"] = "100"
        with self.assertRaisesRegex(ValueError, "line 1b and 1c interest cannot exceed line 1a"):
            compute(data)

    def test_specific_interest_requires_grouped_assets_to_reconcile_to_form_lines(self):
        data = request()
        data["nonfinancial_related_party_assets"] = "50"
        data["groups"][0]["assets_nonfinancial_other"] = "150"
        data["groups"][0]["assets_nonfinancial_related_party_other"] = "25"
        with self.assertRaisesRegex(ValueError, "related party assets must reconcile"):
            compute(data)

    def test_rounding_remainder_never_allocates_to_zero_basis_group(self):
        data = request()
        data["interest_nonfinancial_total"] = "1"
        data["stewardship_deductions"] = "0"
        data["industrial_investor_damages"] = "0"
        data["other_asset_based_deductions"] = "0"
        data["groups"] = [group("PAS", "0", "333.33"),
                          group("GEN", "0", "333.33"),
                          group("US", "333.34", "0")]
        result = compute(data)
        us = next(item for item in result["groups"] if item["code"] == "US")
        self.assertEqual(us["interest_nonfinancial_other"], Decimal("0.00"))
        self.assertEqual(us["interest_nonfinancial_245a"], Decimal("0.34"))


if __name__ == "__main__":
    unittest.main()
