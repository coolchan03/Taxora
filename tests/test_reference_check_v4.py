import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from taxora.reference_check import check, manifest, official, REVIEW
from taxora.form1040_pdf import default_template_dir


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.raw = b"%PDF-synthetic"
        self.row = {"file":"f1040--2025.pdf","sha256":hashlib.sha256(self.raw).hexdigest()}
        self.item = ("federal/irs/2025",self.row)
        self.path = self.root / self.item[0] / self.row["file"]

    def test_manifest(self):
        names = {row["file"] for _,row in manifest()}
        self.assertFalse(REVIEW - names)

    @patch("taxora.reference_check.build_opener")
    def test_offline_default_and_exact_fetch(self, opener):
        self.assertEqual(check(self.root,self.item)["status"],"missing")
        opener.assert_not_called()
        opener.return_value.open.return_value = io.BytesIO(self.raw)
        self.assertEqual(check(self.root,self.item,True)["status"],"installed")
        self.assertEqual(check(self.root,self.item)["status"],"verified")
        self.assertEqual(self.path.read_bytes(),self.raw)

    @patch("taxora.reference_check.build_opener")
    def test_wrong_download(self, opener):
        opener.return_value.open.side_effect = lambda *a,**kw:io.BytesIO(b"%PDF-wrong")
        self.assertEqual(check(self.root,self.item,True)["status"],"unavailable")
        self.assertFalse(self.path.exists())

    @patch("taxora.reference_check.build_opener")
    def test_never_replace(self, opener):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"local")
        self.assertEqual(check(self.root,self.item,True)["status"],"mismatch")
        self.assertEqual(self.path.read_bytes(),b"local")
        opener.assert_not_called()

    def test_paths_and_hosts(self):
        for url in ("https://example.com/f", "http://www.irs.gov/f", "https://www.irs.gov@example.com/"):
            with self.assertRaises(ValueError):
                official(url)
        self.row["file"]="../f.pdf"
        with self.assertRaises(ValueError):
            check(self.root,self.item)

    def test_custom_folder(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(self.raw)
        with patch.dict(os.environ, {"TAXORA_REFERENCES":str(self.root)}):
            self.assertEqual(default_template_dir(year=2025),self.path.parent)
            self.assertNotEqual(default_template_dir(self.root,year=2025),self.path.parent)
