"""Version 2 password container, migration and CLI. Synthetic data only."""
import contextlib
import io
import logging
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from taxora import backup, encrypted_storage as enc
from taxora.__main__ import main
from taxora.encrypted_storage import EncryptedClientStore as Store, EncryptedStorageError
from taxora.storage import ClientStore, InvalidStoreError

PASSWORD = "synthetic-Passphrase-7"
IDENTITY = dict(client_number="1", client_code="SYN", display_name="Synthetic Marker Client",
                entity_type="1040")


class EncryptionAtRestTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.path = self.dir / "client.taxora"
        self.plain = self.dir / "plain.taxora"

    def make_plain(self):
        with ClientStore.create(self.plain, synthetic=True, **IDENTITY) as store:
            store.save_draft(2025, {"income": "100.00"}, expected_revision=0)

    def make_encrypted(self):
        Store.create_with_password(self.path, PASSWORD, synthetic=True, **IDENTITY).close()

    def test_header_is_versioned_and_salt_and_nonce_change_on_every_write(self):
        self.make_encrypted()
        first = self.path.read_bytes()
        Store.open_with_password(self.path, PASSWORD).close()
        second = self.path.read_bytes()
        self.assertEqual(first[:12], enc.PASSWORD_MAGIC_V2 + bytes((1, 17, 8, 1)))
        self.assertNotEqual(first[12:28], second[12:28])
        self.assertNotEqual(first[28:40], second[28:40])
        for data in (first, second):
            self.assertNotIn(b"Synthetic Marker Client", data)
            self.assertNotIn(PASSWORD.encode(), data)

    def test_wrong_password_and_tampering_fail_closed(self):
        self.make_encrypted()
        good = self.path.read_bytes()
        with self.assertRaisesRegex(EncryptedStorageError, "wrong password or"):
            Store.open_with_password(self.path, "nope")
        for offset in (0, 8, 9, 10, 11, 12, 28, 40, len(good) - 1):
            damaged = bytearray(good)
            damaged[offset] ^= 0x40
            self.path.write_bytes(damaged)
            with self.subTest(offset=offset), self.assertRaises(EncryptedStorageError):
                Store.open_with_password(self.path, PASSWORD)
            self.assertEqual(self.path.read_bytes(), bytes(damaged))
        self.path.write_bytes(good[:30])
        with self.assertRaisesRegex(EncryptedStorageError, "truncated"):
            Store.open_with_password(self.path, PASSWORD)

    def test_version_1_password_file_still_opens_and_is_upgraded(self):
        self.make_plain()
        salt, nonce = b"s" * 16, b"n" * 12
        header = enc.PASSWORD_MAGIC + salt
        key = enc._password_key(PASSWORD, salt)
        self.path.write_bytes(header + nonce + AESGCM(key).encrypt(nonce, self.plain.read_bytes(), header))
        with Store.open_with_password(self.path, PASSWORD) as store:
            self.assertEqual(store.get_draft(2025)["data"]["income"], "100.00")
        self.assertTrue(self.path.read_bytes().startswith(enc.PASSWORD_MAGIC_V2))

    def test_failed_save_keeps_old_file_and_session_edits(self):
        self.make_encrypted()
        before = self.path.read_bytes()
        store = Store.open_with_password(self.path, PASSWORD)
        store.save_draft(2025, {"income": "5.00"}, expected_revision=0)
        with mock.patch.object(backup.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                store.close()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.dir.glob("*.tmp")), [])
        store.close()
        with Store.open_with_password(self.path, PASSWORD) as reopened:
            self.assertEqual(reopened.get_draft(2025)["data"]["income"], "5.00")

    def test_stale_temp_file_does_not_block_saving(self):
        self.make_encrypted()
        self.path.with_name("client.taxora.tmp").write_bytes(b"left by a crash")
        Store.open_with_password(self.path, PASSWORD).close()

    def test_unencrypted_files_still_open_and_encrypted_ones_are_named(self):
        self.make_plain()
        with enc.open_client_store(self.plain, plaintext=True) as store:
            self.assertEqual(store.client["client_code"], "SYN")
        with self.assertRaisesRegex(EncryptedStorageError, "not encrypted"):
            Store.open_with_password(self.plain, PASSWORD)
        self.make_encrypted()
        with self.assertRaisesRegex(InvalidStoreError, "encrypted"):
            ClientStore(self.path)

    def test_migration_keeps_original_unless_asked(self):
        self.make_plain()
        original = self.plain.read_bytes()
        enc.migrate_to_encrypted(self.plain, self.path, PASSWORD)
        self.assertEqual(self.plain.read_bytes(), original)
        other = self.dir / "other.taxora"
        enc.migrate_to_encrypted(self.plain, other, PASSWORD, remove_original=True)
        self.assertFalse(self.plain.exists())
        with Store.open_with_password(other, PASSWORD) as store:
            self.assertEqual(store.get_draft(2025)["data"]["income"], "100.00")

    def test_migration_failures_never_touch_original(self):
        self.make_plain()
        original = self.plain.read_bytes()
        real = enc._decrypt_password
        patches = (mock.patch.object(enc, "_decrypt_password", lambda p, pw: real(p, pw) + b"x"),
                   mock.patch.object(backup.os, "replace", side_effect=OSError("disk full")))
        for patch in patches:
            with patch, self.assertRaises((EncryptedStorageError, OSError)):
                enc.migrate_to_encrypted(self.plain, self.path, PASSWORD, remove_original=True)
            self.assertEqual(self.plain.read_bytes(), original)
            self.assertFalse(self.path.exists())
        with self.assertRaises(FileExistsError):
            enc.migrate_to_encrypted(self.plain, self.plain, PASSWORD, remove_original=True)
        self.assertEqual(self.plain.read_bytes(), original)

    def test_password_backup_is_sealed_and_fails_closed(self):
        archive = self.dir / "client.txbackup"
        with Store.create_with_password(self.path, PASSWORD, synthetic=True, **IDENTITY) as store:
            store.backup_encrypted(archive)
            with self.assertRaises(backup.BackupError):
                store.backup_encrypted(self.path)
        data = archive.read_bytes()
        self.assertTrue(data.startswith(enc.PASSWORD_BACKUP_MAGIC_V2))
        self.assertNotIn(b"Synthetic Marker Client", data)
        restored = self.dir / "restored.taxora"
        with self.assertRaises(EncryptedStorageError):
            Store.restore_encrypted_with_password(archive, restored, "nope")
        archive.write_bytes(data[:-1] + bytes((data[-1] ^ 1,)))
        with self.assertRaises(EncryptedStorageError):
            Store.restore_encrypted_with_password(archive, restored, PASSWORD)
        self.assertFalse(restored.exists())
        archive.write_bytes(data)
        Store.restore_encrypted_with_password(archive, restored, PASSWORD)
        with Store.open_with_password(restored, PASSWORD) as store:
            self.assertEqual(store.client["client_code"], "SYN")

    def test_backup_never_overwrites_its_source(self):
        self.make_plain()
        original = self.plain.read_bytes()
        with self.assertRaises(backup.BackupError):
            backup.create_backup(self.plain, self.plain, b"k" * 32)
        self.assertEqual(self.plain.read_bytes(), original)

    def test_cli_round_trip_never_prints_or_logs_password(self):
        self.make_plain()
        output, log = io.StringIO(), io.StringIO()
        handler = logging.StreamHandler(log)
        logging.getLogger().addHandler(handler)
        self.addCleanup(logging.getLogger().removeHandler, handler)
        back = self.dir / "back.taxora"
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            with mock.patch("getpass.getpass", side_effect=[PASSWORD, "different"]):
                self.assertEqual(main(["--encrypt-client", str(self.plain), str(self.path)]), 1)
            self.assertFalse(self.path.exists())
            with mock.patch("getpass.getpass", return_value=PASSWORD):
                self.assertEqual(main(["--encrypt-client", str(self.plain), str(self.path)]), 0)
            with mock.patch("getpass.getpass", return_value="nope"):
                self.assertEqual(main(["--decrypt-client", str(self.path), str(back)]), 1)
            self.assertFalse(back.exists())
            with mock.patch("getpass.getpass", return_value=PASSWORD):
                self.assertEqual(main(["--decrypt-client", str(self.path), str(back)]), 0)
        self.assertNotIn(PASSWORD, output.getvalue() + log.getvalue())
        with ClientStore(back) as store:
            self.assertEqual(store.get_draft(2025)["data"]["income"], "100.00")


if __name__ == "__main__":
    unittest.main()
