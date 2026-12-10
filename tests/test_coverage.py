import unittest
import json
from pathlib import Path
from taxora.coverage import coverage, registry, validate_registry

class CoverageTests(unittest.TestCase):
    def test_checked_in_coverage_snapshot_matches_generator(self):
        snapshot = Path(__file__).resolve().parents[1] / "registry" / "coverage.json"
        self.assertEqual(json.loads(snapshot.read_text(encoding="utf-8")), registry())

    def test_unlisted_combination_is_unsupported(self):
        result = coverage(2024, "US-TX-HOUSTON", "unknown-local-form")
        self.assertEqual(result["calculation"], "unsupported")
        self.assertFalse(result["return_complete"])
    def test_only_selected_package_is_partial(self):
        result = registry(2026)
        self.assertEqual(result["minimum_tax_year"], 2010)
        partial = [x for x in result["entries"] if x["calculation"] == "partial"]
        self.assertEqual({(x["tax_year"], x["form"], x["item_type"]) for x in partial},
             {(2024,"1120-H","form"), (2025,"1120-H","form"), (2025,"1040-NR","form"), (2025,"1041","form"), (2025,"990-N","form"), (2025,"990-EZ","form"), (2025,"709","form"), (2025,"706","form"), (2025,"IT-540","form"), (2025,"80-105","form"), (2025,"Schedule-SE","schedule"), (2025,"8959","schedule"),
             (2026,"regular-income-tax","worksheet"),
             (2026,"individual-income-tax","jurisdiction-family"),
             (2026,"corporate-income-tax","jurisdiction-family"),
             (2026,"franchise-tax","jurisdiction-family"),
             (2025,"employment-tax","worksheet"), (2025,"excess-social-security","worksheet"),
             (2025,"Schedule-A","schedule"), (2025,"Schedule-1-A","schedule"),
             (2025,"individual-deductions","worksheet"), (2025,"1040-settlement","worksheet"),
             (2025,"optional-sales-tax","worksheet"), (2025,"8606","schedule"),
             (2025,"retirement-income","worksheet"), (2025,"simplified-pension","worksheet"),
             (2025,"social-security-benefits","worksheet"), (2025,"individual-income","worksheet"), (2025,"8995","schedule"),
             (2025,"regular-income-tax","worksheet"), (2025,"qualified-dividends-capital-gain-tax","worksheet"),
             (2025,"individual-tax-chain","worksheet"), (2025,"8812","schedule"), (2025,"8863","schedule"),
             (2025,"child-dependent-credits","worksheet"),
             (2025,"1120-Schedule-L","schedule"), (2025,"1120-Schedule-M-1","schedule"),
             (2025,"1120-Schedule-M-2","schedule"), (2025,"1120-book-reconciliation","worksheet"),
             (2025,"1120-ordinary-income","worksheet"),
             (2025,"1120-Form-8990","schedule"),
             (2025,"1120-NOL","worksheet"),
             (2025,"1120-cash-charity","worksheet"),
             (2025,"1120-Schedule-J","schedule"),
             (2025,"1120-tax-settlement","worksheet"),
             (2025,"1120-ordinary-return-chain","worksheet"),
             (2025,"1120-S-Schedule-K-1","schedule"),
             (2025,"1120-S-shareholder-allocation","worksheet"),
             (2025,"7203","schedule"), (2025,"7203-shareholder-basis","worksheet"),
             (2025,"1065-ordinary-income","worksheet"), (2025,"1065-Schedule-K-1","schedule"),
             (2025,"1065-fixed-allocation","worksheet"), (2025,"1065-outside-basis","worksheet"),
             (2025,"6198","schedule"), (2025,"8582","schedule"),
             (2025,"at-risk","worksheet"), (2025,"passive-loss","worksheet"),
             (2025,"ordinary-loss-limitations","worksheet"), (2025,"461","schedule"), (2025,"excess-business-loss","worksheet"), (2025,"172","schedule"), (2025,"individual-nol-continuity","worksheet"), (2025,"linked-k1-source-review","worksheet"), (2025,"linked-k1-basis-review","worksheet"), (2025,"linked-k1-activity-review","worksheet"),(2025,"linked-k1-nol-chain-review","worksheet"), (2025,"linked-k1-income-review","worksheet"),(2025,"linked-k1-tax-review","worksheet")})
        self.assertFalse(any(x["return_complete"] for x in result["entries"]))
        self.assertTrue(all(x["tax_year"] >= 2010 for x in result["entries"]))
    def test_year_bounds(self):
        for year in (2009, True, 2101):
            with self.assertRaises(ValueError):
                registry(year)

    def test_registry_explicitly_marks_historical_paths_unsupported(self):
        result = registry(2024)
        row = next(entry for entry in result["entries"]
                   if (entry["tax_year"], entry["jurisdiction"], entry["form"], entry["item_type"])
                   == (2023, "US", "1040", "form"))
        self.assertEqual(row["calculation"], "unsupported")
        self.assertIsNone(row["package"])

    def test_registry_rejects_missing_year_package_path(self):
        result = registry(2025)
        result["entries"].pop()
        with self.assertRaises(ValueError):
            validate_registry(result)

    def test_registry_rejects_contradictory_coverage_claims(self):
        for change in ("validated_without_package", "complete_unsupported"):
            result = registry(2025)
            row = result["entries"][0]
            if change == "validated_without_package":
                row["calculation"] = "validated"
                row["package"] = None
            else:
                row["return_complete"] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_registry(result)

        result = registry(2025)
        supported = next(entry for entry in result["entries"]
                         if entry["calculation"] == "partial")
        supported["package"] = "2025.US.1040.unrelated"
        with self.assertRaises(ValueError):
            validate_registry(result)

    def test_registry_integrity_contract(self):
        result = registry(2025)
        self.assertTrue(validate_registry(result))

    def test_registry_rejects_duplicate_or_inconsistent_rows(self):
        result = registry(2025)
        result["entries"].append(dict(result["entries"][0]))
        with self.assertRaises(ValueError):
            validate_registry(result)

        result = registry(2025)
        result["default_status"] = "partial"
        with self.assertRaises(ValueError):
            validate_registry(result)

        result = registry(2025)
        result["entries"][0]["government_print"] = "bogus"
        with self.assertRaises(ValueError):
            validate_registry(result)

        result = registry(2025)
        result["entries"][0]["calculation"] = "partial"
        with self.assertRaises(ValueError):
            validate_registry(result)

        for field, value in (("tax_year", True), ("jurisdiction", 1),
                             ("form", ""), ("item_type", None),
                             ("return_complete", "no")):
            result = registry(2025)
            result["entries"][0][field] = value
            with self.assertRaises(ValueError):
                validate_registry(result)

        result = registry(2025)
        result["entries"][0]["package"] = 7
        with self.assertRaises(ValueError):
            validate_registry(result)
