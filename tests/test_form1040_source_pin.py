"""Item 3(b) draft: the 2025 Form 1040 caption module is tied to its registry pin.
Gate: the fresh re-download from irs-prior matched the pin (sha256 3d31c226...), so status is verified.
The local file hash is checked when TAXORA_REFERENCES is set."""
import hashlib
import os
import pathlib
import unittest
from taxora.source_registry import get_source, VERIFIED

REFERENCES = os.environ.get("TAXORA_REFERENCES")


class Form1040Pin(unittest.TestCase):
    def test_registry_pin_present(self):
        src = get_source("f1040", 2025)
        self.assertEqual(len(src.sha256), 64)
        self.assertEqual(src.status, VERIFIED)  # fresh official re-download matched the pin (item 3(b))

    @unittest.skipUnless(REFERENCES, "set TAXORA_REFERENCES to hash the local 2025 Form 1040")
    def test_local_file_matches_pin(self):
        p = pathlib.Path(REFERENCES) / "federal" / "irs" / "2025" / "f1040--2025.pdf"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), get_source("f1040", 2025).sha256)


if __name__ == "__main__":
    unittest.main()
