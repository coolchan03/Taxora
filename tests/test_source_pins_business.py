"""Source pins for business forms (queue items 74-79). Checks the 2025 PDFs in references/federal/irs/2025
still match the SHA-256 values the modules cite. Skips if the reference folder is not present.
"""
import hashlib
import os
import unittest
from pathlib import Path
from taxora.reference_files import reference_path

_LOCAL_REF = Path(__file__).resolve().parents[1] / "references" / "federal" / "irs" / "2025"
_CANONICAL_REF = reference_path("federal", "irs", "2025")
REF = _LOCAL_REF if _LOCAL_REF.exists() else _CANONICAL_REF
PINS = {
    "f2439--2021-11.pdf": "430e5aa3f7e79eeb600c1137dd1e0f75b2f3a94a490357defe6f6a04c44a7ecb",
    "f4136--2025.pdf": "87ea4218f72fc7a1549d28f53e7968d6a6602a11a3be41a8e6561b3c8b35c5d6",
    "f4136sa--2025.pdf": "86ce549a7f1e44ef9dd7a800ee12063bb2755a262a4c5cb5b2a8b322c93eb411",
    "i4136--2025.pdf": "d3d63fc3e5af24a8d4c8466b415c3d9269233af67f24d29640a5b4581e10c9f1",
    "f8826--2017-09.pdf": "480502e4167833f1758f2a0fa200c4b0b113b8cb7d7d70ae808f1812d5d16ece",
    "f1120s--2025.pdf": "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d",
    "f1120ssd--2025.pdf": "8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078",
    "i1120s--2025.pdf": "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2",
    "f1120ssk--2025.pdf": "104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0",
    "i1120ssk--2025.pdf": "fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355",
    "f1125a.pdf": "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2",
    "f1065--2025.pdf": "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
    "i8990--2025.pdf": "001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3",
    "f8993--2025.pdf": "1d84d5af53c5ff704e4c310f3643e51d7e6eabdfebc211490f4d43c9af8ba4ad",
    "i8993--2025.pdf": "14c03d694e0dc5e7612281f9efaad7e4e555bde7169d4ee836cddb510c5e9ef2",
    "f8990--2025.pdf": "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5",
    "f3800--2025.pdf": "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555",
    "f8810--2025.pdf": "54c7216971125a9108298f5ac6d6cc5ee438593471c33a3e01ac25a5d1bc0c98",
    "i8810--2025.pdf": "f96c40cfc833011eff70802e9caa7917f648221ecdbd4a04aa97584794d7d8f1",
    "f7203--2025.pdf": "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d",
    "f172--2025.pdf": "5e11c7acd788ce5681cd921a4bc75b5368b4e2385f79eaf62f7be278db13e749",
    "i172--2025.pdf": "15977bb641b55d9ca8acb81b1da10e04371f10acf15ec9fb09bce829bd1a5c77",
    "i1120--2025.pdf": "49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358",
    "f1041--2025.pdf": "95540fbdb580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10",
    "i1041--2025.pdf": "46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb",
    "f4970--2025.pdf": "ca60bf19f34733d0e9e899c2c04e60f87f6fbe3f0415293ab203de9f1044de65",
    "f1120--2025.pdf": "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e",
    "f1120s--2025.pdf": "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d",
    "i1120s--2025.pdf": "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2",
    "f1120ssd--2025.pdf": "8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078",
    "f1065--2025.pdf": "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
    "i1065--2025.pdf": "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786",
    "f2220--2025.pdf": "8ad67abbcec3c174699b0957090fdd0903f949980934d106369463a11d4291aa",
    "i3800--2025.pdf": "97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e",
    "f8827--2025.pdf": "377d8bd04f9745fb64b780a69b9b7ebb71d51f0afd35f4c5e1f30acb50e4c1e5",
    "i2220--2025.pdf": "b14d5662ec30b63df17690cb91f44d19663d86d0d3bf64a672d43dd0b10c54d6",
}


class SourcePinTests(unittest.TestCase):
    def test_7203_2025_form_source_pin(self):
        self.assertEqual(PINS["f7203--2025.pdf"],
                         "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d")

    def test_cited_hashes_match_reference_files(self):
        if not REF.exists():
            self.skipTest("reference folder not present in this checkout")
        checked = 0
        for name, expected in PINS.items():
            path = REF / name
            if not path.exists():
                self.skipTest(f"{name} not present")
            self.assertTrue(path.is_file(), name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)
            checked += 1
        if checked == 0:
            self.skipTest("no pinned IRS references are present")


if __name__ == "__main__":
    unittest.main()
