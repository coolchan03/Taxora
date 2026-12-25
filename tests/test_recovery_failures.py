"""Audit BUG-021 (automated part): failed backups, restores and stale writes keep old client data intact."""
import tempfile
import unittest
from pathlib import Path

from taxora import backup
from taxora import encrypted_storage as enc
from taxora.storage import VersionConflict
from taxora.workspace import Workspace

PASSWORD = "correct horse battery staple"
KEY = bytes(range(32))


def make_password_client(path):
    with enc.EncryptedClientStore.create_with_password(
            path, PASSWORD, client_number="1", client_code="SYN", display_name="Synthetic", entity_type="1040") as store:
        store.save_draft(2025, {"income": "100.00"}, expected_revision=0)


class RecoveryFailureTests(unittest.TestCase):
    def test_wrong_password_leaves_the_container_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            make_password_client(path)
            before = path.read_bytes()
            with self.assertRaises(enc.EncryptedStorageError):
                enc.EncryptedClientStore.open_with_password(path, "wrong password")
            self.assertEqual(path.read_bytes(), before)
            with enc.EncryptedClientStore.open_with_password(path, PASSWORD) as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "100.00")

    def test_corrupted_password_backup_is_refused_and_leaves_existing_file_intact(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path, archive = root / "client.taxora", root / "client.backup"
            with enc.EncryptedClientStore.create_with_password(
                    path, PASSWORD, client_number="1", client_code="SYN", display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "200.00"}, expected_revision=0)
                store.backup_encrypted_with_password(archive)
            data = bytearray(archive.read_bytes())
            data[-1] ^= 0xFF
            archive.write_bytes(bytes(data))
            existing = root / "restored.taxora"
            existing.write_bytes(b"OLD-CLIENT-DATA")
            with self.assertRaises(FileExistsError):
                enc.EncryptedClientStore.restore_encrypted_with_password(archive, existing, PASSWORD)
            self.assertEqual(existing.read_bytes(), b"OLD-CLIENT-DATA")
            fresh = root / "fresh.taxora"
            with self.assertRaises(enc.EncryptedStorageError):
                enc.EncryptedClientStore.restore_encrypted_with_password(archive, fresh, PASSWORD)
            self.assertFalse(fresh.exists())

    def test_truncated_key_backup_is_refused_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "client.taxora"
            source.write_bytes(b"TAXORA-SYNTHETIC-STORE\n" + bytes(range(256)) * 4)
            archive = root / "client.taxora.bak"
            backup.create_backup(source, archive, KEY)
            archive.write_bytes(archive.read_bytes()[:20])
            dest = root / "restored.taxora"
            with self.assertRaises(backup.BackupError):
                backup.restore_backup(archive, dest, KEY)
            self.assertFalse(dest.exists())
            self.assertEqual(source.read_bytes()[:22], b"TAXORA-SYNTHETIC-STORE")

    def test_stale_window_save_and_autosave_keep_the_newer_data(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Workspace(folder, preparer="A")
            path = first.create_client(number="1", code="T", name="Synthetic", entity="1040")
            first.open_client(path)
            first.set_value("1040", "1040:p1:1a", "100")
            first.save()
            first.close()

            older, newer = Workspace(folder, preparer="A"), Workspace(folder, preparer="B")
            older.open_client(path)
            newer.open_client(path)
            newer.set_value("1040", "1040:p1:1a", "200")
            newer.save()
            older.set_value("1040", "1040:p1:1a", "300")
            with self.assertRaises(VersionConflict):
                older.save()
            with self.assertRaises(VersionConflict):
                older.store.autosave_draft(2025, older._draft, expected_revision=older._revision)
            older.close()
            newer.close()

            check = Workspace(folder, preparer="C")
            check.open_client(path)
            self.assertEqual(check.values("1040"), {"1040:p1:1a": "200"})
            check.close()


if __name__ == "__main__":
    unittest.main()
