"""Audit BUG-016: web preparer name and the read-only audit log viewer data (web_clients.py)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web" / "api"))
import taxora_web  # noqa: E402,F401  (registers @method on import)
import web_clients  # noqa: E402
from taxora import encrypted_storage as enc  # noqa: E402


class WebAuditPreparerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        for name in ("root", "session", "inbox", "outbox", "forms"):
            (base / name).mkdir()
        patcher = mock.patch.multiple(
            web_clients, ROOT=base / "root", SESSION=base / "session", INBOX=base / "inbox",
            OUTBOX=base / "outbox", FORMS=base / "forms")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.reset_engine()
        self.addCleanup(self.reset_engine)

    @staticmethod
    def reset_engine():
        web_clients._ws = None
        web_clients._session_password = None
        web_clients._recovery_key = None
        web_clients._recovery_wrapped = None

    def test_preparer_is_recorded_when_a_client_is_created(self):
        self.assertEqual(web_clients.set_preparer("  Pat   Preparer ")["name"], "Pat Preparer")
        made = web_clients.create_client("C-1", "PRAC", "Synthetic", "1040", "password123", False)
        path = web_clients.ROOT / made["file"]
        web_clients.ws().set_value("1040", "1040:p1:1a", "50")
        web_clients.ws().save()
        rows = web_clients.audit()
        self.assertEqual((rows[-1]["action"], rows[-1]["actor"]), ("save_draft", "Pat Preparer"))
        with enc.EncryptedClientStore.open_with_password(path, "password123") as store:
            self.assertEqual(store.client["preparer"], "Pat Preparer")

    def test_changing_the_preparer_updates_the_open_client_and_later_saves(self):
        made = web_clients.create_client("C-2", "PRAC", "Synthetic", "1040", "password123", False)
        path = web_clients.ROOT / made["file"]
        web_clients.ws().set_value("1040", "1040:p1:1a", "55")
        web_clients.ws().save()
        rows = web_clients.audit()
        self.assertEqual((rows[-1]["action"], rows[-1]["actor"]), ("save_draft", "unknown"))
        web_clients.set_preparer("New Name")
        web_clients.ws().set_value("1040", "1040:p1:1a", "60")
        web_clients.ws().save()
        rows = web_clients.audit()
        self.assertEqual(rows[-1]["actor"], "New Name")
        self.assertTrue(any(r["action"] == "update_client" and r["actor"] == "New Name" for r in rows))
        with enc.EncryptedClientStore.open_with_password(path, "password123") as store:
            self.assertEqual(store.client["preparer"], "New Name")

    def test_preparer_validation_and_setting_without_an_open_client(self):
        with self.assertRaises(ValueError):
            web_clients.set_preparer(123)
        with self.assertRaisesRegex(ValueError, "80 characters"):
            web_clients.set_preparer("x" * 81)
        self.assertEqual(web_clients.preparer()["name"], "")
        self.assertEqual(web_clients.set_preparer("Ana Maria")["name"], "Ana Maria")
        self.assertEqual(web_clients.preparer()["name"], "Ana Maria")

    def test_session_return_records_preparer_and_audit_rows_fit_the_viewer(self):
        web_clients.set_preparer("Sam Session")
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1a", "70")
        web_clients.ws().save()
        rows = web_clients.audit()
        self.assertEqual((rows[-1]["action"], rows[-1]["actor"]), ("save_draft", "Sam Session"))
        for key in ("sequence", "at", "actor", "action", "detail"):
            self.assertIn(key, rows[-1])


if __name__ == "__main__":
    unittest.main()
