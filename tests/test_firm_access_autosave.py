"""Firm roles, guarded store operations and the headless autosave coordinator."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from taxora.autosave import AutosaveCoordinator, AutosaveError
from taxora.firm_access import (
    AccessDenied, FirmAccess, FirmAccessError, FirmUser, GuardedStore, Permission, Role,
)
from taxora.storage import ClientStore, VersionConflict

KEY = b"k" * 32


def make_store(path):
    return ClientStore.create(
        Path(path), client_number="2001", client_code="FIRM",
        display_name="Synthetic Firm Client", entity_type="1065", synthetic=True,
    )


def make_firm():
    return FirmAccess([
        FirmUser("owner-1", "Olivia Owner", Role.OWNER),
        FirmUser("admin-1", "Adam Admin", Role.ADMIN),
        FirmUser("prep-1", "Pat Preparer", Role.PREPARER),
        FirmUser("rev-1", "Riley Reviewer", Role.REVIEWER),
    ])


class FirmAccessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="taxora-firm-")
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.path = self.dir / "client.taxora"
        self.store = make_store(self.path)
        self.addCleanup(self.store.close)
        self.firm = make_firm()

    def test_role_permission_matrix_and_deactivation(self):
        self.assertTrue(self.firm.can("owner-1", Permission.DELETE_CLIENT))
        self.assertTrue(self.firm.can("admin-1", Permission.MANAGE_USERS))
        self.assertFalse(self.firm.can("admin-1", Permission.DELETE_CLIENT))
        self.assertTrue(self.firm.can("prep-1", Permission.SAVE_DRAFT))
        self.assertFalse(self.firm.can("prep-1", Permission.RESTORE_REVISION))
        self.assertFalse(self.firm.can("rev-1", Permission.SAVE_DRAFT))
        self.assertTrue(self.firm.can("rev-1", Permission.REVIEW_RETURN))
        self.assertTrue(self.firm.can("rev-1", Permission.RECORD_AUDIT))
        with self.assertRaises(AccessDenied):
            self.firm.require("rev-1", Permission.AUTOSAVE_DRAFT)
        with self.assertRaises(FirmAccessError):
            self.firm.require("missing", Permission.VIEW_DRAFT)
        self.firm.deactivate_user("prep-1")
        self.assertFalse(self.firm.can("prep-1", Permission.SAVE_DRAFT))
        with self.assertRaises(AccessDenied):
            GuardedStore(self.store, self.firm, "prep-1")
        with self.assertRaises((FirmAccessError, ValueError)):
            FirmUser("x", "Name", "not-a-role")
        with self.assertRaises(FirmAccessError):
            self.firm.add_user(FirmUser("owner-1", "Duplicate", Role.OWNER))

    def test_preparer_writes_use_actor_and_reviewer_is_read_only(self):
        prep = GuardedStore(self.store, self.firm, "prep-1")
        saved = prep.save_draft(2025, {"wages": "100.00"}, expected_revision=0)
        self.assertEqual(saved["revision"], 1)
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Pat Preparer")
        self.assertEqual(self.store.audit_entries()[-1]["action"], "save_draft")
        auto = prep.autosave_draft(2025, {"wages": "200.00"}, expected_revision=1)
        self.assertEqual(auto["revision"], 2)
        self.assertEqual(self.store.audit_entries()[-1]["action"], "autosave_draft")
        updated = prep.update_client(reviewer="Riley Reviewer")
        self.assertEqual(updated["reviewer"], "Riley Reviewer")
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Pat Preparer")

        reviewer = GuardedStore(self.store, self.firm, "rev-1")
        self.assertEqual(reviewer.get_draft(2025)["data"], {"wages": "200.00"})
        self.assertEqual(len(reviewer.history(2025)), 2)
        self.assertTrue(reviewer.audit_entries())
        for action in (
            lambda: reviewer.save_draft(2025, {"wages": "1.00"}, expected_revision=2),
            lambda: reviewer.autosave_draft(2025, {"wages": "1.00"}, expected_revision=2),
            lambda: reviewer.restore_revision(2025, 1, expected_revision=2),
            lambda: reviewer.update_client(display_name="Nope"),
            lambda: reviewer.backup(self.dir / "rev-backup.taxora"),
            lambda: reviewer.encrypted_backup(self.dir / "rev.txbackup", KEY),
            lambda: reviewer.transfer_identity(2024, 2025, expected_revision=2),
        ):
            with self.assertRaises(AccessDenied):
                action()
        self.assertEqual(self.store.get_draft(2025)["revision"], 2)
        self.assertEqual(len(self.store.history(2025)), 2)
        self.assertFalse((self.dir / "rev-backup.taxora").exists())

    def test_preparer_cannot_restore_revision_or_restore_backup(self):
        owner = GuardedStore(self.store, self.firm, "owner-1")
        owner.save_draft(2025, {"value": 1}, expected_revision=0)
        owner.autosave_draft(2025, {"value": 2}, expected_revision=1)
        archive = self.dir / "full.txbackup"
        owner.encrypted_backup(archive, KEY)
        self.assertTrue(archive.is_file())
        self.assertEqual(self.store.audit_entries()[-1]["action"], "backup")
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Olivia Owner")

        prep = GuardedStore(self.store, self.firm, "prep-1")
        with self.assertRaises(AccessDenied):
            prep.restore_revision(2025, 1, expected_revision=2)
        with self.assertRaises(AccessDenied):
            prep.restore_encrypted_backup(archive, self.dir / "restored.taxora", KEY)
        self.assertFalse((self.dir / "restored.taxora").exists())
        self.assertEqual(self.store.get_draft(2025)["data"], {"value": 2})

        # A preparer may make a plain backup, which is audited with their name.
        plain = prep.backup(self.dir / "prep-backup.taxora")
        self.assertTrue(Path(plain).is_file())
        self.assertEqual(self.store.audit_entries()[-1]["action"], "backup")
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Pat Preparer")

        admin = GuardedStore(self.store, self.firm, "admin-1")
        restored = admin.restore_encrypted_backup(archive, self.dir / "restored.taxora", KEY)
        self.assertEqual(restored["format"], "taxora-backup")
        with ClientStore(self.dir / "restored.taxora") as reopened:
            self.assertEqual(reopened.audit_entries()[-1]["action"], "restore_backup")
            self.assertEqual(reopened.audit_entries()[-1]["actor"], "Adam Admin")
        restored_draft = admin.restore_revision(2025, 1, expected_revision=2)
        self.assertEqual((restored_draft["revision"], restored_draft["data"]), (3, {"value": 1}))
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Adam Admin")

    def test_unauthenticated_guarded_user_cannot_be_created(self):
        with self.assertRaises(FirmAccessError):
            GuardedStore(self.store, self.firm, "unknown-user")


class AutosaveCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="taxora-autosave-coord-")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "client.taxora"
        self.store = make_store(self.path)
        self.addCleanup(self.store.close)

    def test_edit_flush_acknowledges_and_clean_after_save(self):
        coordinator = AutosaveCoordinator(self.store, actor="Pat Preparer")
        self.assertEqual(coordinator.load(2025), {})
        self.assertEqual(coordinator.status(2025)["known_revision"], 0)
        coordinator.edit(2025, {"wages": "100.00"})
        self.assertTrue(coordinator.status(2025)["dirty"])
        self.assertEqual(coordinator.dirty_years(), [2025])
        result = coordinator.flush(2025)
        self.assertEqual((result["acknowledged_revision"], result["dirty"]), (1, False))
        self.assertEqual(self.store.get_draft(2025)["data"], {"wages": "100.00"})
        self.assertEqual(self.store.audit_entries()[-1]["actor"], "Pat Preparer")
        self.assertEqual(self.store.audit_entries()[-1]["action"], "autosave_draft")
        # Flushing a clean year acknowledges the existing revision without writing.
        again = coordinator.flush(2025)
        self.assertEqual((again["acknowledged_revision"], len(self.store.history(2025))), (1, 1))
        self.assertEqual(coordinator.dirty_years(), [])

    def test_edit_during_save_stays_dirty_after_acknowledgement(self):
        coordinator = AutosaveCoordinator(self.store)
        coordinator.load(2025)
        coordinator.edit(2025, {"value": "first"})
        original = self.store.autosave_draft

        def save_then_edit(tax_year, data, *, expected_revision, actor=None):
            saved = original(tax_year, data, expected_revision=expected_revision, actor=actor)
            coordinator.edit(tax_year, {"value": "later edit"})
            return saved

        with mock.patch.object(self.store, "autosave_draft", side_effect=save_then_edit):
            result = coordinator.flush(2025)
        self.assertEqual(result["acknowledged_revision"], 1)
        self.assertTrue(result["dirty"])
        self.assertEqual(result["known_revision"], 1)
        self.assertEqual(coordinator.data(2025), {"value": "later edit"})
        self.assertEqual(self.store.get_draft(2025)["data"], {"value": "first"})
        second = coordinator.flush(2025)
        self.assertEqual((second["acknowledged_revision"], second["dirty"]), (2, False))
        self.assertEqual(self.store.get_draft(2025)["data"], {"value": "later edit"})

    def test_conflict_is_refused_and_can_keep_or_discard_pending_edit(self):
        first = AutosaveCoordinator(self.store)
        second = AutosaveCoordinator(self.store)
        first.load(2025)
        second.load(2025)
        first.edit(2025, {"who": "first"})
        first.flush(2025)
        second.edit(2025, {"who": "second (stale)"})
        before_history = len(self.store.history(2025))
        before_audit = len(self.store.audit_entries())
        with self.assertRaises(VersionConflict) as caught:
            second.flush(2025)
        self.assertEqual((caught.exception.expected_revision, caught.exception.actual_revision), (0, 1))
        status = second.status(2025)
        self.assertTrue((status["dirty"], status["conflict"]))
        self.assertEqual(status["last_error"]["kind"], "version_conflict")
        self.assertEqual(self.store.get_draft(2025)["data"], {"who": "first"})
        self.assertEqual(len(self.store.history(2025)), before_history)
        self.assertEqual(len(self.store.audit_entries()), before_audit)

        second.resolve_conflict(2025, keep_mine=True)
        self.assertTrue(second.status(2025)["dirty"])
        self.assertFalse(second.status(2025)["conflict"])
        saved = second.flush(2025)
        self.assertEqual((saved["acknowledged_revision"], saved["dirty"]), (2, False))
        self.assertEqual(self.store.get_draft(2025)["data"], {"who": "second (stale)"})

        third = AutosaveCoordinator(self.store)
        third.load(2025)
        third.edit(2025, {"who": "third stale"})
        first.load(2025)  # reload revision 2 before editing
        first.edit(2025, {"who": "first again"})
        first.flush(2025)  # rev 3
        with self.assertRaises(VersionConflict):
            third.flush(2025)
        third.resolve_conflict(2025, keep_mine=False)
        self.assertEqual(third.data(2025), {"who": "first again"})
        self.assertFalse(third.status(2025)["dirty"])
        self.assertEqual(third.status(2025)["known_revision"], 3)

    def test_failed_save_keeps_edit_dirty_and_resolution_can_replace_data(self):
        coordinator = AutosaveCoordinator(self.store)
        coordinator.load(2025)
        coordinator.edit(2025, {"value": 1})
        with mock.patch.object(self.store, "autosave_draft", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                coordinator.flush(2025)
        status = coordinator.status(2025)
        self.assertTrue(status["dirty"])
        self.assertEqual(status["last_error"], {"kind": "RuntimeError", "message": "disk full"})
        # A non-conflict error can be resolved by explicitly replacing the pending data.
        coordinator.resolve_conflict(2025, data={"value": 2})
        result = coordinator.flush(2025)
        self.assertEqual((result["acknowledged_revision"], self.store.get_draft(2025)["data"]),
                         (1, {"value": 2}))
        with self.assertRaises(AutosaveError):
            coordinator.resolve_conflict(2025)
        with self.assertRaises(AutosaveError):
            coordinator.edit(2025, "not a dict")
        coordinator.edit(2025, {"value": 3})
        coordinator.discard(2025)
        self.assertEqual(coordinator.data(2025), {"value": 2})
        self.assertFalse(coordinator.status(2025)["dirty"])


if __name__ == "__main__":
    unittest.main()
