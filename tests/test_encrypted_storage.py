import os
import tempfile
import unittest
from pathlib import Path

from taxora.encrypted_storage import EncryptedClientStore, EncryptedStorageError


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


if __name__ == "__main__":
    unittest.main()
