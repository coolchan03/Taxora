import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from taxora import storage
from taxora.storage import ClientStore, InvalidStoreError


def make(tmp, name="c.taxora", **kw):
    base = dict(client_number="1001", client_code="SMITH", display_name="Smith", entity_type="1040")
    base.update(kw)
    return ClientStore.create(Path(tmp) / name, **base)


class StorageV2Tests(unittest.TestCase):
    def test_real_data_needs_acknowledgement(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                make(tmp, synthetic=False)
            self.assertFalse((Path(tmp) / "c.taxora").exists())
            with make(tmp, synthetic=False, acknowledge_unencrypted=True) as s:
                self.assertFalse(s.client["synthetic"])
                self.assertIn("unencrypted", s.audit_entries()[0]["detail"])
            with ClientStore(Path(tmp) / "c.taxora") as again:
                self.assertFalse(again.client["synthetic"])

    def test_audit_trail_is_persisted_and_chained(self):
        with tempfile.TemporaryDirectory() as tmp:
            with make(tmp) as s:
                s.update_client(preparer="AB")
                s.save_draft(2025, {"x": 1}, expected_revision=0)
                s.record_audit("AB", "print", "client copy")
            with ClientStore(Path(tmp) / "c.taxora") as s:
                e = s.audit_entries()
                self.assertEqual([x["action"] for x in e], ["create_client", "update_client", "save_draft", "print"])
                self.assertEqual(e[2]["actor"], "AB")
                self.assertEqual(e[1]["entry_hash"], e[2]["previous_hash"])
                with self.assertRaises(ValueError):
                    s.record_audit("", "print")

    def test_tampered_audit_log_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with make(tmp) as s:
                s.record_audit("AB", "print", "a")
            db = sqlite3.connect(Path(tmp) / "c.taxora")
            db.execute("UPDATE audit_log SET detail='edited' WHERE sequence=2")
            db.commit()
            db.close()
            with self.assertRaises(InvalidStoreError):
                ClientStore(Path(tmp) / "c.taxora")

    def test_version_1_file_is_migrated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.taxora"
            db = sqlite3.connect(path)
            for statement in storage._SCHEMA_V1.values():
                db.execute(statement)
            db.execute(f"PRAGMA application_id={storage.APPLICATION_ID}")
            db.execute("PRAGMA user_version=1")
            db.execute("INSERT INTO client VALUES (1,?,?,?,?,?,'','',1,?,?)",
                       (str(uuid4()), "7", "OLD", "Old Client", "1040", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z"))
            db.execute("INSERT INTO drafts VALUES (2025,1,'{\"a\":1}',?, '2025-01-02T00:00:00Z')", ("0" * 64,))
            db.execute("INSERT INTO draft_history VALUES (2025,1,'{\"a\":1}',?, '2025-01-02T00:00:00Z')", ("0" * 64,))
            db.commit()
            db.close()
            with self.assertRaises(InvalidStoreError):
                # the placeholder digest is not the real one, so the old file is not valid; proves migration does not hide corruption
                ClientStore(path)

    def test_valid_version_1_file_migrates(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make(tmp, "new.taxora")
            src.save_draft(2025, {"a": 1}, expected_revision=0)
            snap = src.get_draft(2025)
            src.close()
            path = Path(tmp) / "old.taxora"
            db = sqlite3.connect(path)
            for statement in storage._SCHEMA_V1.values():
                db.execute(statement)
            db.execute(f"PRAGMA application_id={storage.APPLICATION_ID}")
            db.execute("PRAGMA user_version=1")
            db.execute("INSERT INTO client VALUES (1,?,?,?,?,?,'','',1,?,?)",
                       (str(uuid4()), "7", "OLD", "Old Client", "1040", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z"))
            row = ("2025", 1, '{"a":1}', snap["digest"], snap["saved_at"])
            db.execute("INSERT INTO drafts VALUES (?,?,?,?,?)", row)
            db.execute("INSERT INTO draft_history VALUES (?,?,?,?,?)", row)
            db.commit()
            db.close()
            with ClientStore(path) as s:
                self.assertEqual(s.get_draft(2025)["data"], {"a": 1})
                self.assertEqual(s.client["client_code"], "OLD")
                self.assertEqual(s.audit_entries()[0]["action"], "migrate_schema")
            with ClientStore(path) as again:  # second open must not migrate again
                self.assertEqual(len(again.audit_entries()), 1)


if __name__ == "__main__":
    unittest.main()
