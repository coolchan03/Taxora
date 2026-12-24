import os
import tempfile
import unittest
from pathlib import Path

from taxora.backup import BackupError, backup_store, restore_store
from taxora.storage import ClientStore

KEY = bytes(range(32))


class StoreBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.store = ClientStore.create(self.dir / "a.taxora", client_number="1", client_code="A",
                                        display_name="A", entity_type="1040")
        self.store.save_draft(2025, {"line1": "100.00"}, expected_revision=0)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_round_trip_while_store_is_open(self):
        backup_store(self.store, self.dir / "a.bak", KEY)
        self.store.save_draft(2025, {"line1": "999.00"}, expected_revision=1)  # changes after the backup
        restore_store(self.dir / "a.bak", self.dir / "restored.taxora", KEY, actor="AB")
        with ClientStore(self.dir / "restored.taxora") as r:
            self.assertEqual(r.get_draft(2025)["data"], {"line1": "100.00"})
            self.assertEqual(r.audit_entries()[-1]["action"], "restore_backup")
            self.assertEqual(r.audit_entries()[-1]["actor"], "AB")
            self.assertEqual(r.history(2025)[0]["revision"], 1)

    def test_wrong_key_and_existing_file_leave_nothing(self):
        backup_store(self.store, self.dir / "a.bak", KEY)
        with self.assertRaises(BackupError):
            restore_store(self.dir / "a.bak", self.dir / "x.taxora", bytes(32), actor="AB")
        self.assertFalse((self.dir / "x.taxora").exists())
        with self.assertRaises(FileExistsError):
            restore_store(self.dir / "a.bak", self.dir / "a.taxora", KEY, actor="AB")

    def test_overwrite_replaces_and_requires_actor(self):
        backup_store(self.store, self.dir / "a.bak", KEY)
        with self.assertRaises(BackupError):
            restore_store(self.dir / "a.bak", self.dir / "y.taxora", KEY, actor=" ")
        restore_store(self.dir / "a.bak", self.dir / "y.taxora", KEY, actor="AB")
        restore_store(self.dir / "a.bak", self.dir / "y.taxora", KEY, actor="CD", overwrite=True)
        with ClientStore(self.dir / "y.taxora") as r:
            self.assertEqual(r.audit_entries()[-1]["actor"], "CD")

    def test_archive_of_a_non_store_is_refused(self):
        from taxora.backup import create_backup
        (self.dir / "junk.bin").write_bytes(b"not a database")
        create_backup(self.dir / "junk.bin", self.dir / "junk.bak", KEY)
        with self.assertRaises(BackupError):
            restore_store(self.dir / "junk.bak", self.dir / "z.taxora", KEY, actor="AB")
        self.assertFalse((self.dir / "z.taxora").exists())


if __name__ == "__main__":
    unittest.main()
