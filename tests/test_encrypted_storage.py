import os
import tempfile
import unittest
from pathlib import Path

from taxora.encrypted_storage import (EncryptedClientStore, EncryptedStorageError,
                                      key_store_provider, open_client_store,
                                      password_store_provider)


class EncryptedStorageTests(unittest.TestCase):
    def test_round_trip_persists_client_and_draft_without_plaintext_on_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            key = b"k" * 32
            with EncryptedClientStore.create(path, key, client_number="1", client_code="SYN",
                                             display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "100.00"}, expected_revision=0)
            raw = path.read_bytes()
            self.assertNotIn(b"Synthetic", raw)
            with EncryptedClientStore(path, key) as reopened:
                self.assertEqual(reopened.client["display_name"], "Synthetic")
                self.assertEqual(reopened.get_draft(2025)["data"]["income"], "100.00")

    def test_wrong_key_and_tampering_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            key = b"k" * 32
            with EncryptedClientStore.create(path, key, client_number="1", client_code="SYN",
                                             display_name="Synthetic", entity_type="1040"):
                pass
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore(path, b"x" * 32)
            data = bytearray(path.read_bytes()); data[-1] ^= 1; path.write_bytes(data)
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore(path, key)

    def test_key_length_is_required(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore.create(Path(folder) / "client.taxora", b"short",
                                            client_number="1", client_code="SYN",
                                            display_name="Synthetic", entity_type="1040")

    def test_encrypted_backup_and_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "client.taxora"
            archive = root / "client.taxora.backup"
            restored = root / "restored.taxora"
            key = b"k" * 32
            with EncryptedClientStore.create(path, key, client_number="1", client_code="SYN",
                                             display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "100.00"}, expected_revision=0)
                store.backup_encrypted(archive)
            EncryptedClientStore.restore_encrypted(archive, restored, key)
            with EncryptedClientStore(restored, key) as reopened:
                self.assertEqual(reopened.get_draft(2025)["data"]["income"], "100.00")

    def test_password_based_container_round_trip_and_wrong_password_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "password-client.taxora"
            with EncryptedClientStore.create_with_password(path, "correct horse battery staple",
                                                           client_number="1", client_code="SYN",
                                                           display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "200.00"}, expected_revision=0)
            with EncryptedClientStore.open_with_password(path, "correct horse battery staple") as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "200.00")
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore.open_with_password(path, "wrong password")

    def test_password_based_backup_and_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "client.taxora"
            archive = root / "client.backup"
            restored = root / "restored.taxora"
            password = "correct horse battery staple"
            with EncryptedClientStore.create_with_password(path, password,
                                                           client_number="1", client_code="SYN",
                                                           display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "300.00"}, expected_revision=0)
                store.backup_encrypted_with_password(archive)
            EncryptedClientStore.restore_encrypted_with_password(archive, restored, password)
            with EncryptedClientStore.open_with_password(restored, password) as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "300.00")
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore.restore_encrypted_with_password(archive, root / "wrong.taxora", "wrong password")

    def test_password_backup_leaves_no_temporary_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "client.taxora"
            archive = root / "client.backup"
            with EncryptedClientStore.create_with_password(path, "correct horse battery staple",
                                                           client_number="1", client_code="SYN",
                                                           display_name="Synthetic", entity_type="1040") as store:
                store.backup_encrypted_with_password(archive)
            self.assertFalse(any(root.glob(archive.name + ".*.tmp")))

    def test_password_rotation_reencrypts_with_fresh_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            old = "old password"
            new = "new password"
            with EncryptedClientStore.create_with_password(path, old,
                                                           client_number="1", client_code="SYN",
                                                           display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "400.00"}, expected_revision=0)
                store.change_password(new)
            with self.assertRaises(EncryptedStorageError):
                EncryptedClientStore.open_with_password(path, old)
            with EncryptedClientStore.open_with_password(path, new) as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "400.00")

    def test_raw_key_store_cannot_change_password(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            with EncryptedClientStore.create(path, b"k" * 32, client_number="1", client_code="SYN",
                                             display_name="Synthetic", entity_type="1040") as store:
                with self.assertRaises(EncryptedStorageError):
                    store.change_password("new password")

    def test_open_client_store_requires_explicit_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            with EncryptedClientStore.create(path, b"k" * 32, client_number="1", client_code="SYN",
                                             display_name="Synthetic", entity_type="1040"):
                pass
            with self.assertRaises(EncryptedStorageError):
                open_client_store(path)
            with open_client_store(path, key=b"k" * 32) as store:
                self.assertEqual(store.client["display_name"], "Synthetic")

    def test_password_provider_supplies_encrypted_open_and_create_callbacks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            opener, creator = password_store_provider("provider password")
            with creator(path, client_number="1", client_code="SYN",
                         display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "500.00"}, expected_revision=0)
            with opener(path) as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "500.00")

    def test_password_provider_rejects_empty_password(self):
        with self.assertRaises(EncryptedStorageError):
            password_store_provider("")

    def test_raw_key_provider_supplies_encrypted_open_and_create_callbacks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client.taxora"
            opener, creator = key_store_provider(b"k" * 32)
            with creator(path, client_number="1", client_code="SYN",
                         display_name="Synthetic", entity_type="1040") as store:
                store.save_draft(2025, {"income": "600.00"}, expected_revision=0)
            with opener(path) as store:
                self.assertEqual(store.get_draft(2025)["data"]["income"], "600.00")

    def test_raw_key_provider_validates_key_before_returning_callbacks(self):
        with self.assertRaises(EncryptedStorageError):
            key_store_provider(b"short")


if __name__ == "__main__":
    unittest.main()
