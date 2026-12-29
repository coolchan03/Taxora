"""Pennsylvania 2024 official sources and PA-40/Schedule SP workpaper tests."""
import hashlib
import json
import os
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import state_2024, state_pa_2024
from taxora.state_registry import StateRegistryError

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "pa-2024-sources-sha256.json"
REFS = ROOT / "references" / "state-local" / "US-PA" / "2024"
ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": "0"})


class Pa2024PinTests(unittest.TestCase):
    def test_manifest_pins_official_2024_pa_sources(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertIn("2024", data["note"])
        by_name = {item["file"]: item for item in data["files"]}
        self.assertEqual(set(by_name), {"2024_pa-40.pdf", "2024_pa-40in.pdf", "2024_pa-40sp.pdf"})
        for record in by_name.values():
            self.assertTrue(record["url"].startswith("https://www.pa.gov/"), record["file"])
            self.assertIn("/documents/2024/", record["url"], record["file"])
            self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(record["bytes"], 100000)
        self.assertNotIn("2025_pa-40.pdf", by_name)

    def test_downloaded_pdfs_match_pins_when_present(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        checked = 0
        for record in data["files"]:
            path = REFS / record["file"]
            if not path.is_file():
                continue
            body = path.read_bytes()
            self.assertEqual(len(body), record["bytes"], record["file"])
            self.assertEqual(hashlib.sha256(body).hexdigest(), record["sha256"], record["file"])
            checked += 1
        if checked == 0:
            self.skipTest("gitignored 2024 PA reference PDFs are not downloaded")

    def test_state_2024_reads_the_pinned_manifest(self):
        info = state_2024.jurisdiction_status_2024("PA")
        self.assertEqual(info["sources"], "data/pa-2024-sources-sha256.json")
        self.assertEqual(set(info["pinned_sources"]), {"2024_pa-40.pdf", "2024_pa-40in.pdf", "2024_pa-40sp.pdf"})
        self.assertEqual(info["rules_tax_year"], 2024)
        self.assertFalse(info["filing_ready"])


class Pa2024ScheduleSpTests(unittest.TestCase):
    def sp(self, income, **kw):
        return state_pa_2024.schedule_sp(eligibility_income={"1": str(income)}, tax_line_12="307", reviewed=True, **kw)

    def test_2024_eligibility_income_tables(self):
        # 2024_pa-40in.pdf Eligibility Income Table 1/2: 6,500 unmarried / 13,000 married,
        # plus 9,500 per dependent child, then 10 points less for each 250 over.
        for income, kw, pct in ((6500, {}, "1"), (6501, {}, "0.9"), (6750, {}, "0.9"), (8750, {}, "0.1"),
                                (8751, {}, "0"), (13000, dict(married=True), "1"),
                                (16000, dict(dependent_children=1), "1"),
                                (22600, dict(married=True, dependent_children=1), "0.9")):
            self.assertEqual(self.sp(income, **kw)["15"], D(pct), (income, kw))
        self.assertEqual(self.sp(6600)["16"], D(276))  # 307 x .9 = 276.30

    def test_schedule_sp_refusals_and_year_gate(self):
        for kw in (dict(claimed_as_dependent=True), dict(dependent_children=10), dict(tax_year=2025)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.sp(1000, **kw)
        with self.assertRaisesRegex(ValueError, "must be reviewed"):
            state_pa_2024.schedule_sp(eligibility_income={"1": "1000"}, tax_line_12="307", reviewed=False)
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                self.sp(1000)


class Pa2024ReturnTests(unittest.TestCase):
    def run_(self, **kw):
        base = dict(taxpayer={"1a": "50000"}, use_tax="0", reviewed=True)
        base.update(kw)
        with ON:
            return state_pa_2024.compute_pa40(**base)

    def test_2024_rate_and_lines(self):
        r = self.run_(withholding="1600")
        self.assertEqual((r["9"], r["12"], r["29"], r["30"]), (D(50000), D(1535), D(65), D(65)))
        r = self.run_(withholding="1500", penalties="3")
        self.assertEqual((r["26"], r["28"]), (D(35), D(38)))

    def test_2024_spouse_netting_and_schedule_sp_on_return(self):
        r = self.run_(joint=True, taxpayer={"4": "1000"}, spouse={"4": "31000"})
        self.assertEqual(r["4"], D(32000))
        r = self.run_(joint=True, taxpayer={"5": "9000", "4": "-500"},
                      spouse={"5": "-4000", "4": "-700", "2": "100"})
        self.assertEqual((r["5"], r["4"], r["9"]), (D(9000), D(-1200), D(9100)))
        r = state_pa_2024.compute_pa40(taxpayer={"1a": "7000"}, residency="nonresident",
                                       pa_source_amounts_confirmed=True, nonresident_withholding="10",
                                       use_tax="0", sp=dict(eligibility_income={"1": "7000"}), reviewed=True)
        self.assertEqual((r["12"], r["21"], r["18"]), (D(215), D(172), D(10)))

    def test_year_and_review_refusals(self):
        for kw in (dict(reviewed=False), dict(use_tax=None), dict(spouse={}), dict(deductions="50001"),
                   dict(taxpayer={"2": "-1"}), dict(taxpayer={"1a": "1", "1b": "2"}), dict(taxpayer={"9": "1"}),
                   dict(tax_year=2025)):
            with self.assertRaises(ValueError, msg=str(kw)):
                self.run_(**kw)

    def test_2024_package_gate_and_registry(self):
        with OFF:
            with self.assertRaisesRegex(ValueError, "not active"):
                state_pa_2024.compute_pa40(taxpayer={"1a": "50000"}, use_tax="0", reviewed=True)
        with OFF:
            info = state_2024.jurisdiction_status_2024("PA")
            self.assertEqual(info["status"], "partial")
            self.assertFalse(info["active"])
            with self.assertRaisesRegex(StateRegistryError, "not active"):
                state_2024.require_state_2024("PA")
        with ON:
            self.assertIsNone(state_2024.require_state_2024("PA"))
            with self.assertRaises(StateRegistryError):
                state_2024.require_state_2024("CA")


if __name__ == "__main__":
    unittest.main()
