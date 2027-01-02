"""Pins for the tax year 2026 federal IRS source manifest."""
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "irs-2026-pdf-sha256.json"
REF_DIR = ROOT / "references" / "federal" / "irs" / "2026"

CORE = (
    "rp-25-32.pdf", "p1040--2026.pdf", "f1040--2026.pdf", "f1040s1--2026.pdf",
    "f1040s1a--2026.pdf", "f1040s2--2026.pdf", "f1040s3--2026.pdf", "f1040s8--2026.pdf",
    "f1040sb--2026.pdf", "f1040sc--2026.pdf", "f1040sd--2026.pdf", "f1040se--2026.pdf",
    "f1040sse--2026.pdf", "i1040sse--2026.pdf", "f6251--2026.pdf", "f8863--2026.pdf",
    "f8960--2026.pdf",
    "f1065--2026.pdf", "f1065sk1--2026.pdf", "f1120s--2026.pdf", "f1120ssk--2026.pdf",
    "f1120h--2026.pdf", "f1040nr--2026.pdf",
    # Reissued as 2026 revisions; checked 2027-01-02.
    "f8995--2026.pdf", "i8995--2026.pdf",
)
# Still a 2025 revision on irs.gov when checked in December 2026.
NOT_YET_2026 = ("f1120--2026.pdf", "f4562--2026.pdf", "f4797--2026.pdf", "f8949--2026.pdf",
                "f8995a--2026.pdf", "f1040sa--2026.pdf", "i1040gi--2026.pdf",
                "i1040s8--2026.pdf", "i8863--2026.pdf", "i4562--2026.pdf")


class SourcePins2026Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MANIFEST.read_text())

    def test_manifest_shape_and_unique_https_urls(self):
        self.assertEqual(self.data["archive"], "federal/irs/2026")
        self.assertTrue(self.data["files"])
        names = [f["file"] for f in self.data["files"]]
        self.assertEqual(len(names), len(set(names)))
        for entry in self.data["files"]:
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(entry["url"].startswith("https://www.irs.gov/"), entry)
            self.assertGreater(entry["bytes"], 1000, entry["file"])
            self.assertEqual(entry["revision_year"], 2026, entry["file"])
        not_2026 = [f["file"] for f in self.data["not_2026"]]
        self.assertFalse(set(not_2026) & set(names), "a not-2026 file is pinned")
        unverified = [f["file"] for f in self.data["failed"]]
        self.assertFalse(set(unverified) & set(names), "an unverified file is pinned")

    def test_an_older_revision_is_current_only_with_its_evidence(self):
        """Some forms aren't revised each year. One is used for 2026 only when irs.gov still gave it as the current revision."""
        elsewhere = {f["file"] for part in ("files", "not_2026", "failed") for f in self.data[part]}
        prior = {f["sha256"] for f in json.loads((ROOT / "data" / "irs-2025-pdf-sha256.json").read_text())["files"]}
        self.assertEqual([f["file"] for f in self.data["current_revisions"]], ["f7203--2026.pdf"])
        for entry in self.data["current_revisions"]:
            self.assertNotIn(entry["file"], elsewhere)
            self.assertLess(entry["revision_year"], 2026)
            self.assertRegex(entry["evidence"], r"irs\.gov.*20\d\d-\d\d-\d\d")
            self.assertIn(entry["sha256"], prior)

    def test_core_2026_forms_present(self):
        names = {f["file"] for f in self.data["files"]}
        missing = [name for name in CORE if name not in names]
        self.assertEqual(missing, [])

    def test_older_revision_forms_are_not_pinned(self):
        names = {f["file"] for f in self.data["files"]}
        pinned_old = [name for name in NOT_YET_2026 if name in names]
        self.assertEqual(pinned_old, [])

    def test_rules_module_hashes_match_manifest(self):
        hashes = {f["file"]: f["sha256"] for f in self.data["files"]}
        import taxora.year_rules as year_rules
        pinned = year_rules.SOURCES[2026]["pdf_sha256"]
        for name, sha in pinned.items():
            self.assertEqual(hashes.get(name), sha, name)
        p1040 = (ROOT / "taxora" / "tax_table_2026.py").read_text()
        eic = (ROOT / "taxora" / "eic_table_2026.py").read_text()
        self.assertIn(hashes["p1040--2026.pdf"], p1040)
        self.assertIn(hashes["p1040--2026.pdf"], eic)

    def test_downloaded_files_match_pinned_hashes(self):
        if not REF_DIR.is_dir():
            self.skipTest("2026 reference PDFs are not present in this checkout")
        checked = 0
        for entry in self.data["files"]:
            path = REF_DIR / entry["file"]
            if not path.is_file():
                continue
            data = path.read_bytes()
            self.assertEqual(len(data), entry["bytes"], entry["file"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["file"])
            checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
