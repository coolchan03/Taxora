import unittest
from taxora.coverage import coverage, registry

class CoverageTests(unittest.TestCase):
    def test_unlisted_combination_is_unsupported(self):
        result = coverage(2024, "US-TX-HOUSTON", "unknown-local-form")
        self.assertEqual(result["calculation"], "unsupported")
        self.assertFalse(result["return_complete"])
    def test_only_selected_package_is_partial(self):
        result = registry(2026)
        self.assertEqual(result["minimum_tax_year"], 2010)
        partial = [x for x in result["entries"] if x["calculation"] == "partial"]
        self.assertEqual(len(partial), 1)
        self.assertEqual(partial[0]["form"], "1120-H")
        self.assertFalse(any(x["return_complete"] for x in result["entries"]))
        self.assertTrue(all(x["tax_year"] >= 2010 for x in result["entries"]))
    def test_year_bounds(self):
        for year in (2009, True, 2101):
            with self.assertRaises(ValueError):
                registry(year)
