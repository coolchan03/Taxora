"""Historical rule years 2010-2024: machine-check statuses and no false verified claim."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_historical_rule_years as audit  # noqa: E402


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = audit.audit_all()
        cls.by_year = {row["year"]: row for row in cls.records}

    def test_all_years_2010_through_2024_reported(self):
        self.assertEqual([row["year"] for row in self.records], list(range(2010, 2025)))
        self.assertEqual(audit.check_inventory(self.records), [])

    def test_2010_to_2017_are_partial_with_pinned_sources_rules_and_engine(self):
        for year in range(2010, 2018):
            row = self.by_year[year]
            self.assertEqual(row["status"], "partial", year)
            self.assertTrue(row["official_pins_ok"], year)
            self.assertTrue(row["rule_data_ok"], year)
            self.assertTrue(row["engine_ok"], year)
            self.assertTrue(row["verified_scope"], year)
            self.assertFalse(row["filing_ready"], year)
            # Core 2010-2017 set + credits forms + Schedule D and Form 8615 form/instruction pairs.
            self.assertEqual(row["pins"]["pinned_count"], 15 if year == 2017 else 14, year)
            self.assertIn("Core Form 1040", row["gaps"][0])

    def test_2018_to_2024_are_partial_with_pinned_sources_rules_and_engine(self):
        for year in range(2018, 2025):
            row = self.by_year[year]
            self.assertEqual(row["status"], "partial", year)
            self.assertTrue(row["official_pins_ok"], year)
            self.assertTrue(row["rule_data_ok"], year)
            self.assertTrue(row["engine_ok"], year)
            self.assertTrue(row["verified_scope"], year)
            self.assertFalse(row["filing_ready"], year)
            self.assertGreater(row["pins"]["pinned_count"], 0, year)

    def test_2022_2023_schedule_d_instructions_are_pinned(self):
        for year in (2022, 2023):
            self.assertTrue(self.by_year[year]["pins"]["optional_present"][f"i1040sd--{year}.pdf"], year)

    def test_no_year_is_verified_or_filing_ready(self):
        self.assertFalse(any(row["status"] == "verified" for row in self.records))
        self.assertFalse(any(row["filing_ready"] for row in self.records))
        self.assertEqual(sum(row["status"] == "partial" for row in self.records), 15)
        self.assertEqual(sum(row["status"] == "missing" for row in self.records), 0)

    def test_2020_unemployment_component_is_no_longer_blocked(self):
        row = self.by_year[2020]
        self.assertEqual(row["blocked_components"], [])
        from taxora.prior_years import y2020
        self.assertEqual(y2020.DATA["unemployment_exclusion"]["agi_threshold"], 150000)

    def test_pins_are_official_irs_urls_and_sha256(self):
        for manifest in (audit.MANIFEST_2010_2017, audit.MANIFEST_2018_2023, audit.MANIFEST_2024):
            data = json.loads((ROOT / manifest).read_text(encoding="utf-8"))
            for record in data["files"]:
                self.assertTrue(record["url"].startswith("https://www.irs.gov/"), record["file"])
                self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$", record["file"])

    def test_out_of_range_year_refused(self):
        with self.assertRaises(ValueError):
            audit.audit_year(2009)
        with self.assertRaises(ValueError):
            audit.audit_year(2025)


class InvariantTests(unittest.TestCase):
    def setUp(self):
        self.records = audit.audit_all()

    def test_verified_without_sources_fails(self):
        broken = [dict(row) for row in self.records]
        row = next(row for row in broken if row["year"] == 2022)
        row.update(status="verified", official_pins_ok=False)
        errors = audit.check_inventory(broken)
        self.assertTrue(any("2022" in error and "official pinned sources" in error for error in errors))

    def test_verified_without_rules_or_engine_fails(self):
        broken = [dict(row) for row in self.records]
        row = next(row for row in broken if row["year"] == 2024)
        row.update(status="verified", verified_scope="test scope", rule_data_ok=False, engine_ok=False)
        errors = audit.check_inventory(broken)
        self.assertTrue(any("rule data" in error for error in errors))
        self.assertTrue(any("working calculation engine" in error for error in errors))

    def test_missing_year_claimed_verified_fails(self):
        broken = [dict(row) for row in self.records]
        next(row for row in broken if row["year"] == 2015).update(
            status="verified", verified_scope="invented", official_pins_ok=False)
        errors = audit.check_inventory(broken)
        self.assertTrue(any("2015" in error for error in errors))

    def test_missing_year_row_fails(self):
        broken = self.records[:-1]
        self.assertTrue(any("missing years" in error for error in audit.check_inventory(broken)))

    def test_filing_ready_claim_fails(self):
        broken = [dict(row) for row in self.records]
        broken[0]["filing_ready"] = True
        self.assertTrue(any("filing-ready" in error for error in audit.check_inventory(broken)))


class CommandTests(unittest.TestCase):
    def test_check_command_exits_zero_and_prints_table(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = audit.main(["--check"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("2010", text)
        self.assertIn("2024", text)
        self.assertIn("0 verified, 15 partial, 0 missing, 0 blocked", text)
        self.assertIn("CHECK OK", text)

    def test_json_output_has_inventory(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = audit.main(["--json"])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data["years"]), 15)
        self.assertEqual(data["errors"], [])


if __name__ == "__main__":
    unittest.main()
