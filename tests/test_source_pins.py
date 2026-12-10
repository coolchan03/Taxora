import json
import tempfile
import unittest
from pathlib import Path

from taxora.source_pins import load_source_pins, verify_catalog, verify_source_pin


class SourcePinTests(unittest.TestCase):
    def test_matching_local_artifact_is_verified(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = root / "form.pdf"
            artifact.write_bytes(b"official source bytes")
            import hashlib
            source = {"sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                      "bytes": artifact.stat().st_size, "local_reference": "form.pdf"}
            result = verify_source_pin(source, base_dir=root)
        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "VERIFIED")

    def test_missing_or_mismatched_source_remains_unverified(self):
        with tempfile.TemporaryDirectory() as temp:
            mismatch = verify_source_pin(
                {"sha256": "0" * 64, "local_reference": "missing.pdf"}, base_dir=temp)
            existing = Path(temp) / "source.pdf"
            existing.write_bytes(b"different bytes")
            mismatch_hash = verify_source_pin(
                {"sha256": "0" * 64, "local_reference": "source.pdf"}, base_dir=temp)
        self.assertEqual(mismatch["reason"], "source is not readable")
        self.assertEqual(mismatch["status"], "UNVERIFIED")
        self.assertEqual(mismatch_hash["reason"], "sha256 mismatch")

    def test_reference_cannot_escape_verification_root(self):
        with tempfile.TemporaryDirectory() as temp:
            result = verify_source_pin(
                {"sha256": "0" * 64, "local_reference": "../outside.pdf"}, base_dir=temp)
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "source path escapes verification root")

    def test_catalog_schema_and_per_source_statuses(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog_path = root / "pins.json"
            catalog_path.write_text(json.dumps({
                "schema": "taxora.source-pins.v1",
                "sources": [{"id": "form", "sha256": "0" * 64,
                             "local_reference": "missing.pdf"}],
            }), encoding="utf-8")
            catalog = load_source_pins(catalog_path)
            statuses = verify_catalog(catalog, base_dir=root)
        self.assertEqual(len(statuses), 1)
        self.assertEqual(statuses[0]["status"], "UNVERIFIED")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid.json"
            path.write_text('{"sources": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_source_pins(path)


if __name__ == "__main__":
    unittest.main()
