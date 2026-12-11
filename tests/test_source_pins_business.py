"""Source pins for business forms (queue items 74-79). Checks the 2025 PDFs in references/federal/irs/2025
still match the SHA-256 values the modules cite. Skips if the reference folder is not present.
"""
import hashlib
import unittest
from pathlib import Path

REF = Path(__file__).resolve().parents[3] / "Taxora" / "references" / "federal" / "irs" / "2025"
PINS = {
    "f1125a.pdf": "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2",
    "f1065--2025.pdf": "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
    "i8990--2025.pdf": "001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3",
    "f8990--2025.pdf": "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5",
    "f3800--2025.pdf": "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555",
    "f7203--2025.pdf": "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d",
}


class SourcePinTests(unittest.TestCase):
    def test_cited_hashes_match_reference_files(self):
        if not REF.exists():
            self.skipTest("reference folder not present in this checkout")
        for name, expected in PINS.items():
            path = REF / name
            if not path.exists():
                self.skipTest(f"{name} not present")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)


if __name__ == "__main__":
    unittest.main()
