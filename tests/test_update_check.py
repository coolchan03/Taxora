import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from taxora import update_check
from taxora.update_check import UpdateError

DATA = b"synthetic installer bytes"


def manifest(**over):
    base = {
        "schema": update_check.SCHEMA,
        "version": "1.1.0",
        "url": "https://github.com/coolchan03/Taxora/releases/download/v1.1.0/Taxora-1.1.0.exe",
        "sha256": hashlib.sha256(DATA).hexdigest(),
        "size": len(DATA),
        "notes": "Synthetic test release.",
    }
    base.update(over)
    return base


class UpdateCheckTests(unittest.TestCase):
    def test_valid_manifest_and_version_comparison(self):
        plan = update_check.check_update("1.0.0", manifest())
        self.assertTrue(plan["update_available"])
        self.assertEqual(plan["latest"], "1.1.0")
        self.assertEqual(plan["manifest"]["version"], "1.1.0")
        self.assertEqual(plan["manifest"]["sha256"], hashlib.sha256(DATA).hexdigest())

    def test_same_or_older_manifest_has_no_update(self):
        self.assertFalse(update_check.check_update("1.1.0", manifest())["update_available"])
        self.assertFalse(update_check.check_update("1.2.0", manifest())["update_available"])
        self.assertFalse(update_check.check_update("1.10.0", manifest())["update_available"])

    def test_bad_versions_and_manifest_fields_refused(self):
        for bad in ("1.0", "v1.0.0", "1.0.0.0", "01.2.3", "1.2.3-rc1", "", 123):
            with self.subTest(bad=bad), self.assertRaises(UpdateError):
                update_check.parse_version(bad)
        for bad in (manifest(url="http://example.com/a.exe"), manifest(url="file:///tmp/a.exe"),
                    manifest(url="https://user:pass@example.com/a.exe"), manifest(url=""),
                    manifest(sha256="ABC"), manifest(sha256="0" * 63),
                    manifest(size=-1), manifest(size="12"), manifest(schema="other"),
                    manifest(extra="x"), manifest(notes=5), {"version": "1.1.0"}):
            with self.subTest(bad=bad), self.assertRaises(UpdateError):
                update_check.validate_manifest(bad)

    def test_verify_asset_accepts_matching_bytes(self):
        result = update_check.verify_asset(manifest(), bytearray(DATA))
        self.assertTrue(result["verified"])
        self.assertEqual(result["size"], len(DATA))
        self.assertEqual(result["sha256"], hashlib.sha256(DATA).hexdigest())

    def test_verify_asset_refuses_hash_size_and_type_mismatch(self):
        with self.assertRaises(UpdateError):
            update_check.verify_asset(manifest(), b"tampered installer bytes")
        with self.assertRaises(UpdateError):
            update_check.verify_asset(manifest(size=len(DATA) + 1), DATA)
        with self.assertRaises(UpdateError):
            update_check.verify_asset(manifest(), "not bytes")

    def test_prepare_update_never_installs_or_writes(self):
        plan = update_check.prepare_update("1.0.0", manifest())
        self.assertEqual(plan["action"], "prompt_user")
        self.assertFalse(plan["asset_verified"])
        self.assertNotIn("asset", plan)
        verified = update_check.prepare_update("1.0.0", manifest(), data=DATA)
        self.assertTrue(verified["asset_verified"])
        self.assertEqual(verified["action"], "prompt_user")
        current = update_check.prepare_update("2.0.0", manifest(), data=DATA)
        self.assertEqual(current["action"], "none")
        self.assertFalse(current["update_available"])

    def test_load_manifest_reads_json_and_refuses_bad_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest()), encoding="utf-8")
            self.assertEqual(update_check.load_manifest(path)["version"], "1.1.0")
            path.write_text("{bad", encoding="utf-8")
            with self.assertRaises(UpdateError):
                update_check.load_manifest(path)
            with self.assertRaises(UpdateError):
                update_check.load_manifest(Path(tmp) / "missing.json")


if __name__ == "__main__":
    unittest.main()
