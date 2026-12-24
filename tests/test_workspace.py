import os
import tempfile
import unittest
from pathlib import Path

from taxora.storage import VersionConflict
from taxora.workspace import Workspace

FM = Path(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm"))
HAVE_PDFS = (FM / "f1040--2025.pdf").is_file() and (FM / "f1040sc--2025.pdf").is_file()
KEY = bytes(range(32))


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Workspace(self.tmp.name, template_dir=FM, preparer="AB", backup_key=KEY)
        self.path = self.w.create_client(number="1001", code="SMITH", name="Smith, J", entity="1040")

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()

    def test_client_list_and_duplicate_number(self):
        rows, problems = self.w.clients()
        self.assertEqual((len(rows), problems), (1, []))
        self.assertEqual(rows[0]["number"], "1001")
        self.assertFalse(rows[0]["real_data"])
        with self.assertRaises(ValueError):
            self.w.create_client(number=" 1001 ", code="X", name="X", entity="1040")
        with self.assertRaises(ValueError):
            self.w.create_client(number="2", code="X", name="X", entity="990")
        self.w.create_client(number="2", code="REAL", name="Real", entity="1065", real_data=True)
        self.assertTrue([r for r in self.w.clients()[0] if r["number"] == "2"][0]["real_data"])

    def test_values_save_and_reload(self):
        self.w.open_client(self.path)
        self.assertIn("1040sc", [f["form"] for f in self.w.forms()])
        self.w.set_value("1040sc", "1040sc:p1:8", "1200.50")
        self.assertTrue(self.w.dirty)
        self.assertEqual(self.w.save(), 1)
        self.w.open_client(self.path)
        self.assertEqual(self.w.values("1040sc"), {"1040sc:p1:8": "1200.50"})
        self.assertEqual([f["entered"] for f in self.w.forms() if f["form"] == "1040sc"], [1])
        self.assertTrue(self.w.screen("1040sc").ready)
        self.assertEqual(self.w.audit()[-1]["action"], "save_draft")

    def test_stale_window_gets_a_conflict(self):
        self.w.open_client(self.path)
        other = Workspace(self.tmp.name)
        other.open_client(self.path)
        other.set_value("1040", "1040:p1:1a", "5")
        other.save()
        self.w.set_value("1040", "1040:p1:1a", "6")
        with self.assertRaises(VersionConflict):
            self.w.save()
        other.close()

    def test_bad_values_become_diagnostics_that_jump(self):
        self.w.open_client(self.path)
        self.w.set_value("1040sc", "1040sc:p1:8", "12.345")
        d = self.w.diagnostics()
        self.assertEqual(len(d), 1)
        self.assertEqual((d[0].form, d[0].line), ("Schedule C (Form 1040)", "8"))
        self.assertEqual((d[0].target.screen, d[0].target.field), ("1040sc", "1040sc:p1:8"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            self.w.forms()  # no client open
        self.w.open_client(self.path)
        with self.assertRaises(ValueError):
            self.w.set_year(2024)
        with self.assertRaises(ValueError):
            self.w.set_value("9999", "9999:p1:1", "1")
        with self.assertRaises(ValueError):
            self.w.set_value("1040sc", "1040:p1:1a", "1")
        with self.assertRaises(ValueError):
            self.w.print_set(["1040"])
        self.w.set_value("1040sc", "1040sc:p1:8", "1")
        with self.assertRaises(ValueError):
            self.w.print_set(["1040sc"])  # primary return has no values

    def test_backup_restore_and_audit(self):
        self.w.open_client(self.path)
        self.w.set_value("1040", "1040:p1:1a", "100")
        self.w.save()
        archive = Path(self.tmp.name) / "c.bak"
        self.w.backup(archive)
        self.assertEqual(self.w.audit()[-1]["action"], "backup")
        self.w.close()
        Path(self.path).unlink()
        restored = self.w.restore(archive)
        self.w.open_client(restored)
        self.assertEqual(self.w.values("1040"), {"1040:p1:1a": "100"})
        self.assertEqual(self.w.audit()[-1]["action"], "restore_backup")
        with self.assertRaises(ValueError):
            self.w.restore(archive)  # already exists

    @unittest.skipUnless(HAVE_PDFS, "needs the pinned 2025 IRS PDFs (set TAXORA_FM_DIR)")
    def test_print_set_is_audited(self):
        self.w.open_client(self.path)
        self.w.set_value("1040", "1040:p1:1a", "50000")
        self.w.set_value("1040sc", "1040sc:p1:8", "1200")
        out = Path(self.tmp.name) / "set.pdf"
        pdf, m = self.w.print_set(["1040", "1040sc"], copy="preparer", output=out)
        self.assertEqual([f["form"] for f in m["forms"]], ["1040", "1040sc"])
        self.assertTrue(out.read_bytes().startswith(b"%PDF"))
        last = self.w.audit()[-1]
        self.assertEqual((last["action"], last["actor"]), ("print", "AB"))
        self.assertIn("preparer copy of 1040,1040sc", last["detail"])


if __name__ == "__main__":
    unittest.main()
