"""Local SHA-256 manifest of reference PDFs (TAXORA_REMAINING item 2, draft).
The manifest pins hashes only; it records no official URLs and no fresh-download check, so it
does not satisfy the item 1.3 gate. The file-by-file check runs only when TAXORA_REFERENCES is set."""
import hashlib
import json
import os
import pathlib
import re
import unittest

MANIFEST = pathlib.Path(__file__).resolve().parents[1] / "taxora" / "reference_pdf_manifest.json"
SHA = re.compile(r"^[0-9a-f]{64}$")


class ManifestShape(unittest.TestCase):
    def test_manifest_is_consistent(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "taxora.reference-pdf-manifest.v1")
        self.assertEqual(data["count"], len(data["files"]))
        self.assertTrue(all(SHA.match(v) for v in data["files"].values()))
        self.assertTrue(all(k.lower().endswith(".pdf") and "\\" not in k for k in data["files"]))

    def test_2025_federal_forms_pinned(self):
        files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
        self.assertGreaterEqual(sum(k.startswith("federal/irs/2025/") for k in files), 270)


@unittest.skipUnless(os.environ.get("TAXORA_REFERENCES"), "set TAXORA_REFERENCES to check file hashes")
class ManifestMatchesFiles(unittest.TestCase):
    def test_sample_hashes_match(self):
        root = pathlib.Path(os.environ["TAXORA_REFERENCES"])
        files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
        for rel in list(files)[:25]:
            p = root / rel
            if not p.exists():
                continue
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), files[rel], rel)


if __name__ == "__main__":
    unittest.main()
