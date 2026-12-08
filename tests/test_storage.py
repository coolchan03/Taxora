"""Behavioral storage tests using synthetic data and real SQLite files."""
from __future__ import annotations

from contextlib import closing
from concurrent.futures import ThreadPoolExecutor, wait as wait_for_workers
import hashlib
import importlib
import json
import queue
import time
import traceback
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from uuid import UUID

try:
    storage = importlib.import_module("taxora.storage")
except ModuleNotFoundError:
    storage = None


class ClientStoreTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(storage, "The client storage backend is not implemented")
        root = Path(__file__).resolve().parents[1] / ".test-tmp" / "storage"
        root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="case-", dir=root)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "synthetic.taxora"
        self.store = self.create()
        self.addCleanup(self.store.close)

    def create(self, path=None, **overrides):
        args = dict(client_number="C000001", client_code="EXAMPLE",
                    display_name="Synthetic Example LLC", entity_type="1065",
                    synthetic=True)
        args.update(overrides)
        return storage.ClientStore.create(path or self.path, **args)

    def test_client_identity_survives_reopen_and_edit(self):
        original = self.store.client
        self.assertEqual(str(UUID(original["client_id"])), original["client_id"])
        self.assertEqual(original["client_number"], "C000001")
        self.assertTrue(original["synthetic"])
        self.assertEqual((original["preparer"], original["reviewer"]), ("", ""))
        self.store.update_client(client_code="RENAMED", display_name="Synthetic New LLC",
                                 preparer="Test Preparer", reviewer="Test Reviewer")
        self.store.close()
        with storage.ClientStore(self.path) as reopened:
            current = reopened.client
            self.assertEqual(current["client_id"], original["client_id"])
            self.assertEqual(current["client_number"], "C000001")
            self.assertEqual(current["client_code"], "RENAMED")
            self.assertEqual(current["preparer"], "Test Preparer")
            current["client_number"] = "MUTATED"
            self.assertEqual(reopened.client["client_number"], "C000001")

    def test_audit_history_survives_reopen_and_rejects_tampering(self):
        first = self.store.append_audit("alice", "update", "draft created")
        second = self.store.append_audit("bob", "review", "checked")
        self.assertEqual([row["sequence"] for row in self.store.audit_history()], [1, 2])
        self.assertEqual(second["previous_hash"], first["entry_hash"])
        self.store.close()
        with storage.ClientStore(self.path) as reopened:
            self.assertEqual(reopened.audit_history(), [first, second])
        with closing(sqlite3.connect(self.path)) as raw, raw:
            raw.execute("UPDATE audit_history SET detail='tampered' WHERE sequence=1")
        with self.assertRaises(storage.InvalidStoreError):
            storage.ClientStore(self.path)

    def test_identity_and_entity_type_cannot_be_changed(self):
        before = self.store.client
        for key in ("client_id", "client_number", "entity_type", "synthetic", "unknown"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.store.update_client(client_code="PARTIAL", **{key: "CHANGED"})
            self.assertEqual(self.store.client, before)

    def test_invalid_client_edits_are_atomic(self):
        before = self.store.client
        for changes in ({"display_name": ""}, {"client_code": None},
                        {"preparer": 5}, {"reviewer": "bad\0value"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.store.update_client(**changes)
        self.assertEqual(self.store.client, before)

    def test_creation_refuses_real_data_and_existing_files(self):
        real = self.path.with_name("real.taxora")
        for flag in (False, 1, "yes"):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                self.create(real, synthetic=flag)
            self.assertFalse(real.exists())
        before = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            self.create()
        self.assertEqual(self.path.read_bytes(), before)

    def test_path_extension_and_missing_database_are_rejected(self):
        invalid = self.path.with_suffix(".sqlite")
        with self.assertRaises(ValueError):
            self.create(invalid)
        with self.assertRaises(ValueError):
            storage.ClientStore(invalid)
        missing = self.path.with_name("missing.taxora")
        with self.assertRaises(FileNotFoundError):
            storage.ClientStore(missing)
        self.assertFalse(missing.exists())

    def test_blank_creation_fields_leave_no_file(self):
        for field in ("client_number", "client_code", "display_name", "entity_type"):
            path = self.path.with_name(field + ".taxora")
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.create(path, **{field: "   "})
            self.assertFalse(path.exists())

    def test_drafts_are_versioned_exact_and_deterministically_hashed(self):
        first = self.store.save_draft(2024, {"identity": {"name": "Example LLC"},
                                           "amount": "123.45"}, expected_revision=0)
        expected = hashlib.sha256(
            b'{"amount":"123.45","identity":{"name":"Example LLC"}}').hexdigest()
        self.assertEqual(first["digest"], expected)
        self.assertEqual(first["revision"], 1)
        self.assertTrue(first["saved_at"].endswith("Z"))
        second = self.store.save_draft(2024, {"amount": "999.01"}, expected_revision=1)
        self.store.save_draft(2010, {}, expected_revision=0)
        self.store.save_draft(2023, {}, expected_revision=0)
        self.assertEqual(self.store.list_years(), [2010, 2023, 2024])
        self.assertEqual(self.store.history(2024), [first, second])
        self.assertEqual(self.store.get_draft(2024), second)
        self.assertIsNone(self.store.get_draft(2025))
        self.assertEqual(self.store.history(2025), [])

    def test_reordered_json_keys_have_the_same_digest(self):
        left = self.store.save_draft(2024, {"z": {"b": 2, "a": 1}, "a": True},
                                     expected_revision=0)
        right = self.store.save_draft(2024, {"a": True, "z": {"a": 1, "b": 2}},
                                      expected_revision=1)
        self.assertEqual(left["digest"], right["digest"])

    def test_saved_and_returned_values_do_not_alias_caller_objects(self):
        data = {"items": [{"amount": "12.34"}]}
        snapshot = self.store.save_draft(2024, data, expected_revision=0)
        data["items"][0]["amount"] = "55"
        snapshot["data"]["items"].clear()
        fetched = self.store.get_draft(2024)
        self.assertEqual(fetched["data"], {"items": [{"amount": "12.34"}]})
        fetched["data"].clear()
        self.assertEqual(self.store.history(2024)[0]["data"],
                         {"items": [{"amount": "12.34"}]})

    def test_invalid_years_never_create_or_read_drafts(self):
        for year in (2009, 0, -1, True, False, 2024.0, "2024", None):
            with self.subTest(year=year):
                for operation in (lambda: self.store.save_draft(year, {}, expected_revision=0),
                                  lambda: self.store.get_draft(year),
                                  lambda: self.store.history(year)):
                    with self.assertRaises(ValueError):
                        operation()
        self.assertEqual(self.store.list_years(), [])

    def test_invalid_revisions_do_not_write(self):
        for revision in (-1, True, 0.0, "0", None):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                self.store.save_draft(2024, {}, expected_revision=revision)
        self.assertEqual(self.store.list_years(), [])

    def test_json_validation_preserves_previous_revision(self):
        first = self.store.save_draft(2024, {"amount": "1.00"}, expected_revision=0)
        cycle = {}
        cycle["cycle"] = cycle
        invalid = [[], {"amount": 1.25}, {"amount": float("nan")},
                   {"amount": float("inf")}, {"tuple": (1, 2)}, {"set": {1, 2}},
                   {1: "numeric key"}, {"value": object()}, cycle,
                   {"contact": {"password": "synthetic-secret"}}]
        for data in invalid:
            with self.subTest(kind=type(data).__name__), self.assertRaises(ValueError):
                self.store.save_draft(2024, data, expected_revision=1)
            self.assertEqual(self.store.get_draft(2024), first)
            self.assertEqual(len(self.store.history(2024)), 1)
        self.assertEqual(self.store.save_draft(
            2024, {"amount": "2.00"}, expected_revision=1)["revision"], 2)

    def test_competing_connections_reject_stale_saves(self):
        with storage.ClientStore(self.path) as competitor:
            first = self.store.save_draft(2024, {"winner": "first"}, expected_revision=0)
            with self.assertRaises(storage.VersionConflict) as caught:
                competitor.save_draft(2024, {"winner": "stale"}, expected_revision=0)
            self.assertEqual(caught.exception.actual_revision, 1)
            self.assertEqual(caught.exception.expected_revision, 0)
            self.assertEqual(competitor.get_draft(2024), first)
            second = competitor.save_draft(2024, {"winner": "second"}, expected_revision=1)
            with self.assertRaises(storage.VersionConflict):
                self.store.save_draft(2024, {}, expected_revision=1)
            self.assertEqual(self.store.history(2024), [first, second])

    def test_simultaneous_writers_do_not_lose_updates(self):
        evidence = {"events": [], "readiness": [], "initial_attempts": [],
                    "resolved_outcomes": [], "conflict_path": None}
        self.concurrency_evidence = evidence
        started = time.monotonic()
        event_lock = threading.Lock()
        readiness = queue.Queue()
        start_writes = threading.Event()
        permit_writes = threading.Event()
        expected_revision = 1

        def event(label, phase, **details):
            record = {"worker": label, "phase": phase,
                      "elapsed_seconds": round(time.monotonic() - started, 6),
                      **details}
            with event_lock:
                evidence["events"].append(record)

        def progress(stage):
            with event_lock:
                observed = list(evidence["events"])
            print("CONCURRENCY_PROGRESS", json.dumps(
                {"stage": stage, "events": observed}, sort_keys=True), flush=True)

        def describe(outcome):
            result = {key: value for key, value in outcome.items() if key != "exception"}
            exc = outcome.get("exception")
            if exc is not None:
                result["exception_type"] = type(exc).__name__
                result["exception_repr"] = repr(exc)
                result["traceback"] = "".join(traceback.format_exception(
                    type(exc), exc, exc.__traceback__))
                result["sqlite_errorcode"] = getattr(exc, "sqlite_errorcode", None)
                result["sqlite_errorname"] = getattr(exc, "sqlite_errorname", None)
                if isinstance(exc, storage.VersionConflict):
                    result["expected_revision"] = exc.expected_revision
                    result["actual_revision"] = exc.actual_revision
            return result

        def write(label):
            phase = "open"
            announced = False
            payload = {"winner": label}
            event(label, phase)
            try:
                with storage.ClientStore(self.path) as contender:
                    phase = "ready"
                    event(label, phase)
                    readiness.put((label, True))
                    announced = True
                    start_writes.wait()
                    if not permit_writes.is_set():
                        outcome = {"status": "not_attempted", "worker": label,
                                   "phase": "coordinator", "payload": payload}
                    else:
                        phase = "save"
                        event(label, phase)
                        try:
                            result = contender.save_draft(
                                2024, payload, expected_revision=expected_revision)
                        except storage.VersionConflict as exc:
                            outcome = {"status": "conflict", "worker": label,
                                       "phase": phase, "payload": payload,
                                       "exception": exc}
                        except sqlite3.OperationalError as exc:
                            code = getattr(exc, "sqlite_errorcode", None)
                            if type(code) is not int or (code & 0xFF) not in (
                                    sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                                raise
                            outcome = {"status": "busy", "worker": label,
                                       "phase": phase, "payload": payload,
                                       "exception": exc}
                        else:
                            outcome = {"status": "saved", "worker": label,
                                       "phase": phase, "payload": payload,
                                       "snapshot": result}
                        event(label, "save_returned", status=outcome["status"])
                    phase = "close"
                event(label, "closed")
                return outcome
            except BaseException as exc:
                event(label, "error", failed_phase=phase, error_type=type(exc).__name__)
                return {"status": "error", "worker": label, "phase": phase,
                        "payload": payload, "exception": exc}
            finally:
                if not announced:
                    readiness.put((label, False))
                event(label, "worker_finished")

        print("CONCURRENCY_STAGE seeding initial revision", flush=True)
        initial = self.store.save_draft(
            2024, {"winner": "initial"}, expected_revision=0)
        evidence["initial_snapshot"] = initial
        futures = []
        # The context waits for every submitted worker, including exception paths.
        # Assertions below cannot run before those workers close their connections.
        with ThreadPoolExecutor(max_workers=2, thread_name_prefix="Taxora contender") as pool:
            try:
                for label in ("A", "B"):
                    futures.append(pool.submit(write, label))
                while len(evidence["readiness"]) < len(futures):
                    try:
                        label, ready = readiness.get(timeout=30)
                    except queue.Empty:
                        progress("waiting_for_readiness")
                        if (all(future.done() for future in futures)
                                and readiness.empty()):
                            raise AssertionError("A completed worker did not report readiness.")
                    else:
                        evidence["readiness"].append({"worker": label, "ready": ready})
                if (len(evidence["readiness"]) == 2
                        and all(item["ready"] for item in evidence["readiness"])):
                    permit_writes.set()
            finally:
                # Release any ready worker even if its peer or the coordinator failed.
                start_writes.set()
            pending = set(futures)
            while pending:
                _, pending = wait_for_workers(pending, timeout=30)
                if pending:
                    progress("waiting_for_writes_and_close")
        outcomes = [future.result() for future in futures]
        evidence["initial_attempts"] = [describe(item) for item in outcomes]
        progress("all_worker_connections_closed")
        details = json.dumps(evidence, sort_keys=True)
        self.assertEqual(sorted(item["worker"] for item in evidence["readiness"]),
                         ["A", "B"], details)
        self.assertTrue(all(item["ready"] for item in evidence["readiness"]), details)
        self.assertEqual(len(outcomes), 2, details)
        saved = [item for item in outcomes if item["status"] == "saved"]
        self.assertEqual(len(saved), 1, details)
        winner = saved[0]
        other = next(item for item in outcomes if item is not winner)
        if other["status"] == "busy":
            # This is a deliberate stale retry after the winning commit and close.
            # A busy exception alone never counts as a successful conflict assertion.
            with self.assertRaises(storage.VersionConflict, msg=details) as caught:
                self.store.save_draft(
                    2024, other["payload"], expected_revision=expected_revision)
            rejected = {"status": "conflict", "worker": other["worker"],
                        "phase": "stale_retry_after_winner_closed",
                        "payload": other["payload"], "exception": caught.exception}
            evidence["conflict_path"] = "retried_after_busy"
        else:
            self.assertEqual(other["status"], "conflict", details)
            rejected = other
            evidence["conflict_path"] = "direct"
        conflict = rejected["exception"]
        self.assertIsInstance(conflict, storage.VersionConflict)
        self.assertEqual(conflict.expected_revision, expected_revision)
        self.assertEqual(conflict.actual_revision, 2)
        self.assertEqual(conflict.tax_year, 2024)
        evidence["resolved_outcomes"] = [describe(winner), describe(rejected)]
        self.assertEqual(sorted(item["status"] for item in evidence["resolved_outcomes"]),
                         ["conflict", "saved"])
        current = self.store.get_draft(2024)
        history = self.store.history(2024)
        evidence["persisted_snapshot"] = current
        evidence["history"] = history
        self.assertEqual(winner["snapshot"]["revision"], 2)
        self.assertEqual(current, winner["snapshot"])
        self.assertEqual(current["data"]["winner"], winner["worker"])
        self.assertEqual([item["revision"] for item in history], [1, 2])
        self.assertEqual(history, [initial, winner["snapshot"]])
        print("CONCURRENCY_VERIFIED", json.dumps(evidence, sort_keys=True), flush=True)

    def test_history_failure_rolls_back_the_current_draft(self):
        first = self.store.save_draft(2024, {"amount": "1.00"}, expected_revision=0)
        with closing(sqlite3.connect(self.path)) as raw, raw:
            raw.execute("CREATE TRIGGER fail_history BEFORE INSERT ON draft_history "
                        "BEGIN SELECT RAISE(ABORT, 'simulated history failure'); END")
        try:
            with self.assertRaises((sqlite3.DatabaseError, storage.StorageError)):
                self.store.save_draft(2024, {"amount": "2.00"}, expected_revision=1)
        finally:
            with closing(sqlite3.connect(self.path)) as raw, raw:
                raw.execute("DROP TRIGGER fail_history")
        self.assertEqual(self.store.get_draft(2024), first)
        self.assertEqual(self.store.history(2024), [first])
        self.store.close()
        with storage.ClientStore(self.path) as reopened:
            self.assertEqual(reopened.get_draft(2024), first)

    def test_abrupt_process_exit_recovers_uncommitted_changes(self):
        first = self.store.save_draft(2024, {"amount": "10.00"}, expected_revision=0)
        self.store.close()
        code = (
            "import os,sqlite3,sys;"
            "db=sqlite3.connect(sys.argv[1]);"
            "db.execute('PRAGMA cache_size=1');"
            "db.execute('BEGIN IMMEDIATE');"
            "db.execute('UPDATE drafts SET data_json=? WHERE tax_year=2024',"
            " ('x'*500000,));"
            "os._exit(17)"
        )
        result = subprocess.run([sys.executable, "-B", "-c", code, str(self.path)],
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 17, result.stderr.decode(errors="replace"))
        with storage.ClientStore(self.path) as reopened:
            self.assertEqual(reopened.get_draft(2024), first)
            self.assertEqual(reopened.history(2024), [first])
        self.assertFalse(self.path.with_name(self.path.name + "-journal").exists())

    def test_malformed_or_unsupported_databases_are_not_rewritten(self):
        self.store.close()
        for statement in ("PRAGMA application_id=123", "PRAGMA user_version=99",
                          "DROP TABLE draft_history"):
            with self.subTest(statement=statement):
                candidate = self.path.with_name("invalid.taxora")
                candidate.write_bytes(self.path.read_bytes())
                with closing(sqlite3.connect(candidate)) as raw, raw:
                    raw.execute(statement)
                before = candidate.read_bytes()
                with self.assertRaises(storage.InvalidStoreError):
                    storage.ClientStore(candidate)
                self.assertEqual(candidate.read_bytes(), before)
                candidate.unlink()
        textfile = self.path.with_name("text.taxora")
        textfile.write_text("This is not a database", encoding="utf-8")
        with self.assertRaises(storage.InvalidStoreError):
            storage.ClientStore(textfile)

    def test_version_one_store_gets_additive_audit_migration(self):
        self.store.close()
        with closing(sqlite3.connect(self.path)) as raw, raw:
            raw.execute("DROP TABLE audit_history")
            raw.execute("PRAGMA user_version=1")
        with storage.ClientStore(self.path) as migrated:
            self.assertEqual(migrated.audit_history(), [])
            migrated.append_audit("alice", "migrate", "audit table added")
            self.assertEqual(len(migrated.audit_history()), 1)

    def test_tampered_snapshot_or_missing_history_is_rejected(self):
        self.store.save_draft(2024, {"amount": "1.00"}, expected_revision=0)
        self.store.close()
        with closing(sqlite3.connect(self.path)) as raw, raw:
            raw.execute("UPDATE drafts SET data_json='{}'")
        with self.assertRaises(storage.InvalidStoreError):
            storage.ClientStore(self.path)

    def test_backup_is_consistent_self_contained_and_never_overwrites(self):
        first = self.store.save_draft(2024, {"amount": "1.00"}, expected_revision=0)
        destination = self.path.with_name("backup.taxora")
        raw = sqlite3.connect(self.path)
        try:
            raw.execute("BEGIN IMMEDIATE")
            raw.execute("UPDATE drafts SET data_json='{}'")
            result = self.store.backup(destination)
        finally:
            raw.rollback()
            raw.close()
        self.assertEqual(result, destination)
        self.store.save_draft(2024, {"amount": "2.00"}, expected_revision=1)
        with storage.ClientStore(destination) as backup:
            self.assertEqual(backup.client["client_id"], self.store.client["client_id"])
            self.assertEqual(backup.get_draft(2024), first)
            self.assertEqual(backup.history(2024), [first])
        before = destination.read_bytes()
        with self.assertRaises(FileExistsError):
            self.store.backup(destination)
        with self.assertRaises(FileExistsError):
            self.store.backup(self.path)
        with self.assertRaises(ValueError):
            self.store.backup(destination.with_suffix(".db"))
        self.assertEqual(destination.read_bytes(), before)
        self.assertFalse(destination.with_name(destination.name + "-wal").exists())
        self.assertFalse(destination.with_name(destination.name + "-journal").exists())

    def test_backward_identity_transfer_preserves_existing_inputs(self):
        source = {
            "identity": {"name": "Synthetic 2024 Name", "entity_type": "1065",
                         "ssn": "000-00-0000", "ein": "00-0000000",
                         "date_of_birth": "1990-01-01", "income": "999999",
                         "address": {"line1": "100 Example Way", "city": "New City",
                                     "country": "US", "basis": "888888"},
                         "contact": {"email": "example@example.invalid"}},
            "income": {"sales": "123456789.00"}, "expenses": {"rent": "98765"},
            "carryforwards": ["999"], "basis": "888", "elections": ["POISON"],
            "dependents": ["POISON"], "assets": [{"cost": "999"}],
        }
        self.store.save_draft(2024, source, expected_revision=0)
        target = {"identity": {"name": "Confirmed 2023 Name",
                               "address": {"city": "Old City"}},
                  "income": {"sales": "10.00"}, "expenses": {"rent": "2.00"},
                  "carryforwards": ["3.00"], "basis": "4.00", "elections": [],
                  "dependents": [], "assets": []}
        self.store.save_draft(2023, target, expected_revision=0)
        result = self.store.transfer_identity(2024, 2023, expected_revision=1)
        identity = result["data"]["identity"]
        self.assertEqual(identity["name"], "Confirmed 2023 Name")
        self.assertEqual(identity["address"], {"city": "Old City",
                         "line1": "100 Example Way", "country": "US"})
        self.assertEqual(identity["contact"], {"email": "example@example.invalid"})
        for key in ("ssn", "ein", "date_of_birth", "income"):
            self.assertNotIn(key, identity)
        for key in ("income", "expenses", "carryforwards", "basis", "elections",
                    "dependents", "assets"):
            self.assertEqual(result["data"][key], target[key])
        transfer = result["data"]["_transfer_history"][-1]
        self.assertEqual(transfer["source_year"], 2024)
        self.assertEqual(transfer["target_year"], 2023)
        self.assertTrue(transfer["requires_confirmation"])
        self.assertIn("identity.name", transfer["conflicting_fields"])
        self.assertEqual(self.store.get_draft(2024)["data"], source)

    def test_forward_transfer_to_new_year_copies_only_safe_identity(self):
        self.store.save_draft(2023, {
            "identity": {"name": "Synthetic LLC", "ssn": "000-00-0000",
                         "dependents": ["POISON"], "address": {"city": "Test City"}},
            "amount": "123", "carryforwards": ["456"], "assets": ["POISON"]
        }, expected_revision=0)
        result = self.store.transfer_identity(2023, 2024)
        self.assertEqual(result["revision"], 1)
        self.assertEqual(result["data"]["identity"],
                         {"name": "Synthetic LLC", "address": {"city": "Test City"}})
        self.assertEqual(set(result["data"]), {"identity", "_transfer_history"})
        self.assertEqual(result["data"]["_transfer_history"][0]["source_revision"], 1)

    def test_transfer_errors_leave_target_and_history_unchanged(self):
        self.store.save_draft(2024, {"identity": {"name": "Source"}}, expected_revision=0)
        target = self.store.save_draft(2023, {"amount": "9.00"}, expected_revision=0)
        with self.assertRaises(storage.VersionConflict):
            self.store.transfer_identity(2024, 2023, expected_revision=0)
        with self.assertRaises(ValueError):
            self.store.transfer_identity(2025, 2023, expected_revision=1)
        with self.assertRaises(ValueError):
            self.store.transfer_identity(2024, 2024, expected_revision=1)
        with self.assertRaises(ValueError):
            self.store.transfer_identity(2009, 2023, expected_revision=1)
        self.assertEqual(self.store.get_draft(2023), target)
        self.assertEqual(self.store.history(2023), [target])

    def test_temporary_lock_is_not_reported_as_corruption(self):
        client_id = self.store.client["client_id"]
        with closing(sqlite3.connect(self.path)) as locked:
            locked.execute("BEGIN EXCLUSIVE")
            try:
                with self.assertRaises(Exception) as caught:
                    with storage.ClientStore(self.path):
                        pass
            finally:
                locked.rollback()
        self.assertIsInstance(caught.exception, sqlite3.OperationalError)
        self.assertEqual(caught.exception.sqlite_errorcode & 0xFF, sqlite3.SQLITE_BUSY)
        with storage.ClientStore(self.path) as reopened:
            self.assertEqual(reopened.client["client_id"], client_id)

    def test_closed_store_rejects_further_operations(self):
        self.store.close()
        self.store.close()
        with self.assertRaises(storage.StorageError):
            self.store.list_years()


if __name__ == "__main__":
    unittest.main()
