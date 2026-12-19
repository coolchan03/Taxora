"""Autosave, historical revision restore and revision metadata tests."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from taxora import storage
from taxora.storage import ClientStore, VersionConflict


def make(path):
    return ClientStore.create(
        Path(path), client_number="1001", client_code="SYNTH",
        display_name="Synthetic Client", entity_type="1065", synthetic=True,
    )


class AutosaveRevisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="taxora-autosave-")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "client.taxora"
        self.store = make(self.path)
        self.addCleanup(self.store.close)

    def test_autosave_is_a_flagged_revision_and_keeps_history(self):
        self.store.save_draft(2025, {"a": 1}, expected_revision=0)
        saved = self.store.autosave_draft(2025, {"a": 2}, expected_revision=1)
        self.assertEqual((saved["revision"], saved["data"]), (2, {"a": 2}))
        meta = self.store.revision_history(2025)
        self.assertEqual([(r["revision"], r["action"]) for r in meta],
                         [(1, "save_draft"), (2, "autosave_draft")])
        self.assertEqual([r["digest"] for r in meta],
                         [h["digest"] for h in self.store.history(2025)])
        self.assertTrue(all(r["saved_at"].endswith("Z") and "data" not in r for r in meta))
        self.assertEqual(self.store.audit_entries()[-1]["action"], "autosave_draft")
        self.assertEqual([e["action"] for e in self.store.audit_entries()][-2:],
                         ["save_draft", "autosave_draft"])

    def test_stale_autosave_does_not_overwrite_a_newer_edit(self):
        self.store.save_draft(2025, {"value": "first"}, expected_revision=0)
        second = ClientStore(self.path)
        self.addCleanup(second.close)
        self.assertEqual(second.get_draft(2025)["revision"], 1)
        newer = self.store.autosave_draft(2025, {"value": "newer edit"}, expected_revision=1)
        self.assertEqual(newer["revision"], 2)
        before_audit = len(second.audit_entries())
        with self.assertRaises(VersionConflict) as caught:
            second.autosave_draft(2025, {"value": "stale edit"}, expected_revision=1)
        self.assertEqual((caught.exception.tax_year, caught.exception.expected_revision,
                          caught.exception.actual_revision), (2025, 1, 2))
        self.assertEqual(second.get_draft(2025)["data"], {"value": "newer edit"})
        self.assertEqual(len(second.history(2025)), 2)
        self.assertEqual(len(second.audit_entries()), before_audit)
        # Reload the current revision and save again; no silent overwrite happened.
        reloaded = second.autosave_draft(2025, {"value": "after reload"}, expected_revision=2)
        self.assertEqual(reloaded["revision"], 3)

    def test_restore_older_revision_creates_new_revision_without_losing_history(self):
        one = self.store.save_draft(2025, {"value": "one", "n": 1}, expected_revision=0)
        self.store.autosave_draft(2025, {"value": "two", "n": 2}, expected_revision=1)
        three = self.store.save_draft(2025, {"value": "three", "n": 3}, expected_revision=2)
        old = self.store.get_revision(2025, 1)
        self.assertEqual(old, one)
        restored = self.store.restore_revision(2025, 1, expected_revision=3)
        self.assertEqual((restored["revision"], restored["data"], restored["digest"]),
                         (4, one["data"], one["digest"]))
        self.assertEqual(len(self.store.history(2025)), 4)
        self.assertEqual([r["revision"] for r in self.store.history(2025)], [1, 2, 3, 4])
        self.assertEqual(self.store.get_draft(2025), restored)
        self.assertEqual(self.store.history(2025)[2], three)
        meta = self.store.revision_history(2025)
        self.assertEqual(meta[-1]["action"], "restore_revision")
        self.assertIn("restored_from 1", self.store.audit_entries()[-1]["detail"])
        with self.assertRaises(ValueError):
            self.store.get_revision(2025, 99)
        with self.assertRaises(ValueError):
            self.store.restore_revision(2025, 0, expected_revision=4)
        with self.assertRaises(VersionConflict):
            self.store.restore_revision(2025, 2, expected_revision=3)

    def test_failed_autosave_or_restore_rolls_back_everything(self):
        self.store.save_draft(2025, {"value": 1}, expected_revision=0)
        self.store.autosave_draft(2025, {"value": 2}, expected_revision=1)
        before_data = self.store.get_draft(2025)
        before_history = self.store.history(2025)
        before_audit = self.store.audit_entries()
        with mock.patch.object(storage, "_append_audit", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                self.store.autosave_draft(2025, {"value": 3}, expected_revision=2)
            with self.assertRaises(RuntimeError):
                self.store.restore_revision(2025, 1, expected_revision=2)
        self.assertEqual(self.store.get_draft(2025), before_data)
        self.assertEqual(self.store.history(2025), before_history)
        self.assertEqual(self.store.audit_entries(), before_audit)
        self.store.close()
        with ClientStore(self.path) as reopened:
            self.assertEqual(reopened.get_draft(2025), before_data)
            self.assertEqual(reopened.history(2025), before_history)
            self.assertEqual(reopened.audit_entries(), before_audit)
            self.assertEqual(reopened.revision_history(2025)[-1]["action"], "autosave_draft")

    def test_bad_autosave_input_leaves_store_unchanged(self):
        self.store.save_draft(2025, {"ok": True}, expected_revision=0)
        before = self.store.get_draft(2025)
        for bad in ("not a dict", {"bad": float("nan")}, {"bad": object()}):
            with self.subTest(bad=bad), self.assertRaises((ValueError, TypeError)):
                self.store.autosave_draft(2025, bad, expected_revision=1)
        with self.assertRaises(VersionConflict):
            self.store.autosave_draft(2025, {"ok": False}, expected_revision=0)
        self.assertEqual(self.store.get_draft(2025), before)
        self.assertEqual(len(self.store.history(2025)), 1)


if __name__ == "__main__":
    unittest.main()
