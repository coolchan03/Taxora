"""Audit BUG-015 (web part): the optional encrypted recovery copy in the browser.

The Python side is tested here with real encrypted session files. The page and IndexedDB wiring
are checked by web/tests/e2e.mjs in CI.
"""
import base64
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

PASSWORD = "recovery password 1"


class WebRecoveryTests(unittest.TestCase):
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

    def test_enable_snapshot_and_restore_after_a_reload(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1a", "1234")
        web_clients.ws().save()
        with self.assertRaises(ValueError):
            web_clients.recovery_enable("short")
        self.assertFalse(web_clients.recovery_state()["enabled"])

        snap = web_clients.recovery_enable(PASSWORD)
        self.assertEqual(snap["v"], 1)
        self.assertNotIn(PASSWORD, str(snap))
        self.assertTrue(snap["title"].startswith("My return"))
        self.assertTrue(web_clients.recovery_state()["enabled"])

        # A reload: the engine forgets every key and the session file is gone.
        self.reset_engine()
        for path in web_clients.SESSION.glob("*.taxora"):
            path.unlink()

        with self.assertRaises(enc.EncryptedStorageError):
            web_clients.recovery_restore(snap, "wrong recovery password")
        self.assertIsNone(web_clients.ws().store)
        self.assertEqual(list(web_clients.SESSION.glob("*.taxora")), [])

        made = web_clients.recovery_restore(snap, PASSWORD)
        self.assertEqual(made["summary"]["name"], "My return")
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1a": "1234"})
        self.assertTrue(web_clients.recovery_state()["enabled"])
        fresh = made["snapshot"]
        self.assertEqual(fresh["wrapped"], snap["wrapped"])
        self.assertNotEqual(fresh["body"], snap["body"])   # a fresh nonce each time
        self.assertIsNotNone(web_clients.recovery_snapshot())

        web_clients.recovery_disable()
        self.assertFalse(web_clients.recovery_state()["enabled"])
        self.assertIsNone(web_clients.recovery_snapshot())

    def test_a_damaged_copy_is_refused_and_keeps_the_open_return(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1a", "111")
        web_clients.ws().save()
        snap = dict(web_clients.recovery_enable(PASSWORD))

        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1a", "999")
        web_clients.ws().save()

        raw = base64.b64decode(snap["body"])
        damaged = dict(snap, body=base64.b64encode(raw[:-1] + bytes((raw[-1] ^ 0xFF,))).decode("ascii"))
        for bad in (damaged, dict(snap, body="not base64!"), {"v": 2, "wrapped": snap["wrapped"], "body": snap["body"]}):
            with self.assertRaises((enc.EncryptedStorageError, ValueError)):
                web_clients.recovery_restore(bad, PASSWORD)
            self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1a": "999"})
            self.assertFalse(web_clients.recovery_state()["enabled"])

    def test_recovery_copy_is_refused_for_a_stored_client(self):
        path = web_clients.ROOT / "client-0001.taxora"
        enc.EncryptedClientStore.create_with_password(
            path, "stored password 1", client_number="1", client_code="SYN", display_name="Synthetic",
            entity_type="1040").close()
        web_clients.open_client(path.name, "stored password 1")
        with self.assertRaisesRegex(ValueError, "only for a return in this browser"):
            web_clients.recovery_enable(PASSWORD)
        self.assertFalse(web_clients.recovery_state()["enabled"])

    def test_automatic_draft_snapshot_and_restore_after_a_reload(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1z", "43210")
        web_clients.ws().save()
        snap = web_clients.draft_snapshot()
        self.assertEqual(snap["v"], 1)
        self.assertTrue(snap["title"].startswith("My return"))
        self.assertEqual(snap["year"], 2025)
        self.assertRegex(snap["payload"], r"^[A-Za-z0-9+/=]+$")

        # A reload or process kill: the engine forgets everything and the in-memory file is gone.
        self.reset_engine()
        for path in web_clients.SESSION.glob("*.taxora"):
            path.unlink()
        made = web_clients.draft_restore(snap)
        self.assertEqual(made["summary"]["name"], "My return")
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "43210"})
        self.assertIsNotNone(web_clients.draft_snapshot())

    def test_a_damaged_draft_is_refused_and_keeps_the_open_return(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1z", "111")
        web_clients.ws().save()
        snap = dict(web_clients.draft_snapshot())
        web_clients.ws().set_value("1040", "1040:p1:1z", "999")
        web_clients.ws().save()
        bad = [dict(snap, v=2), dict(snap, payload="not base64!"),
               dict(snap, payload=base64.b64encode(b"not a return").decode("ascii"))]
        for item in bad:
            with self.assertRaises((enc.EncryptedStorageError, ValueError)):
                web_clients.draft_restore(item)
            self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "999"})

    def test_automatic_draft_is_refused_for_a_stored_client(self):
        self.assertIsNone(web_clients.draft_snapshot())
        path = web_clients.ROOT / "client-0001.taxora"
        enc.EncryptedClientStore.create_with_password(
            path, "stored password 1", client_number="1", client_code="SYN", display_name="Synthetic",
            entity_type="1040").close()
        web_clients.open_client(path.name, "stored password 1")
        self.assertIsNone(web_clients.draft_snapshot())

    def test_automatic_draft_and_recovery_keep_unsaved_typing_without_a_revision(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1z", "1357")
        web_clients.ws().save()
        web_clients.ws().set_value("1040", "1040:p1:1z", "2468")   # typed, not saved
        snap = web_clients.draft_snapshot()
        self.assertEqual([row["revision"] for row in web_clients.ws().revisions()], [1])
        web_clients.recovery_enable(PASSWORD)
        self.assertEqual([row["revision"] for row in web_clients.ws().revisions()], [1])
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "2468"})

        self.reset_engine()
        for path in web_clients.SESSION.glob("*.taxora"):
            path.unlink()
        web_clients.draft_restore(snap)
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "2468"})
        self.assertEqual([row["revision"] for row in web_clients.ws().revisions()], [1])
        self.assertEqual(web_clients.ws().save(), 2)
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "2468"})

    def test_recovery_copy_keeps_unsaved_typing_without_a_revision(self):
        web_clients.start_return("1040", 2025)
        web_clients.ws().set_value("1040", "1040:p1:1z", "1357")
        web_clients.ws().save()
        web_clients.ws().set_value("1040", "1040:p1:1z", "2468")   # typed, not saved
        snap = web_clients.recovery_enable(PASSWORD)
        self.assertEqual([row["revision"] for row in web_clients.ws().revisions()], [1])
        self.reset_engine()
        for path in web_clients.SESSION.glob("*.taxora"):
            path.unlink()
        made = web_clients.recovery_restore(snap, PASSWORD)
        self.assertEqual(made["summary"]["name"], "My return")
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1z": "2468"})
        self.assertEqual([row["revision"] for row in web_clients.ws().revisions()], [1])

    def test_seal_bytes_rejects_a_wrong_key_or_tampering(self):
        key, other = bytes(range(32)), bytes(range(1, 33))
        sealed = enc.seal_bytes(b"taxora recovery test", key)
        self.assertEqual(enc.open_bytes(sealed, key), b"taxora recovery test")
        for raw, used in ((sealed, other), (sealed[:-1], key), (b"short", key), (b"X" + sealed[1:], key)):
            with self.assertRaises(enc.EncryptedStorageError):
                enc.open_bytes(raw, used)
        with self.assertRaises(enc.EncryptedStorageError):
            enc.seal_bytes(b"x", b"too short")


if __name__ == "__main__":
    unittest.main()
