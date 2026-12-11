"""Coverage registry validation (TAXORA_REMAINING item 1.2): complete declared grid, uniqueness,
schema and status invariants, installed package ids, completeness claims.
Source for the packages: the package constants in each taxora module (see coverage.py)."""
import copy
import unittest
from taxora.coverage import registry, validate_registry, expected_grid


class RegistryValidation(unittest.TestCase):
    def test_generated_registry_is_valid(self):
        self.assertEqual(validate_registry(registry(2026)), [])

    def test_grid_matches_declared_keys(self):
        reg = registry(2026)
        keys = {(r["tax_year"], r["jurisdiction"], r["form"], r["item_type"]) for r in reg["entries"]}
        self.assertEqual(keys, expected_grid(2026))

    def test_missing_row_reported(self):
        reg = registry(2026)
        reg["entries"] = [r for r in reg["entries"] if not (r["tax_year"] == 2025 and r["form"] == "1040")]
        self.assertTrue(any("missing" in e for e in validate_registry(reg)))

    def test_duplicate_row_reported(self):
        reg = registry(2026)
        reg["entries"].append(copy.deepcopy(reg["entries"][0]))
        self.assertTrue(any("declared 2 times" in e for e in validate_registry(reg)))

    def test_unknown_status_reported(self):
        reg = registry(2026)
        reg["entries"][0]["calculation"] = "complete"
        self.assertTrue(any("unknown status" in e for e in validate_registry(reg)))

    def test_partial_without_installed_package_reported(self):
        reg = registry(2026)
        row = next(r for r in reg["entries"] if r["calculation"] == "partial")
        row["package"] = "2099.US.FAKE.0.0.0"
        self.assertTrue(any("no installed package" in e for e in validate_registry(reg)))

    def test_unsupported_with_package_reported(self):
        reg = registry(2026)
        row = next(r for r in reg["entries"] if r["calculation"] == "unsupported")
        row["package"] = next(r["package"] for r in reg["entries"] if r["calculation"] == "partial")
        self.assertTrue(any("must not name a package" in e for e in validate_registry(reg)))

    def test_completeness_claim_reported(self):
        reg = registry(2026)
        reg["entries"][0]["return_complete"] = True
        reg["entries"][0]["government_print"] = "supported"
        errs = validate_registry(reg)
        self.assertTrue(any("return_complete" in e for e in errs))
        self.assertTrue(any("government_print" in e for e in errs))

    def test_schema_and_horizon_reported(self):
        reg = registry(2026)
        reg["schema"] = "other"
        self.assertTrue(any("schema" in e for e in validate_registry(reg)))
        reg = registry(2026)
        reg["through_tax_year"] = 3000
        self.assertTrue(any("horizon" in e for e in validate_registry(reg)))


if __name__ == "__main__":
    unittest.main()
