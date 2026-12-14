"""Immutability and retained-history regressions against real SQLite."""
import importlib
import json
import sqlite3
import unittest

from taxora import storage as v1
from test_return_identity import full_identity
from test_return_store import memory_store


class ReturnStoreGuardTests(unittest.TestCase):
    def setUp(self):
        self.api = importlib.import_module("taxora.return_store")
        self.store = memory_store(self.api)
        self.addCleanup(self.store.close)

    def create(self, identity=None):
        return self.store.create_return(
            full_identity() if identity is None else identity,
            {"amount": "100.10"}, provenance={"source": "synthetic-guard-test"})

    def replace(self, table, row):
        columns = tuple(row)
        self.store._db.execute(
            f"INSERT OR REPLACE INTO {table} ({','.join(columns)}) "
            f"VALUES ({','.join('?' for _ in columns)})",
            tuple(row[key] for key in columns))

    def test_existing_version_key_cannot_be_replaced_even_with_a_valid_new_digest(self):
        first = self.create()
        self.store._db.execute("PRAGMA recursive_triggers=OFF")
        instance = self.store._instance(first["return_id"])
        row = dict(self.store._db.execute("SELECT * FROM return_versions").fetchone())
        replacement_data = {"amount": "999.99"}
        row["data_json"] = v1._canonical(replacement_data)[0]
        row["digest"] = self.api._native_digest(
            instance, 1, first["identity"], replacement_data, row["saved_at"])
        with self.assertRaises(sqlite3.IntegrityError):
            self.replace("return_versions", row)
        self.assertEqual(self.store.get_return(first["return_id"]), first)
        self.assertEqual(self.store.history(first["return_id"]), [first])

    def test_existing_instance_key_cannot_be_replaced(self):
        first = self.create()
        self.store._db.execute("PRAGMA recursive_triggers=OFF")
        row = dict(self.store._db.execute("SELECT * FROM return_instances").fetchone())
        row["provenance_json"] = v1._canonical({"source": "replacement"})[0]
        row["instance_digest"] = self.api._instance_digest(row)
        with self.assertRaises(sqlite3.IntegrityError):
            self.replace("return_instances", row)
        self.assertEqual(self.store.get_return(first["return_id"]), first)
        self.assertEqual(self.store.history(first["return_id"]), [first])

    def rewrite_version(self, snapshot, identity):
        # Deliberately bypass only the normal UPDATE guard to construct malformed
        # history. A valid replacement digest isolates semantic validation.
        instance = self.store._instance(snapshot["return_id"])
        encoded = v1._canonical(identity)[0]
        digest = self.api._native_digest(
            instance, snapshot["revision"], identity, snapshot["data"], snapshot["saved_at"])
        self.store._db.execute("DROP TRIGGER return_versions_no_update")
        try:
            self.store._db.execute(
                "UPDATE return_versions SET identity_json=?,digest=? WHERE return_id=? AND revision=?",
                (encoded, digest, snapshot["return_id"], snapshot["revision"]))
        finally:
            self.store._db.execute(self.api._SCHEMA["return_versions_no_update"])

    def test_historical_confirmation_rule_is_checked_even_with_valid_digests(self):
        first = self.create()
        second = self.store.save_return(first["return_id"], {"amount": "200"}, expected_revision=1)
        identity = {**second["identity"], "primary_form": "1065"}
        self.rewrite_version(second, identity)
        with self.assertRaises(self.api.InvalidStoreError):
            self.store._validate()

    def test_broken_historical_anchor_is_rejected_when_current_head_is_valid(self):
        original = self.create()
        amended = self.create(full_identity(
            filing_kind="amended", confirmed=False,
            related_return_id=original["return_id"], related_revision=1))
        self.store.save_return(original["return_id"], {"amount": "200"}, expected_revision=1)
        current = self.store.save_return(amended["return_id"], amended["data"],
                                        expected_revision=1,
                                        identity={**amended["identity"], "related_revision": 2})
        self.rewrite_version(amended, {**amended["identity"], "related_revision": 999})
        self.assertEqual(self.store.get_return(amended["return_id"]), current)
        with self.assertRaises(self.api.InvalidStoreError):
            self.store._validate()


if __name__ == "__main__":
    unittest.main()
