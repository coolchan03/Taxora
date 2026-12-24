"""Encrypted clients in the workspace, the password dialog, and CLI encrypted backup/restore (synthetic data only)."""
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from taxora import encrypted_storage as enc
from taxora.__main__ import main
from taxora.storage import ClientStore
from taxora.workspace import Workspace

PASSWORD, WRONG = "synthetic-Passw0rd!", "not-the-password-1"
NAME = "1040:p1:f1_14"

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    HAVE_TK = True
except Exception:
    HAVE_TK = False


def files_containing(folder, text):
    return [p for p in Path(folder).rglob("*") if p.is_file() and text.encode() in p.read_bytes()]


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "clients"
        (self.folder / "Form Library").mkdir(parents=True)
        self.ws = Workspace(self.folder, preparer="Tester")
        self.path = self.ws.create_client(number="100", code="SYN", name="Synthetic Person", entity="1040")
        self.addCleanup(self.ws.close)

    def stored_values(self, path):
        with enc.EncryptedClientStore.open_with_password(path, PASSWORD) as store:
            return store.get_draft(2025)["data"]["screens"]["1040"]


class WorkspaceTests(Base):
    def test_encrypt_open_save_and_wrong_password(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        self.assertTrue(enc.is_password_encrypted(self.path))
        self.assertEqual([p.name for p in self.folder.glob("*.taxora")], [Path(self.path).name])
        rows, problems = self.ws.clients()
        self.assertEqual((rows[0]["encrypted"], rows[0]["name"], problems), (True, Path(self.path).name, []))
        with self.assertRaisesRegex(ValueError, "encrypted"):
            self.ws.open_client(self.path)
        with self.assertRaisesRegex(enc.EncryptedStorageError, "wrong password"):
            self.ws.open_client(self.path, WRONG)
        self.assertIsNone(self.ws.store)
        self.ws.open_client(self.path, PASSWORD)
        self.ws.set_value("1040", NAME, "123.00")
        self.ws.save()
        # written to the encrypted file at save time, not only on close
        self.assertEqual(self.stored_values(self.path), {NAME: "123.00"})
        self.ws.close()
        self.assertEqual(self.stored_values(self.path), {NAME: "123.00"})
        self.assertEqual(files_containing(self.folder, PASSWORD), [])

    def test_failed_open_keeps_the_current_client(self):
        other = self.ws.create_client(number="200", code="SYN2", name="Second", entity="1040")
        self.ws.encrypt_client(other, PASSWORD)
        self.ws.open_client(self.path)
        with self.assertRaises(enc.EncryptedStorageError):
            self.ws.open_client(other, WRONG)
        self.assertEqual(self.ws.store.client["client_number"], "100")
        with self.assertRaisesRegex(ValueError, "Close this client"):
            self.ws.encrypt_client(self.path, PASSWORD)

    def test_failed_write_stays_unsaved(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        self.ws.open_client(self.path, PASSWORD)
        self.ws.set_value("1040", NAME, "5.00")
        with mock.patch.object(enc, "_write_atomic", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.ws.save()
        self.assertTrue(self.ws.dirty)
        self.ws.save()
        self.assertFalse(self.ws.dirty)

    def test_backup_and_restore_keep_encryption(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        self.ws.open_client(self.path, PASSWORD)
        archive = self.folder.parent / "one.bak"
        self.ws.backup(archive)
        self.assertTrue(enc.is_password_backup(archive))
        self.ws.close()
        Path(self.path).unlink()
        with self.assertRaisesRegex(ValueError, "password"):
            self.ws.restore(archive)
        with self.assertRaises(enc.EncryptedStorageError):
            self.ws.restore(archive, password=WRONG)
        self.assertEqual(list(self.folder.glob("*.taxora")), [])
        restored = self.ws.restore(archive, password=PASSWORD)
        self.assertEqual(restored, self.path)
        self.assertTrue(enc.is_password_encrypted(restored))
        self.ws.open_client(restored, PASSWORD)
        self.assertEqual(self.ws.audit()[-1]["action"], "restore_backup")


def run(*argv, password=PASSWORD):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch("getpass.getpass", return_value=password), redirect_stdout(out), redirect_stderr(err):
        code = main([str(a) for a in argv])
    return code, out.getvalue() + err.getvalue()


class PasswordChangeTests(Base):
    NEW = "another-synthetic-Passw0rd!"

    def test_change_then_remove(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        with self.assertRaisesRegex(enc.EncryptedStorageError, "wrong password"):
            self.ws.change_password(self.path, WRONG, self.NEW)
        with self.assertRaisesRegex(enc.EncryptedStorageError, "same as"):
            self.ws.change_password(self.path, PASSWORD, PASSWORD)
        self.ws.change_password(self.path, PASSWORD, self.NEW)
        with self.assertRaisesRegex(enc.EncryptedStorageError, "wrong password"):
            self.ws.open_client(self.path, PASSWORD)
        self.ws.open_client(self.path, self.NEW)
        with self.assertRaisesRegex(ValueError, "Close this client"):
            self.ws.remove_password(self.path, self.NEW)
        self.ws.close()
        with self.assertRaisesRegex(enc.EncryptedStorageError, "wrong password"):
            self.ws.remove_password(self.path, PASSWORD)
        self.assertTrue(enc.is_password_encrypted(self.path))
        self.ws.remove_password(self.path, self.NEW)
        self.assertFalse(enc.is_password_encrypted(self.path))
        self.assertEqual([p.name for p in self.folder.glob("*.taxora")], [Path(self.path).name])
        with ClientStore(self.path) as store:
            self.assertEqual(store.client["client_number"], "100")
        self.assertEqual(files_containing(self.folder, self.NEW), [])

    def test_cli_prompts_only(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            with mock.patch("getpass.getpass", side_effect=[PASSWORD, self.NEW, "typo"]):
                self.assertEqual(main(["--change-password", self.path]), 1)
            with mock.patch("getpass.getpass", side_effect=[PASSWORD, self.NEW, self.NEW]):
                self.assertEqual(main(["--change-password", self.path]), 0)
            with mock.patch("getpass.getpass", side_effect=[self.NEW]):
                self.assertEqual(main(["--remove-password", self.path]), 0)
        self.assertFalse(enc.is_password_encrypted(self.path))
        self.assertNotIn(self.NEW, out.getvalue())


class CliTests(Base):
    def test_encrypted_client(self):
        self.ws.encrypt_client(self.path, PASSWORD)
        archive, restored = self.folder.parent / "a.bak", self.folder.parent / "restored.taxora"
        code, text = run("--backup-client", self.path, archive, password=WRONG)
        self.assertEqual(code, 1)
        self.assertIn("wrong password", text)
        self.assertNotIn(WRONG, text)
        self.assertFalse(archive.exists())
        self.assertEqual(run("--backup-client", self.path, archive)[0], 0)
        self.assertEqual(run("--backup-client", self.path, archive)[0], 1)      # never overwrites
        self.assertEqual(run("--restore-client", archive, restored, password=WRONG)[0], 1)
        self.assertFalse(restored.exists())
        code, text = run("--restore-client", archive, restored, "--actor", "Tester")
        self.assertEqual(code, 0, text)
        self.assertTrue(enc.is_password_encrypted(restored))
        self.assertEqual(files_containing(self.folder.parent, PASSWORD), [])

    def test_plain_client_needs_a_key_file(self):
        archive, restored = self.folder.parent / "p.bak", self.folder.parent / "p.taxora"
        code, text = run("--backup-client", self.path, archive)
        self.assertEqual(code, 1)
        self.assertIn("--backup-key", text)
        key = self.folder.parent / "k.key"
        key.write_bytes(bytes(range(32)))
        self.assertEqual(run("--backup-client", self.path, archive, "--backup-key", key)[0], 0)
        self.assertEqual(run("--restore-client", archive, restored)[0], 1)
        self.assertEqual(run("--restore-client", archive, restored, "--backup-key", key)[0], 0)
        with ClientStore(restored) as store:
            self.assertEqual(store.client["client_number"], "100")


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class DialogTests(Base):
    def setUp(self):
        super().setUp()
        from taxora.ui.workspace import WorkspaceApp
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = WorkspaceApp(self.root, self.ws)
        self.root.update()

    def dialog(self, start):
        from taxora.ui import workspace as view
        made = []
        real = view.PasswordDialog
        with mock.patch.object(view, "PasswordDialog", side_effect=lambda *a, **k: made.append(real(*a, **k))):
            start()
        self.root.update()
        return made[0]

    def test_change_password_dialogs(self):
        from taxora.ui import workspace as view
        self.ws.encrypt_client(self.path, PASSWORD)
        self.app.refresh_clients()
        self.app.client_tree.selection_set("0")
        made = []
        real = view.PasswordDialog
        with mock.patch.object(view, "PasswordDialog", side_effect=lambda *a, **k: made.append(real(*a, **k))):
            self.app.change_password_selected()
            made[0].password.set(PASSWORD)
            made[0].submit()
            made[1].password.set("new-synthetic-1")
            made[1].repeat.set("new-synthetic-1")
            made[1].submit()
        self.ws.open_client(self.path, "new-synthetic-1")

    def test_encrypt_then_open(self):
        self.app.client_tree.selection_set("0")
        box = self.dialog(self.app.encrypt_selected)
        self.assertEqual({e.cget("show") for e in box.entries}, {"\u2022"})
        box.password.set(PASSWORD)
        box.repeat.set(WRONG)
        box.submit()
        self.assertIn("do not match", box.error.cget("text"))
        self.assertFalse(enc.is_password_encrypted(self.path))
        box.password.set(PASSWORD)
        box.repeat.set(PASSWORD)
        box.submit()
        self.assertTrue(enc.is_password_encrypted(self.path))
        self.assertEqual(self.app.client_tree.item("0", "values")[5], "ENCRYPTED")

        self.app.client_tree.selection_set("0")
        box = self.dialog(self.app.open_selected)
        box.password.set(WRONG)
        box.submit()
        self.assertIn("Wrong password", box.error.cget("text"))
        self.assertNotIn(WRONG, box.error.cget("text"))
        self.assertEqual(box.password.get(), "")
        self.assertIsNone(self.ws.store)
        box.password.set(PASSWORD)
        box.submit()
        self.assertTrue(self.ws.encrypted)
        self.assertIn("encrypted", self.app.header.cget("text"))
        self.ws.set_value("1040", NAME, "9.00")
        self.app._autosave()
        self.assertEqual(self.stored_values(self.path), {NAME: "9.00"})
        self.assertEqual(files_containing(self.folder, PASSWORD), [])


if __name__ == "__main__":
    unittest.main()
