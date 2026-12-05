"""Lossless migration and point-in-time source reconciliation on real files."""
from contextlib import closing
import importlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from taxora.storage import ClientStore
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_return_identity import full_identity


class ReturnMigrationTests(unittest.TestCase):
    def setUp(self):
        try:
            self.api = importlib.import_module("taxora.return_migration")
        except ModuleNotFoundError as error:
            if error.name != "taxora.return_migration":
                raise
            self.fail("Lossless return migration implementation is missing.")
        self.folder = tempfile.TemporaryDirectory(prefix="migration-v2-")
        self.addCleanup(self.folder.cleanup)
        self.source = Path(self.folder.name)/"source.taxora"
        self.target = Path(self.folder.name)/"target.taxora"
        self.legacy = ClientStore.create(
            self.source, client_number="SYN-MIG-01", client_code="MIG",
            display_name="Synthetic migration entity", entity_type="business", synthetic=True)
        self.addCleanup(self.legacy.close)

    def seed(self):
        self.legacy.update_client(preparer="Synthetic preparer", reviewer="Synthetic reviewer")
        self.legacy.save_draft(2023, {"amount": "111.01", "missing": None}, expected_revision=0)
        self.legacy.save_draft(2024, {
            "identity": {"name": "Synthetic historical name"},
            "forms": {"1120-H": {"amount": "222.02"}}, "sources": [{"page": 7}],
        }, expected_revision=0)
        self.legacy.save_draft(2024, {
            "identity": {"name": "Synthetic revised name"},
            "forms": {"1065": {"amount": "333.03"}}, "sources": [{"page": 9}],
        }, expected_revision=1)

    def raw(self):
        db = sqlite3.connect(self.source.as_uri()+"?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            return {
                "client": [dict(r) for r in db.execute("SELECT * FROM client")],
                "drafts": [dict(r) for r in db.execute("SELECT * FROM drafts ORDER BY tax_year")],
                "history": [dict(r) for r in db.execute(
                    "SELECT * FROM draft_history ORDER BY tax_year,revision")],
            }
        finally:
            db.close()

    def test_exact_archive_unknown_scope_and_native_revision_preserve_source(self):
        self.seed()
        before = self.raw()
        source_bytes = self.source.read_bytes()
        with self.api.migrate_v1(self.source, self.target) as target:
            self.assertEqual(target.client, self.legacy.client)
            for key, table, order in (
                    ("client", "legacy_client", "singleton"),
                    ("drafts", "legacy_drafts", "tax_year"),
                    ("history", "legacy_draft_history", "tax_year,revision")):
                actual = [dict(row) for row in target._db.execute(f"SELECT * FROM {table} ORDER BY {order}")]
                self.assertEqual(actual, before[key])
            returns = target.list_returns()
            self.assertEqual([r["identity"]["tax_year"] for r in returns], [2023, 2024])
            annual = returns[1]
            self.assertEqual(annual["revision"], 2)
            self.assertEqual(annual["digest_scheme"], "payload-v1")
            self.assertEqual(annual["digest"], before["drafts"][1]["digest"])
            for field in ("jurisdiction", "primary_form", "period_start", "period_end"):
                self.assertIsNone(annual["identity"][field])
            self.assertEqual(annual["identity"]["filing_kind"], "unknown")
            self.assertIs(annual["identity"]["confirmed"], False)
            history = target.history(annual["return_id"])
            self.assertEqual([r["data"] for r in history],
                             [json.loads(r["data_json"]) for r in before["history"] if r["tax_year"] == 2024])
            self.assertEqual([r["saved_at"] for r in history],
                             [r["saved_at"] for r in before["history"] if r["tax_year"] == 2024])
            status = self.api.assert_source_unchanged(target, self.source)
            self.assertIs(status["unchanged"], True)
            changed = target.save_return(
                annual["return_id"], annual["data"], expected_revision=2,
                identity=full_identity(primary_form="1120-H"))
            self.assertEqual(changed["revision"], 3)
            self.assertEqual(changed["digest_scheme"], "taxora-return-v2")
            self.assertEqual(target.history(annual["return_id"])[:2], history)
            for sql in ("UPDATE legacy_draft_history SET data_json='{}'",
                        "DELETE FROM legacy_client",
                        "INSERT INTO legacy_drafts SELECT * FROM legacy_drafts"):
                with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                    target._db.execute(sql)
        self.assertEqual(self.source.read_bytes(), source_bytes)
        self.assertEqual(self.raw(), before)
        from taxora.return_store import ReturnStore
        with ReturnStore(self.target) as reopened:
            self.assertEqual(reopened.get_return(annual["return_id"]), changed)
            self.assertEqual(reopened.history(annual["return_id"])[:2], history)
        target_bytes = self.target.read_bytes()
        with self.assertRaises(FileExistsError):
            self.api.migrate_v1(self.source, self.target)
        with self.assertRaises(FileExistsError):
            self.api.migrate_v1(self.source, self.source)
        self.assertEqual(self.target.read_bytes(), target_bytes)
        self.assertEqual(self.source.read_bytes(), source_bytes)

    def test_intervening_metadata_edit_is_detected(self):
        self.seed()
        with self.api.migrate_v1(self.source, self.target) as target:
            self.assertTrue(self.api.assert_source_unchanged(target, self.source)["unchanged"])
            self.legacy.update_client(reviewer="Different synthetic reviewer")
            with self.assertRaises(self.api.MigrationConflict):
                self.api.assert_source_unchanged(target, self.source)
            self.assertEqual(target.client["reviewer"], "Synthetic reviewer")

    def test_intervening_financial_revision_is_detected(self):
        self.seed()
        with self.api.migrate_v1(self.source, self.target) as target:
            self.legacy.save_draft(2024, {"amount": "444.04"}, expected_revision=2)
            with self.assertRaises(self.api.MigrationConflict):
                self.api.assert_source_unchanged(target, self.source)
            self.assertEqual(target.list_returns(tax_year=2024)[0]["revision"], 2)

    def test_uncommitted_source_edit_is_not_included_in_snapshot(self):
        self.seed()
        expected = self.raw()
        writer = sqlite3.connect(self.source)
        try:
            writer.execute("BEGIN IMMEDIATE")
            writer.execute("UPDATE drafts SET data_json='not a committed payload' WHERE tax_year=2024")
            with self.api.migrate_v1(self.source, self.target) as target:
                actual = [dict(r) for r in target._db.execute("SELECT * FROM legacy_drafts ORDER BY tax_year")]
                self.assertEqual(actual, expected["drafts"])
        finally:
            writer.rollback()
            writer.close()
        self.assertEqual(self.raw(), expected)

    def test_invalid_source_is_rejected_without_creating_target(self):
        self.seed()
        self.legacy.close()
        with closing(sqlite3.connect(self.source)) as raw, raw:
            raw.execute("UPDATE drafts SET data_json='{}' WHERE tax_year=2024")
        before = self.source.read_bytes()
        from taxora.storage import InvalidStoreError
        with self.assertRaises(InvalidStoreError):
            self.api.migrate_v1(self.source, self.target)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.source.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
