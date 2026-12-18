import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from taxora import form_library as fl


def req_for(blobs):
    return {form: {"file": f"f{form}--2025.pdf", "sha256": hashlib.sha256(b).hexdigest(), "url": f"https://www.irs.gov/pub/irs-prior/f{form}--2025.pdf"}
            for form, b in blobs.items()}


BLOBS = {"1040": b"%PDF-one", "8949": b"%PDF-two"}


class FormLibraryTests(unittest.TestCase):
    def setUp(self):
        self.req = req_for(BLOBS)
        self.lib = Path(tempfile.mkdtemp()) / "lib"

    def test_required_reads_every_pinned_map(self):
        r = fl.required(2025)
        self.assertIn("1040", r)
        self.assertTrue(all(len(v["sha256"]) == 64 and v["url"].startswith("https://www.irs.gov/") for v in r.values()))
        self.assertEqual(r["1040"]["file"], "f1040--2025.pdf")

    def test_import_renames_by_hash_and_rejects_the_rest(self):
        src = Path(tempfile.mkdtemp())
        (src / "whatever-name.pdf").write_bytes(BLOBS["1040"])
        (src / "other.pdf").write_bytes(b"%PDF-not-pinned")
        res = fl.import_files([src], self.lib, req=self.req)
        self.assertEqual(res["imported"], ["1040"])
        self.assertEqual(len(res["rejected"]), 1)
        self.assertEqual(fl.status(self.lib, req=self.req), {"1040": "ok", "8949": "missing"})
        self.assertEqual(fl.missing(self.lib, req=self.req), ["8949"])

    def test_wrong_hash_file_is_reported_not_trusted(self):
        self.lib.mkdir(parents=True)
        (self.lib / "f1040--2025.pdf").write_bytes(b"%PDF-changed")
        self.assertEqual(fl.status(self.lib, req=self.req)["1040"], "wrong_hash")

    def test_download_keeps_only_hash_matches(self):
        pages = {self.req["1040"]["url"]: BLOBS["1040"], self.req["8949"]["url"]: b"%PDF-new-revision"}
        res = fl.download_missing(self.lib, req=self.req, fetch=pages.__getitem__)
        self.assertEqual(res["downloaded"], ["1040"])
        self.assertEqual([f for f, _ in res["failed"]], ["8949"])
        self.assertFalse((self.lib / "f8949--2025.pdf").exists())

    def test_download_failure_is_reported(self):
        def boom(url):
            raise OSError("403")
        res = fl.download_missing(self.lib, req=self.req, fetch=boom)
        self.assertEqual(res["downloaded"], [])
        self.assertEqual(len(res["failed"]), 2)

    def test_fetch_refuses_non_irs_hosts(self):
        with self.assertRaises(ValueError):
            fl._fetch("https://example.com/f1040.pdf")

    def test_bundle_copy_on_first_run(self):
        bundle = Path(tempfile.mkdtemp())
        for form, b in BLOBS.items():
            (bundle / f"f{form}--2025.pdf").write_bytes(b)
        res = fl.ensure_from_bundle(self.lib, bundle, req=self.req)
        self.assertEqual(sorted(res["imported"]), ["1040", "8949"])
        self.assertEqual(fl.missing(self.lib, req=self.req), [])

    def test_workspace_library_defaults_and_print_refuses_with_a_clear_message(self):
        from unittest import mock
        from taxora.workspace import Workspace
        with mock.patch.object(fl, "BUNDLED", Path(tempfile.mkdtemp())):     # no bundled PDFs, whatever is built locally
            ws = Workspace(tempfile.mkdtemp())
        self.assertEqual(ws.library_dir, ws.folder / "Form Library")
        ws.create_client(number="1", code="T", name="Test, T", entity="1040")
        ws.open_client(ws.clients()[0][0]["path"])
        ws.set_value("1040", "1040:p1:1a", "100")
        with self.assertRaises(ValueError) as cm:
            ws.print_set(["1040"])
        self.assertIn("import or download the form library", str(cm.exception))
        self.assertEqual(set(ws.library_status().values()), {"missing"})

    def test_workspace_copies_the_bundled_forms_on_first_run(self):
        from unittest import mock
        from taxora.workspace import Workspace
        bundle = Path(tempfile.mkdtemp())
        real = fl.required(2025)
        form = "1040"
        fake = {"1040": real["1040"]}
        (bundle / real[form]["file"]).write_bytes(b"not the real pdf")           # wrong hash: must not be kept
        with mock.patch.object(fl, "BUNDLED", bundle):
            ws = Workspace(tempfile.mkdtemp())
        self.assertFalse((ws.library_dir / real[form]["file"]).exists())
        self.assertEqual(fl.status(ws.library_dir, req=fake)["1040"], "missing")


if __name__ == "__main__":
    unittest.main()
