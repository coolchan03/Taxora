"""Storage-v2 opt-in in the active workspace: verified copy, open, save, history and refusals."""
import tempfile
import unittest
from pathlib import Path

from taxora.diagnostics import DiagnosticError
from taxora.return_store import ReturnStore
from taxora.storage import VersionConflict
from taxora.workspace import Workspace


class WorkspaceV2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.addCleanup(self.ws.close)
        self.source = Path(self.ws.create_client(number="7", code="T", name="Synthetic Test", entity="1040"))

    def seed(self):
        self.ws.open_client(self.source)
        self.ws.set_value("1040", "1040:p1:1a", "100")
        self.ws.save()

    def make_copy(self, name="candidate.taxora"):
        dest = Path(self.tmp.name) / name
        return self.ws.migrate_to_v2(dest), dest

    def test_migrate_to_v2_makes_a_verified_copy_and_keeps_the_source(self):
        self.seed()
        before = self.source.read_bytes()
        done, dest = self.make_copy()
        self.assertEqual(done["destination"], str(dest.resolve()))
        self.assertFalse(done["cutover"])
        self.assertTrue(done["source_unchanged"])
        self.assertEqual(len(done["source_fingerprint"]), 64)
        self.assertEqual(len(done["returns"]), 1)
        self.assertEqual((done["returns"][0]["tax_year"], done["returns"][0]["revision"]), (2025, 1))
        self.assertEqual(self.source.read_bytes(), before)
        with ReturnStore(dest) as store:
            self.assertEqual(store.client["client_number"], "7")
            self.assertEqual([r["identity"]["tax_year"] for r in store.list_returns()], [2025])
        self.assertFalse(self.ws.v2)
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "100"})

    def test_migrate_refuses_dirty_real_encrypted_existing_and_v2(self):
        self.ws.open_client(self.source)
        self.ws.set_value("1040", "1040:p1:1a", "1")
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.migrate_to_v2(Path(self.tmp.name) / "dirty.taxora")
        self.assertIn("unsaved changes", str(caught.exception))
        self.ws.save()

        existing = Path(self.tmp.name) / "existing.taxora"
        existing.write_bytes(b"keep me")
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.migrate_to_v2(existing)
        self.assertIn("already exists", str(caught.exception))
        self.assertEqual(existing.read_bytes(), b"keep me")

        real = Path(self.ws.create_client(number="8", code="R", name="Real Data", entity="1040", real_data=True))
        self.ws.open_client(real)
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.migrate_to_v2(Path(self.tmp.name) / "real.taxora")
        self.assertIn("synthetic", str(caught.exception))
        self.assertFalse((Path(self.tmp.name) / "real.taxora").exists())

        encrypted = Path(self.ws.create_client(number="9", code="E", name="Encrypted", entity="1040"))
        self.ws.close()
        self.ws.encrypt_client(encrypted, "password123")
        self.ws.open_client(encrypted, "password123")
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.migrate_to_v2(Path(self.tmp.name) / "encrypted.taxora")
        self.assertIn("encrypted", str(caught.exception).lower())

        self.ws.open_client(self.source)
        _, dest = self.make_copy()
        self.ws.close()
        self.ws.open_client(dest)
        self.assertTrue(self.ws.v2)
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.migrate_to_v2(Path(self.tmp.name) / "again.taxora")
        self.assertIn("already a version 2 file", str(caught.exception))

    def test_open_v2_loads_data_saves_new_revision_and_reopens(self):
        self.ws.open_client(self.source)
        self.ws.set_value("1040", "1040:p1:1a", "100")
        self.ws.save()
        self.ws.set_value("1040", "1040:p1:1a", "200")
        self.ws.save()
        _, dest = self.make_copy()
        self.ws.close()
        self.ws.open_client(dest)
        self.assertTrue(self.ws.v2)
        self.assertEqual(self.ws.store.client["client_number"], "7")
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "200"})
        self.assertEqual(self.ws._revision, 2)
        self.assertEqual([r["revision"] for r in self.ws.revisions()], [1, 2])
        self.ws.set_value("1040", "1040:p1:1a", "300")
        self.assertEqual(self.ws.save(), 3)
        self.assertEqual(self.ws.revisions()[-1]["action"], "save_draft")
        self.assertEqual(self.ws.audit()[-1]["action"], "save_draft")
        self.ws.close()
        self.ws.open_client(dest)
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "300"})
        self.assertEqual(self.ws._revision, 3)
        self.assertEqual([r["revision"] for r in self.ws.revisions()], [1, 2, 3])

    def test_restore_revision_adds_a_new_revision_in_v2(self):
        self.seed()
        _, dest = self.make_copy()
        self.ws.close()
        self.ws.open_client(dest)
        self.ws.set_value("1040", "1040:p1:1a", "200")
        self.ws.save()
        done = self.ws.restore_revision(1)
        self.assertEqual((done["restored_from"], done["revision"]), (1, 3))
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "100"})
        self.assertEqual([r["revision"] for r in self.ws.revisions()], [1, 2, 3])
        self.assertEqual(self.ws.revisions()[-1]["action"], "restore_revision")
        with self.assertRaises(DiagnosticError):
            self.ws.restore_revision(99)

    def test_stale_v2_save_raises_version_conflict_and_keeps_newer_data(self):
        self.seed()
        _, dest = self.make_copy()
        self.ws.close()
        self.ws.open_client(dest)
        other = Workspace(self.tmp.name)
        self.addCleanup(other.close)
        other.open_client(dest)
        other.set_value("1040", "1040:p1:1a", "900")
        other.save()
        self.ws.set_value("1040", "1040:p1:1a", "800")
        with self.assertRaises(VersionConflict):
            self.ws.save()
        self.ws.close()
        self.ws.open_client(dest)
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "900"})

    def test_clients_lists_v2_and_multiple_returns_need_a_return_id(self):
        self.seed()
        _, dest = self.make_copy()
        rows, problems = self.ws.clients()
        self.assertEqual(problems, [])
        row = next(r for r in rows if Path(r["path"]) == dest.resolve())
        self.assertEqual((row["storage"], row["years"], row["real_data"]), ("v2", [2025], False))
        self.assertEqual(len(row["returns"]), 1)
        self.assertEqual(row["number"], "7")

        multi = Path(self.tmp.name) / "multi.taxora"
        with ReturnStore.create(multi, client_number="99", client_code="M", display_name="Multi",
                                entity_type="1040", synthetic=True) as store:
            one = store.create_return({"tax_year": 2025}, {"screens": {"1040": {"1040:p1:1a": "111"}}},
                                      provenance={"source": "test"})
            two = store.create_return({"tax_year": 2025}, {"screens": {"1040": {"1040:p1:1a": "222"}}},
                                      provenance={"source": "test"})
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.open_client(multi)
        self.assertIn("choose", str(caught.exception))
        self.assertFalse(self.ws.v2)
        self.ws.close()
        self.ws.open_client(multi, return_id=two["return_id"])
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "222"})
        self.assertEqual(self.ws.store.return_id, two["return_id"])
        self.assertNotEqual(two["return_id"], one["return_id"])

    def test_bad_v2_open_keeps_the_current_client_and_v2_backup_validates(self):
        self.seed()
        _, dest = self.make_copy()
        self.ws.open_client(self.source)
        self.ws.set_value("1040", "1040:p1:1a", "55")
        before = dict(self.ws.values("1040"))
        with self.assertRaises(DiagnosticError):
            self.ws.open_client(dest, "password")
        self.assertEqual(self.ws.values("1040"), before)
        self.assertFalse(self.ws.v2)
        corrupt = Path(self.tmp.name) / "corrupt.taxora"
        corrupt.write_bytes(dest.read_bytes()[:100])
        with self.assertRaises(Exception):
            self.ws.open_client(corrupt)
        self.assertEqual(self.ws.values("1040"), before)
        self.assertFalse(self.ws.v2)
        with self.assertRaises(DiagnosticError):
            self.ws.restore(dest)

        self.ws.close()
        self.ws.open_client(dest)
        backup = Path(self.tmp.name) / "v2-backup.taxora"
        manifest = self.ws.backup(backup)
        self.assertEqual(manifest["format"], "taxora-return-store-v2")
        self.assertEqual(manifest["path"], str(backup.resolve()))
        self.assertEqual(manifest["bytes"], backup.stat().st_size)
        with ReturnStore(backup) as store:
            self.assertEqual(store.client["client_number"], "7")


if __name__ == "__main__":
    unittest.main()
