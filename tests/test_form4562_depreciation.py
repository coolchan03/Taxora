import copy
import unittest

from taxora.form4562_depreciation import calculate, review_record, SCHEMA, SCOPE
from taxora.individual_payroll import WorkpaperError
from taxora.diagnostics import DiagnosticError


def _base(assets):
    return {
        "schema": SCHEMA,
        "tax_year": 2025,
        "client_id": "CLIENT-SYN-001",
        "return_id": "RET-SYN-001",
        "revision_id": "REV-SYN-001",
        "scope": {k: True for k in SCOPE},
        "assets": assets,
    }


def _asset(**over):
    a = {
        "asset_id": "ASSET-1",
        "description": "Synthetic office equipment",
        "basis": "10000.00",
        "business_use_percent": 100,
        "placed_in_service_year": 2025,
        "recovery_years": 7,
    }
    a.update(over)
    return a


class ReviewRecordTests(unittest.TestCase):
    def test_review_record_matches_calculation_contract(self):
        self.assertEqual(review_record(_base([_asset()]))["total_depreciation"],
                         calculate(_base([_asset()]))["total_depreciation"])


class Form4562DepreciationTests(unittest.TestCase):
    def test_first_year_seven_year_full_business_use(self):
        out = calculate(_base([_asset()]))
        self.assertEqual(out["assets"][0]["recovery_year"], 1)
        self.assertEqual(out["assets"][0]["depreciation"], "1429.00")
        self.assertEqual(out["total_depreciation"], "1429.00")

    def test_business_use_applied_before_depreciation(self):
        out = calculate(_base([_asset(business_use_percent=50)]))
        self.assertEqual(out["assets"][0]["depreciable_basis"], "5000.00")
        self.assertEqual(out["assets"][0]["depreciation"], "714.50")

    def test_later_year_uses_later_recovery_row(self):
        out = calculate(_base([_asset(placed_in_service_year=2023)]))
        self.assertEqual(out["assets"][0]["recovery_year"], 3)
        self.assertEqual(out["assets"][0]["depreciation"], "1749.00")

    def test_asset_before_placed_in_service_year_has_no_depreciation(self):
        out = calculate(_base([_asset(placed_in_service_year=2026)]))
        self.assertIsNone(out["assets"][0]["recovery_year"])
        self.assertEqual(out["total_depreciation"], "0.00")

    def test_fully_recovered_asset_has_no_depreciation(self):
        out = calculate(_base([_asset(placed_in_service_year=2017)]))
        self.assertIsNone(out["assets"][0]["recovery_year"])
        self.assertEqual(out["total_depreciation"], "0.00")

    def test_total_sums_assets(self):
        # 7-year on 10000.00 -> 1429.00; 3-year on 2000.00 -> 33.33% = 666.60.
        out = calculate(_base([_asset(), _asset(asset_id="ASSET-2", basis="2000.00", recovery_years=3)]))
        self.assertEqual(out["assets"][1]["depreciation"], "666.60")
        self.assertEqual(out["total_depreciation"], "2095.60")

    def test_unreviewed_scope_rejected(self):
        q = _base([_asset()])
        q["scope"]["business_use_percentages_reviewed"] = False
        with self.assertRaises(WorkpaperError):
            calculate(q)

    def test_duplicate_asset_rejected(self):
        with self.assertRaises(DiagnosticError) as ctx:
            calculate(_base([_asset(), _asset()]))
        self.assertEqual(ctx.exception.diagnostic.line, "Part III")

    def test_bad_business_use_rejected(self):
        for bad in (0, 101, 50.5, "50"):
            with self.subTest(bad=bad):
                with self.assertRaises(WorkpaperError):
                    calculate(_base([_asset(business_use_percent=bad)]))

    def test_unsupported_recovery_period_rejected(self):
        with self.assertRaises(WorkpaperError):
            calculate(_base([_asset(recovery_years=4)]))

    def test_wrong_tax_year_rejected(self):
        q = _base([_asset()])
        q["tax_year"] = 2024
        with self.assertRaises(DiagnosticError) as ctx:
            calculate(q)
        self.assertEqual(ctx.exception.diagnostic.form, "Form 4562")

    def test_empty_inventory_rejected(self):
        with self.assertRaises(WorkpaperError):
            calculate(_base([]))

    def test_invalid_basis_string_rejected(self):
        with self.assertRaises(WorkpaperError):
            calculate(_base([_asset(basis="1,000.00")]))

    def test_input_not_mutated(self):
        q = _base([_asset()])
        snapshot = copy.deepcopy(q)
        calculate(q)
        self.assertEqual(q, snapshot)


if __name__ == "__main__":
    unittest.main()
