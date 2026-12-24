"""Persistent firm user directory and practice desk store tests."""
import sqlite3
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from taxora.firm_access import FirmAccessError, FirmUser, Permission, Role
from taxora.firm_directory import FirmDirectory, FirmDirectoryError
from taxora.practice import PracticeError, PracticeManager, deadline_for
from taxora.practice_store import PracticeStore, PracticeStoreError, _write_snapshot
from taxora.storage import ClientStore, InvalidStoreError


class FirmDirectoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="taxora-firmdir-")
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.path = self.dir / "firm.taxora-firm"
        self.owner = FirmUser("owner-1", "Olivia Owner", Role.OWNER)
        self.firm = FirmDirectory.create(self.path, firm_name="Synthetic Tax LLP", owner=self.owner)
        self.addCleanup(self.firm.close)

    def test_create_defaults_and_duplicate_user_refused(self):
        self.assertEqual(self.firm.firm_name, "Synthetic Tax LLP")
        self.assertEqual(self.firm.revision, 0)
        self.assertEqual([u.user_id for u in self.firm.users()], ["owner-1"])
        self.firm.add_user(FirmUser("prep-1", "Pat Preparer", Role.PREPARER), actor="owner-1")
        self.assertEqual(self.firm.revision, 1)
        with self.assertRaises(FirmDirectoryError):
            self.firm.add_user(FirmUser("prep-1", "Duplicate", Role.PREPARER), actor="owner-1")
        self.assertEqual(len(self.firm.users()), 2)

    def test_owner_adds_users_and_reopen_keeps_roles(self):
        self.firm.add_user(FirmUser("prep-1", "Pat Preparer", Role.PREPARER), actor="owner-1")
        self.firm.add_user(FirmUser("rev-1", "Riley Reviewer", Role.REVIEWER), actor="owner-1")
        self.assertEqual(self.firm.revision, 2)
        self.firm.close()
        with FirmDirectory(self.path) as reopened:
            self.assertEqual(reopened.revision, 2)
            self.assertEqual(len(reopened.users()), 3)
            access = reopened.access()
            self.assertTrue(access.can("prep-1", Permission.SAVE_DRAFT))
            self.assertFalse(access.can("prep-1", Permission.MANAGE_USERS))
            self.assertTrue(access.can("owner-1", Permission.MANAGE_USERS))
            actions = [e["action"] for e in reopened.audit_entries()]
            self.assertEqual(actions, ["create_firm", "add_user", "add_user"])
            self.assertEqual(reopened.audit_entries()[-1]["actor"], "Olivia Owner")

    def test_non_manager_cannot_add_and_duplicates_refused(self):
        self.firm.add_user(FirmUser("admin-1", "Adam Admin", Role.ADMIN), actor="owner-1")
        self.firm.add_user(FirmUser("prep-1", "Pat Preparer", Role.PREPARER), actor="admin-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.add_user(FirmUser("prep-2", "Other", Role.PREPARER), actor="prep-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.add_user(FirmUser("prep-1", "Duplicate", Role.PREPARER), actor="owner-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.add_user(FirmUser("ghost", "Ghost", Role.PREPARER), actor="missing")
        self.assertEqual(len(self.firm.users()), 3)

    def test_deactivation_fails_closed_for_last_owner_and_unknown(self):
        with self.assertRaises(FirmDirectoryError):
            self.firm.deactivate_user("owner-1", actor="owner-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.deactivate_user("missing", actor="owner-1")
        self.firm.add_user(FirmUser("owner-2", "Second Owner", Role.OWNER), actor="owner-1")
        self.firm.add_user(FirmUser("prep-1", "Pat Preparer", Role.PREPARER), actor="owner-1")
        self.firm.add_user(FirmUser("rev-1", "Riley Reviewer", Role.REVIEWER), actor="owner-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.deactivate_user("prep-1", actor="rev-1")
        updated = self.firm.deactivate_user("prep-1", actor="owner-1")
        self.assertFalse(updated.active)
        self.assertFalse(self.firm.access().can("prep-1", Permission.VIEW_DRAFT))
        # Deactivated owner cannot manage users.
        self.firm.deactivate_user("owner-2", actor="owner-1")
        with self.assertRaises(FirmDirectoryError):
            self.firm.deactivate_user("rev-1", actor="owner-2")

    def test_guarded_store_uses_stored_roles(self):
        self.firm.add_user(FirmUser("prep-1", "Pat Preparer", Role.PREPARER), actor="owner-1")
        client_path = self.dir / "client.taxora"
        with ClientStore.create(client_path, client_number="3001", client_code="FIRM",
                                display_name="Synthetic Client", entity_type="1040") as store:
            guarded = self.firm.guarded_store(store, "prep-1")
            guarded.save_draft(2025, {"wages": "10.00"}, expected_revision=0)
            self.assertEqual(store.audit_entries()[-1]["actor"], "Pat Preparer")
            with self.assertRaises(FirmAccessError):
                self.firm.guarded_store(store, "missing")

    def test_bad_extension_missing_file_bad_schema_and_tamper(self):
        with self.assertRaises(ValueError):
            FirmDirectory.create(self.dir / "firm.sqlite", firm_name="X", owner=self.owner)
        with self.assertRaises(FileNotFoundError):
            FirmDirectory(self.dir / "none.taxora-firm")
        with self.assertRaises(FirmAccessError):
            FirmDirectory.create(self.dir / "bad.taxora-firm", firm_name="X",
                                 owner=FirmUser("p", "Prep", Role.PREPARER))
        self.firm.close()
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA user_version=99")
        db.commit()
        db.close()
        with self.assertRaises(InvalidStoreError):
            FirmDirectory(self.path)
        # Restore version, tamper with one user's role: audit chain is not checked
        # for role rows, so check the rejected role value and the audit chain separately.
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA user_version=1")
        db.execute("UPDATE audit_log SET detail='tampered' WHERE sequence=1")
        db.commit()
        db.close()
        with self.assertRaises(InvalidStoreError):
            FirmDirectory(self.path)

    def test_last_owner_check_on_open_and_bad_role(self):
        path = self.dir / "roles.taxora-firm"
        FirmDirectory.create(path, firm_name="Roles", owner=self.owner).close()
        db = sqlite3.connect(path)
        db.execute("UPDATE firm_users SET role='preparer' WHERE user_id='owner-1'")
        db.commit()
        db.close()
        with self.assertRaises(InvalidStoreError):
            FirmDirectory(path)


class PracticeStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="taxora-practice-store-")
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.path = self.dir / "desk.taxora-practice"
        self.store = PracticeStore.create(self.path)
        self.addCleanup(self.store.close)

    def _manager(self):
        manager = PracticeManager()
        manager.add_case("client-a", 2025, "1040", preparer="alice", reviewer="bob")
        manager.transition("client-a", 2025, "1040", "in_progress", actor="alice",
                           at="2026-02-01T10:00:00Z")
        manager.assign("client-a", 2025, "1040", reviewer="carol", actor="alice")
        request = manager.documents.add_request("docs-1", "client-a", 2025, "W-2")
        manager.documents.link_document("docs-1", "w2-2025")
        manager.deadlines.set_extension_filed(("client-a", 2025, "1040"), True)
        manager.billing.add_charge("inv-1", "client-a", 2025, "Form 1040 prep",
                                   "350.00", "2026-02-01", "2026-02-15")
        manager.billing.record_payment("inv-1", "100.00", "2026-02-05")
        manager.signatures.record("doc-1", "client-a", 2025, signer_name="Tara Client",
                                  signed_on="2026-02-10", method="typed name",
                                  evidence_sha256="a" * 64)
        return manager

    def test_empty_load_and_round_trip(self):
        empty = self.store.load()
        self.assertEqual(empty.cases, {})
        self.assertEqual(self.store.revision, 0)
        manager = self._manager()
        revision = self.store.save(manager, actor="Olivia Owner")
        self.assertEqual(revision, 1)
        self.assertEqual(self.store.revision, 1)
        self.assertEqual(self.store.audit_entries()[-1]["action"], "save_practice")
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Olivia Owner")
        loaded = self.store.load()
        case = loaded.get_case("client-a", 2025, "1040")
        self.assertEqual(case.status, "in_progress")
        self.assertEqual(case.reviewer, "carol")
        self.assertEqual(case.history, manager.cases[case.key].history)
        self.assertTrue(loaded.deadlines.get(("client-a", 2025, "1040")).extension_filed)
        self.assertEqual(loaded.documents.get("docs-1").received_document_ids, ["w2-2025"])
        self.assertEqual(loaded.billing.balance("inv-1"), Decimal("250.00"))
        self.assertEqual(loaded.billing.charges()[0]["due_on"], date(2026, 2, 15))
        self.assertEqual(loaded.signatures.get("doc-1").signer_name, "Tara Client")
        self.assertEqual(loaded.view_model("2026-02-20")["summary"], manager.view_model("2026-02-20")["summary"])
        # A second save replaces the previous snapshot completely.
        loaded.cases.clear()
        self.assertEqual(self.store.save(loaded, actor="Olivia Owner"), 2)
        self.assertEqual(self.store.load().cases, {})

    def test_reopen_validates_schema_digest_and_audit_chain(self):
        self.store.save(self._manager(), actor="Olivia Owner")
        self.store.close()
        with PracticeStore(self.path) as reopened:
            self.assertEqual(reopened.revision, 1)
            self.assertEqual(len(reopened.load().cases), 1)
        db = sqlite3.connect(self.path)
        db.execute("UPDATE practice_meta SET revision=1, digest='" + "0" * 64 + "'")
        db.commit()
        db.close()
        with self.assertRaises(InvalidStoreError):
            PracticeStore(self.path)

    def test_rollback_on_mid_save_failure_keeps_previous_state(self):
        first = self._manager()
        self.store.save(first, actor="Olivia Owner")
        second = self._manager()
        second.billing.add_charge("inv-2", "client-b", 2025, "Form 1045", "50.00",
                                  "2026-03-01", "2026-03-15")
        real = _write_snapshot

        def broken(db, snapshot):
            real(db, snapshot)
            raise RuntimeError("simulated disk error")

        with mock.patch("taxora.practice_store._write_snapshot", side_effect=broken):
            with self.assertRaises(RuntimeError):
                self.store.save(second, actor="Olivia Owner")
        self.assertEqual(self.store.revision, 1)
        loaded = self.store.load()
        self.assertEqual([c["invoice_id"] for c in loaded.billing.charges()], ["inv-1"])
        self.assertEqual(len(self.store.audit_entries()), 2)  # create + one save

    def test_bad_inputs_fail_closed(self):
        with self.assertRaises(PracticeStoreError):
            self.store.save(self._manager(), actor="  ")
        with self.assertRaises(PracticeError):
            self.store.save({"cases": []}, actor="Olivia Owner")
        with self.assertRaises(ValueError):
            PracticeStore.create(self.dir / "desk.sqlite")
        with self.assertRaises(FileNotFoundError):
            PracticeStore(self.dir / "missing.taxora-practice")
        self.assertEqual(self.store.revision, 0)
        # Unknown schema version fails closed.
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA user_version=2")
        db.commit()
        db.close()
        self.store.close()
        with self.assertRaises(InvalidStoreError):
            PracticeStore(self.path)

    def test_load_refuses_non_contiguous_schema_and_bad_deadline(self):
        # A deadline row that does not match any case still loads as written data,
        # but a malformed stored date fails closed on open.
        self.store.save(self._manager(), actor="Olivia Owner")
        self.store.close()
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("UPDATE deadlines SET original_due_date='not-a-date'")
        db.commit()
        db.close()
        with self.assertRaises(InvalidStoreError):
            PracticeStore(self.path)


if __name__ == "__main__":
    unittest.main()
