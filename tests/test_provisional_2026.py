"""Provisional 2026 placeholders: 2025 rules/forms are used and every result is marked to change later."""
import unittest

from taxora import provisional_2026
from taxora.form8949 import box_totals, schedule_d_totals
from taxora.form4797 import form4797
from taxora.form1120_chain import compute as compute_1120, schedule_j
from taxora.individual_payroll import WorkpaperError


class ProvisionalHelperTests(unittest.TestCase):
    def test_every_change_later_key_is_documented_with_a_2025_source(self):
        self.assertEqual(
            set(provisional_2026.CHANGE_LATER),
            {"i1040gi", "f1040sa", "f8995a", "f1120", "f4562", "f4797", "f8949", "f3468", "f3800", "f8962"})
        for key, entry in provisional_2026.CHANGE_LATER.items():
            self.assertIn("2026", entry)
            self.assertIn("2025", entry)
            self.assertIn("placeholder", entry)

    def test_warning_names_2025_source_and_change_later(self):
        text = provisional_2026.warning("f8995a")
        self.assertIn("PROVISIONAL 2026", text)
        self.assertIn("2026 thresholds apply to 2025 mechanics", text)
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", text)
        self.assertIn("not filing-ready", text)

    def test_mark_sets_all_flags_to_false(self):
        out = provisional_2026.mark({"value": "1.00"}, "f8949")
        self.assertTrue(out["provisional_2026"])
        self.assertEqual(out["provisional_sources"], ["f8949"])
        self.assertFalse(out["can_file"])
        self.assertFalse(out["can_efile"])
        self.assertEqual(out["rules_tax_year"], 2025)
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", out["unverified"])
        self.assertEqual(len(out["change_later"]), 1)
        self.assertIn("placeholder", out["change_later"][0])

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            provisional_2026.warning("not-a-source")
        with self.assertRaises(ValueError):
            provisional_2026.mark({}, "not-a-source")


class Form8949ProvisionalTests(unittest.TestCase):
    ROWS = [{"box": "A", "description": "100 shares", "proceeds": "1000.00", "cost": "700.00",
             "adjustment": "0.00", "code": "", "reviewed": True}]

    def test_2026_uses_2025_boxes_and_is_marked(self):
        self.assertEqual(box_totals(self.ROWS, 2026), box_totals(self.ROWS, 2025))
        r = schedule_d_totals(self.ROWS, tax_year=2026)
        self.assertEqual(r["schedule_d_7"], "300.00")
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f8949"])
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertFalse(r["can_file"])

    def test_2025_has_no_provisional_mark(self):
        r = schedule_d_totals(self.ROWS, tax_year=2025)
        self.assertNotIn("provisional_2026", r)

    def test_2023_is_refused(self):
        with self.assertRaises(WorkpaperError):
            box_totals(self.ROWS, 2023)


class Form4797ProvisionalTests(unittest.TestCase):
    def test_2026_uses_2025_form_and_is_marked(self):
        args = dict(part1=[{"proceeds": "5000.00", "cost": "2000.00", "depreciation": "300.00"}])
        r = form4797(tax_year=2026, **args)
        self.assertEqual(r["lines"]["2g"], "3300.00")
        self.assertEqual(r["schedule_d_long_term_gain"], "3300.00")
        self.assertEqual(r["lines"]["18b"], "0.00")
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f4797"])
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", r["unverified"])
        self.assertFalse(r["can_file"])

    def test_2025_has_no_provisional_mark(self):
        r = form4797(part1=[])
        self.assertNotIn("provisional_2026", r)

    def test_2023_is_refused(self):
        with self.assertRaises(WorkpaperError):
            form4797(part1=[], tax_year=2023)


class Form1120ProvisionalTests(unittest.TestCase):
    BASE = dict(gross_receipts="100000.00", returns_allowances="0.00", cost_of_goods_sold="0.00",
                dividends="0.00", interest="0.00", other_income="0.00", salaries="20000.00",
                taxes_licenses="0.00", depreciation="0.00", advertising="0.00",
                other_deductions="0.00", nol_deduction="0.00", special_deductions="0.00",
                payments="0.00")

    def test_2026_form1120_uses_2025_chain_and_is_marked(self):
        r = compute_1120(tax_year=2026, **self.BASE)
        self.assertEqual(str(r["30"]), "80000.00")
        self.assertEqual(str(r["31"]), "16800.00")
        self.assertEqual(r["tax_year"], 2026)
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["provisional_sources"], ["f1120"])
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", r["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", r["unverified"])
        self.assertIn("2025 Form 1120", r["source"])
        self.assertFalse(r["can_file"])

    def test_2025_form1120_has_no_provisional_mark(self):
        r = compute_1120(tax_year=2025, **self.BASE)
        self.assertNotIn("provisional_2026", r)

    def test_2026_schedule_j_computes_and_is_marked(self):
        r = schedule_j(taxable_income="80000.00", tax_year=2026)
        self.assertEqual(str(r["12"]), "16800.00")
        self.assertTrue(r["provisional_2026"])
        self.assertEqual(r["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", r["unverified"])

    def test_other_years_are_still_refused(self):
        with self.assertRaises(Exception):
            compute_1120(tax_year=2027, **self.BASE)


if __name__ == "__main__":
    unittest.main()
