import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from taxora import support_bundle
from taxora.__version__ import __version__


class SupportBundleTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_bundle_contains_version_platform_and_redacted_logs(self):
        logs = [
            "client email jane.doe@example.com ssn 123-45-6789",
            "Authorization: Bearer abc.def.ghi token=supersecret",
            "C:\\Users\\jane\\Taxora\\client.taxora /home/jane/private",
            "sha256 " + "ab" * 32,
        ]
        bundle = support_bundle.build_support_bundle(
            logs=logs, version="9.9.9", platform_name="Windows-11", python_version="3.13.0")
        self.assertEqual(bundle["schema"], support_bundle.SCHEMA)
        self.assertEqual(bundle["version"], "9.9.9")
        self.assertEqual(bundle["os"], "Windows-11")
        self.assertEqual(bundle["python"], "3.13.0")
        joined = "\n".join(bundle["recent_logs"])
        for secret in ("jane.doe@example.com", "123-45-6789", "abc.def.ghi",
                       "supersecret", "jane\\Taxora", "/home/jane", "ab" * 32):
            self.assertNotIn(secret, joined)
        self.assertIn("[REDACTED-SSN]", joined)
        self.assertIn("[REDACTED-EMAIL]", joined)
        self.assertIn("[USER]", joined)

    def test_log_limit_and_long_line_truncation(self):
        logs = [f"line {i}" for i in range(300)] + ["x" * 900]
        bundle = support_bundle.build_support_bundle(logs=logs, version="1.0.0")
        self.assertEqual(len(bundle["recent_logs"]), support_bundle.MAX_LOG_LINES)
        self.assertTrue(all(len(line) <= support_bundle.MAX_LINE_LENGTH for line in bundle["recent_logs"]))

    def test_store_metadata_does_not_read_return_data(self):
        path = self.dir / "client.taxora"
        db = sqlite3.connect(path)
        db.execute("PRAGMA user_version=2")
        db.execute("CREATE TABLE client (display_name TEXT, ssn TEXT)")
        db.execute("CREATE TABLE drafts (payload TEXT)")
        db.execute("INSERT INTO client VALUES ('Jane Secret', '123-45-6789')")
        db.execute("INSERT INTO drafts VALUES ('secret tax amount 99999.99')")
        db.commit()
        db.close()
        bundle = support_bundle.build_support_bundle(store_path=path, version="1.0.0")
        status = bundle["store"]
        self.assertEqual(status["status"], "ok")
        self.assertEqual(status["schema_version"], 2)
        self.assertEqual(status["tables"], ["client", "drafts"])
        rendered = support_bundle.render_text(bundle)
        self.assertNotIn("Jane Secret", rendered)
        self.assertNotIn("99999.99", rendered)
        self.assertNotIn("ssn", rendered.lower())

    def test_store_missing_and_unreadable_and_not_provided(self):
        none = support_bundle.build_support_bundle(version="1.0.0")
        self.assertEqual(none["store"]["status"], "not_provided")
        missing = support_bundle.build_support_bundle(store_path=self.dir / "none.taxora", version="1.0.0")
        self.assertEqual(missing["store"]["status"], "missing")
        bad = self.dir / "bad.taxora"
        bad.write_bytes(b"not a sqlite file")
        unreadable = support_bundle.build_support_bundle(store_path=bad, version="1.0.0")
        self.assertEqual(unreadable["store"]["status"], "unreadable")

    def test_render_write_and_json_safe(self):
        bundle = support_bundle.build_support_bundle(
            logs=["hello", "email a@b.co"], store_path=self.dir / "none.taxora", version=__version__)
        text = support_bundle.render_text(bundle)
        self.assertIn("Taxora support bundle", text)
        self.assertIn("Store: missing", text)
        self.assertEqual(json.loads(json.dumps(bundle))["schema"], support_bundle.SCHEMA)
        target = support_bundle.write_support_bundle(self.dir / "out" / "bundle.txt", bundle)
        self.assertEqual(target.read_text(encoding="utf-8"), text)

    def test_render_refuses_non_bundle(self):
        with self.assertRaises(ValueError):
            support_bundle.render_text({"schema": "other"})


if __name__ == "__main__":
    unittest.main()
