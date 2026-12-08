import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from taxora import backup

SYNTHETIC_TAXORA = b"TAXORA-SYNTHETIC-STORE\n" + bytes(range(256)) * 4
KEY = bytes(range(32))
OTHER_KEY = bytes(range(1, 33))


class BackupRoundTripTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.source = self.dir / "client.taxora"
        self.source.write_bytes(SYNTHETIC_TAXORA)
        self.archive = self.dir / "client.taxora.bak"

    def tearDown(self):
        self._tmp.cleanup()

    def test_round_trip_restores_identical_bytes(self):
        backup.create_backup(self.source, self.archive, KEY)
        restored = self.dir / "restored.taxora"
        backup.restore_backup(self.archive, restored, KEY)
        self.assertEqual(restored.read_bytes(), SYNTHETIC_TAXORA)

    def test_archive_does_not_contain_plaintext(self):
        backup.create_backup(self.source, self.archive, KEY)
        self.assertNotIn(b"TAXORA-SYNTHETIC-STORE", self.archive.read_bytes())

    def test_backup_creation_leaves_no_temporary_file(self):
        backup.create_backup(self.source, self.archive, KEY)
        self.assertFalse(any(self.archive.parent.glob(self.archive.name + ".*.backup")))

    def test_create_returns_manifest_with_hash(self):
        manifest = backup.create_backup(self.source, self.archive, KEY)
        self.assertEqual(manifest["sha256"], backup.sha256_hex(SYNTHETIC_TAXORA))
        self.assertEqual(manifest["size"], len(SYNTHETIC_TAXORA))

    def test_wrong_key_is_refused_and_writes_nothing(self):
        backup.create_backup(self.source, self.archive, KEY)
        dest = self.dir / "restored.taxora"
        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.archive, dest, OTHER_KEY)
        self.assertFalse(dest.exists())

    def test_tampered_archive_is_refused(self):
        backup.create_backup(self.source, self.archive, KEY)
        data = bytearray(self.archive.read_bytes())
        data[-1] ^= 0x01
        self.archive.write_bytes(bytes(data))
        dest = self.dir / "restored.taxora"
        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.archive, dest, KEY)
        self.assertFalse(dest.exists())

    def test_restore_does_not_overwrite_without_flag(self):
        backup.create_backup(self.source, self.archive, KEY)
        existing = self.dir / "existing.taxora"
        existing.write_bytes(b"LIVE-DATA")
        with self.assertRaises(FileExistsError):
            backup.restore_backup(self.archive, existing, KEY)
        self.assertEqual(existing.read_bytes(), b"LIVE-DATA")

    def test_restore_overwrites_with_explicit_flag(self):
        backup.create_backup(self.source, self.archive, KEY)
        existing = self.dir / "existing.taxora"
        existing.write_bytes(b"LIVE-DATA")
        backup.restore_backup(self.archive, existing, KEY, overwrite=True)
        self.assertEqual(existing.read_bytes(), SYNTHETIC_TAXORA)

    def test_missing_or_short_key_is_refused(self):
        with self.assertRaises(backup.BackupError):
            backup.create_backup(self.source, self.archive, b"")
        with self.assertRaises(backup.BackupError):
            backup.create_backup(self.source, self.archive, b"short")
        self.assertFalse(self.archive.exists())

    def test_non_object_manifest_is_refused_as_backup_error(self):
        backup.create_backup(self.source, self.archive, KEY)
        dest = self.dir / "restored.taxora"
        with patch("taxora.backup.json.loads", return_value=[]):
            with self.assertRaises(backup.BackupError):
                backup.restore_backup(self.archive, dest, KEY)
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
