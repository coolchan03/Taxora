"""Tax year 2024 niche return coverage: pinned sources reported honestly, no fake 2024 engine."""
import json
import unittest
from pathlib import Path

from taxora import niche_2024
from taxora.diagnostics import DiagnosticError

ROOT = Path(__file__).resolve().parent.parent


class Niche2024CoverageTests(unittest.TestCase):
    def test_all_required_families_are_listed(self):
        keys = [row["family"] for row in niche_2024.status_rows()]
        for key in ("1040nr", "1041", "990", "706", "709", "8804_8805", "5471_8865", "1118", "1120_variants"):
            self.assertIn(key, keys)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(keys), set(niche_2024._BY_KEY))

    def test_every_row_is_not_filing_ready_and_names_unblock_steps(self):
        for row in niche_2024.status_rows():
            self.assertEqual(row["year"], 2024)
            self.assertFalse(row["filing_ready"], row["family"])
            self.assertFalse(row["can_file"], row["family"])
            self.assertFalse(row["can_efile"], row["family"])
            self.assertFalse(row["engine_built"], row["family"])
            self.assertEqual(row["engine_tax_years"], [], row["family"])
            self.assertIsNone(row["rules_tax_year"], row["family"])
            self.assertIn(row["status"], ("blocked_source", "source_partial_no_engine", "source_pinned_no_engine"))
            self.assertTrue(row["unblock"], row["family"])
            self.assertIn("2024", row["reason"], row["family"])
            self.assertTrue(row["notes"], row["family"])

    def test_statuses_match_the_pinned_2024_manifest(self):
        manifest = json.loads((ROOT / "data" / "irs-2024-pdf-sha256.json").read_text(encoding="utf-8"))
        pin_names = {entry["file"] for entry in manifest["files"]}
        rows = {row["family"]: row for row in niche_2024.status_rows()}
        self.assertEqual(rows["1040nr"]["status"], "source_pinned_no_engine")
        self.assertIn("1040nr", rows["1040nr"]["pinned_forms"])
        self.assertIn("1040nr", rows["1040nr"]["pinned_instructions"])
        self.assertEqual(rows["1041"]["status"], "source_pinned_no_engine")
        self.assertEqual(rows["990"]["status"], "source_pinned_no_engine")
        self.assertEqual(rows["709"]["status"], "source_pinned_no_engine")
        self.assertEqual(rows["5471_8865"]["status"], "source_pinned_no_engine")
        self.assertEqual(rows["1120_variants"]["status"], "source_partial_no_engine")
        self.assertIn("1120sn", rows["1120_variants"]["missing_instructions"])
        self.assertEqual(rows["706"]["status"], "blocked_source")
        self.assertIn("706", rows["706"]["missing_forms"])
        self.assertEqual(rows["1118"]["status"], "blocked_source")
        self.assertEqual(rows["8804_8805"]["status"], "source_partial_no_engine")
        self.assertIn("8804", rows["8804_8805"]["missing_forms"])
        self.assertIn("8805", rows["8804_8805"]["missing_forms"])
        self.assertIn("8804sa", rows["8804_8805"]["pinned_forms"])
        self.assertEqual(rows["other_international"]["status"], "blocked_source")
        for row in rows.values():
            for form in row["pinned_forms"]:
                self.assertIn(f"f{form}--2024.pdf", pin_names)
            for inst in row["pinned_instructions"]:
                self.assertIn(f"i{inst}--2024.pdf", pin_names)

    def test_core_2024_business_forms_are_not_claimed_as_niche_engines(self):
        rows = {row["family"]: row for row in niche_2024.status_rows()}
        self.assertNotIn("1120", rows["1120_variants"]["forms"])
        self.assertNotIn("1120s", rows["1120_variants"]["forms"])
        self.assertNotIn("1120h", rows["1120_variants"]["forms"])
        self.assertIn("core", rows["1120_variants"]["notes"].lower())

    def test_require_family_2024_always_refuses_with_location_and_fix(self):
        for key in ("1040nr", "706", "1120_variants"):
            with self.assertRaises(DiagnosticError) as caught:
                niche_2024.require_family_2024(key)
            diag = caught.exception.diagnostic
            self.assertEqual(diag.severity, "blocker")
            self.assertEqual(diag.form, "2024 niche returns")
            self.assertEqual(diag.line, "Family")
            self.assertIn("2024", diag.message)
            self.assertIn("Unblock", diag.fix)
            self.assertIn("SHA-256", diag.fix)
        with self.assertRaises(ValueError):
            niche_2024.require_family_2024("not-a-family")

    def test_form_lookup_and_summary(self):
        self.assertEqual(niche_2024.family_for_form("1040nr"), "1040nr")
        self.assertEqual(niche_2024.family_for_form("8865sk1"), "5471_8865")
        self.assertIsNone(niche_2024.family_for_form("not-a-form"))
        self.assertEqual(niche_2024.form_status("709")["family"], "709")
        self.assertIsNone(niche_2024.form_status("not-a-form"))
        info = niche_2024.summary()
        self.assertEqual(info["year"], 2024)
        self.assertEqual(info["families"], len(niche_2024.FAMILIES))
        self.assertEqual(sum(info["counts"].values()), len(niche_2024.FAMILIES))
        self.assertEqual(info["engine_built_families"], 0)
        self.assertFalse(info["filing_ready"])

    def test_unknown_family_status_is_refused(self):
        with self.assertRaises(ValueError):
            niche_2024.family_status("not-a-family")

    def test_2025_niche_modules_are_untouched(self):
        # The 2025 Form 709 return still refuses another year; this status layer changes no module.
        from taxora.form709_return import build_form709
        with self.assertRaises(ValueError):
            build_form709(gifts=[], reviewed=True, tax_year=2024)


if __name__ == "__main__":
    unittest.main()
