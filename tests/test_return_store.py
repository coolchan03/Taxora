"""Real SQLite contract tests for independently versioned returns."""
from contextlib import closing
import copy
import importlib
from pathlib import Path
import sqlite3
import tempfile
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_return_identity import full_identity

CLIENT = {
    "singleton": 1, "client_id": "00000000-0000-4000-8000-000000000001",
    "client_number": "SYN-100", "client_code": "SYN", "display_name": "Synthetic entity",
    "entity_type": "business", "preparer": "Synthetic preparer", "reviewer": "",
    "synthetic": 1, "created_at": "2026-12-01T00:00:00.000000Z",
    "updated_at": "2026-12-01T00:00:00.000000Z",
}


def memory_store(api):
    """Use the production schema and transaction methods with real SQLite."""
    db = sqlite3.connect(":memory:", isolation_level=None,
                         autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA trusted_schema=OFF")
    store = object.__new__(api.ReturnStore)
    store.path = None
    store._db = db
    api._initialize(db, copy.deepcopy(CLIENT))
    store._validate()
    return store


class ReturnStoreTests(unittest.TestCase):
    def setUp(self):
        try:
            self.api = importlib.import_module("taxora.return_store")
        except ModuleNotFoundError as error:
            if error.name != "taxora.return_store":
                raise
            self.fail("Independent return storage implementation is missing.")
        self.store = memory_store(self.api)
        self.addCleanup(self.store.close)

    def create(self, identity=None, data=None, **kwargs):
        return self.store.create_return(
            full_identity() if identity is None else identity,
            {"amount": "100.10"} if data is None else data,
            provenance={"source": "synthetic-entry"}, **kwargs)

    def test_independent_returns_do_not_share_revision_counters(self):
        federal = self.create()
        state = self.create(full_identity(jurisdiction="US-TX", primary_form="05-158"))
        self.assertNotEqual(federal["return_id"], state["return_id"])
        one = self.store.save_return(federal["return_id"], {"amount": "200.20"}, expected_revision=1)
        two = self.store.save_return(state["return_id"], {"amount": "300.30"}, expected_revision=1)
        self.assertEqual((one["revision"], two["revision"]), (2, 2))
        with self.assertRaises(self.api.ReturnVersionConflict) as caught:
            self.store.save_return(federal["return_id"], {"amount": "LOST"}, expected_revision=1)
        self.assertEqual(caught.exception.return_id, federal["return_id"])
        self.assertEqual(caught.exception.expected_revision, 1)
        self.assertEqual(caught.exception.actual_revision, 2)
        self.assertEqual(self.store.get_return(federal["return_id"]), one)
        self.assertEqual(self.store.get_return(state["return_id"]), two)
        self.assertEqual(self.store.history(federal["return_id"]), [federal, one])

    def test_failed_head_advance_rolls_back_inserted_version(self):
        first = self.create()
        self.store._db.execute(
            "CREATE TRIGGER fail_head BEFORE UPDATE ON return_heads "
            "BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                self.store.save_return(first["return_id"], {"amount": "999"}, expected_revision=1)
        finally:
            self.store._db.execute("DROP TRIGGER fail_head")
        self.assertEqual(self.store.get_return(first["return_id"]), first)
        self.assertEqual(self.store.history(first["return_id"]), [first])
        self.store._validate()

    def test_history_is_append_only_and_digest_binds_instance(self):
        first = self.create()
        other = self.create()
        self.assertNotEqual(first["digest"], other["digest"])
        self.assertEqual(first["digest_scheme"], "taxora-return-v2")
        second = self.store.save_return(first["return_id"], first["data"], expected_revision=1)
        self.assertNotEqual(first["digest"], second["digest"])
        for sql in ("DELETE FROM return_versions", "UPDATE return_versions SET digest='x'",
                    "DELETE FROM return_instances"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.store._db.execute(sql)
        self.assertEqual(self.store.history(first["return_id"]), [first, second])

    def test_confirmed_identity_requires_separate_correction_instance(self):
        first = self.create()
        with self.assertRaises(ValueError):
            self.store.save_return(first["return_id"], first["data"], expected_revision=1,
                                   identity=full_identity(primary_form="1065"))
        correction = self.create(
            full_identity(primary_form="1065"),
            correction_of={"return_id": first["return_id"], "revision": 1,
                           "reason": "Correct synthetic entity classification"})
        self.assertEqual(correction["creation"]["correction_of"]["return_id"], first["return_id"])
        self.assertEqual(correction["creation"]["correction_of"]["revision"], 1)
        self.assertEqual(correction["creation"]["correction_of"]["reason"],
                         "Correct synthetic entity classification")
        self.assertEqual(correction["identity"]["filing_kind"], "original")
        self.assertEqual(self.store.history(first["return_id"]), [first])

    def test_tax_year_and_known_filing_kind_cannot_change_on_unconfirmed_draft(self):
        first = self.create(full_identity(confirmed=False))
        for identity in (full_identity(tax_year=2023, confirmed=False),
                         full_identity(filing_kind="amended", confirmed=False)):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                self.store.save_return(first["return_id"], first["data"],
                                       expected_revision=1, identity=identity)
        self.assertEqual(self.store.history(first["return_id"]), [first])

    def test_unknown_identity_can_be_reviewed_without_rewriting_history(self):
        first = self.create({"tax_year": 2024})
        self.assertIn("jurisdiction_unknown", first["identity_issues"])
        second = self.store.save_return(first["return_id"], first["data"],
                                       expected_revision=1, identity=full_identity())
        self.assertEqual(second["identity_issues"], [])
        self.assertIsNone(self.store.get_return(first["return_id"], revision=1)["identity"]["jurisdiction"])
        self.assertEqual(self.store.history(first["return_id"]), [first, second])

    def test_amendment_anchors_original_version_after_later_draft_edit(self):
        original = self.create()
        amended = self.create(full_identity(
            filing_kind="amended", related_return_id=original["return_id"],
            related_revision=1))
        self.store.save_return(original["return_id"], {"amount": "999"}, expected_revision=1)
        result = self.store.get_return(amended["return_id"])
        self.assertEqual(result["identity"]["related_revision"], 1)
        self.assertEqual(self.store.get_return(original["return_id"], revision=1)["data"],
                         {"amount": "100.10"})
        self.assertEqual(result, amended)

    def test_unknown_filing_can_become_amended_with_explicit_anchor(self):
        original = self.create()
        draft = self.create({"tax_year": 2024})
        saved = self.store.save_return(draft["return_id"], draft["data"], expected_revision=1,
                                      identity=full_identity(
                                          filing_kind="amended",
                                          related_return_id=original["return_id"],
                                          related_revision=1))
        self.assertEqual(saved["identity"]["filing_kind"], "amended")
        self.assertEqual(saved["revision"], 2)

    def test_relationship_cycles_and_self_links_are_rejected(self):
        one = self.create({"tax_year": 2024})
        two = self.create({"tax_year": 2024})
        linked = self.store.save_return(one["return_id"], one["data"], expected_revision=1,
                                       identity={"tax_year": 2024, "filing_kind": "amended",
                                                 "related_return_id": two["return_id"],
                                                 "related_revision": 1})
        with self.assertRaises(ValueError):
            self.store.save_return(two["return_id"], two["data"], expected_revision=1,
                                   identity={"tax_year": 2024, "filing_kind": "amended",
                                             "related_return_id": one["return_id"],
                                             "related_revision": 2})
        with self.assertRaises(ValueError):
            self.store.save_return(one["return_id"], one["data"], expected_revision=2,
                                   identity={"tax_year": 2024, "filing_kind": "amended",
                                             "related_return_id": one["return_id"],
                                             "related_revision": 1})
        self.assertEqual(self.store.get_return(one["return_id"]), linked)
        self.assertEqual(self.store.history(two["return_id"]), [two])

    def test_missing_or_cross_container_target_is_rejected(self):
        from uuid import uuid4
        identity = full_identity(filing_kind="amended", confirmed=False,
                                 related_return_id=str(uuid4()), related_revision=1)
        with self.assertRaises(ValueError):
            self.create(identity)
        self.assertEqual(self.store.list_returns(), [])
        original = self.create()
        with self.assertRaises(ValueError):
            self.create(full_identity(filing_kind="amended", confirmed=False,
                                      related_return_id=original["return_id"], related_revision=2))
        self.assertEqual(len(self.store.list_returns()), 1)

    def test_known_scope_conflict_is_visible_and_cannot_be_confirmed(self):
        original = self.create()
        identity = full_identity(filing_kind="amended", primary_form="1065",
                                 related_return_id=original["return_id"], related_revision=1,
                                 confirmed=False)
        draft = self.create(identity)
        self.assertIn("related_scope_conflict:primary_form", draft["identity_issues"])
        with self.assertRaises(ValueError):
            self.store.save_return(draft["return_id"], draft["data"], expected_revision=1,
                                   identity={**identity, "confirmed": True})
        self.assertEqual(self.store.history(draft["return_id"]), [draft])

    def test_payloads_reject_floats_and_preserve_exact_values_and_detachment(self):
        with self.assertRaises(ValueError):
            self.create(data={"amount": 0.1})
        with self.assertRaises(ValueError):
            self.create(data={"password": "not-persisted"})
        first = self.create(data={"amount": "9007199254740993.01", "missing": None})
        returned = self.store.get_return(first["return_id"])
        returned["data"]["amount"] = "0"
        returned["identity"]["primary_form"] = "1065"
        self.assertEqual(self.store.get_return(first["return_id"])["data"],
                         {"amount": "9007199254740993.01", "missing": None})

    def test_head_must_identify_latest_contiguous_revision(self):
        first = self.create()
        self.store.save_return(first["return_id"], {"amount": "200"}, expected_revision=1)
        self.store._db.execute("UPDATE return_heads SET revision=1")
        with self.assertRaises(self.api.InvalidStoreError):
            self.store._validate()

    def test_creation_provenance_tampering_is_detected(self):
        original = self.create()
        second = self.create(correction_of={
            "return_id": original["return_id"], "revision": 1, "reason": "Original reason"})
        trigger = self.api._SCHEMA["return_instances_no_update"]
        self.store._db.execute("DROP TRIGGER return_instances_no_update")
        self.store._db.execute("UPDATE return_instances SET correction_reason=? WHERE return_id=?",
                               ("Altered reason", second["return_id"]))
        self.store._db.execute(trigger)
        with self.assertRaises(self.api.InvalidStoreError):
            self.store._validate()

    def test_list_filters_year_and_closed_connection_rejects_operations(self):
        self.create()
        self.create(full_identity(tax_year=2023, period_start="2023-01-01",
                                  period_end="2023-12-31"))
        self.assertEqual(len(self.store.list_returns()), 2)
        self.assertEqual([s["identity"]["tax_year"] for s in self.store.list_returns(tax_year=2023)],
                         [2023])
        self.store.close()
        with self.assertRaises(self.api.StorageError):
            self.store.list_returns()


class ReturnFileTests(unittest.TestCase):
    def setUp(self):
        try:
            self.api = importlib.import_module("taxora.return_store")
        except ModuleNotFoundError as error:
            if error.name != "taxora.return_store":
                raise
            self.fail("Independent return storage implementation is missing.")

    def test_real_file_roundtrip_backup_and_stale_second_connection(self):
        with tempfile.TemporaryDirectory(prefix="return-v2-") as folder:
            path = Path(folder)/"client.taxora"
            backup = Path(folder)/"backup.taxora"
            with self.api.ReturnStore.create(
                    path, client_number="SYN-200", client_code="SYN",
                    display_name="Synthetic disk entity", entity_type="business",
                    synthetic=True) as first:
                original = first.create_return(full_identity(), {"amount": "100.10"},
                                               provenance={"source": "synthetic-file"})
                with self.api.ReturnStore(path) as second:
                    changed = first.save_return(original["return_id"], {"amount": "200.20"},
                                                expected_revision=1)
                    with self.assertRaises(self.api.ReturnVersionConflict):
                        second.save_return(original["return_id"], {"amount": "LOST"},
                                           expected_revision=1)
                    first.backup(backup)
                    with self.assertRaises(FileExistsError):
                        first.backup(backup)
                    self.assertEqual(second.get_return(original["return_id"]), changed)
            with self.api.ReturnStore(path) as reopened, self.api.ReturnStore(backup) as copied:
                self.assertEqual(reopened.get_return(original["return_id"]), changed)
                self.assertEqual(copied.history(original["return_id"]), [original, changed])
                self.assertEqual(reopened.client["client_id"], copied.client["client_id"])
                self.assertTrue(reopened.client["synthetic"])
            with self.assertRaises(FileExistsError):
                self.api.ReturnStore.create(path, client_number="BAD", client_code="BAD",
                                            display_name="Bad", entity_type="business")
            with self.assertRaises(ValueError):
                self.api.ReturnStore.create(Path(folder)/"real.taxora",
                                            client_number="BAD", client_code="BAD",
                                            display_name="Bad", entity_type="business", synthetic=False)
            self.assertFalse((Path(folder)/"real.taxora").exists())


if __name__ == "__main__":
    unittest.main()
