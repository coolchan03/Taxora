import dataclasses
import hashlib
import os
import unittest
from pathlib import Path

from taxora import source_registry as sr
from taxora.source_registry import (
    BLOCKED, UNVERIFIED, VERIFIED, Source, SourceRegistryError,
    get_source, require_verified, validate_source, validate_registry,
)
from taxora.reference_files import reference_path
from scripts.verify_irs_manifest import manifest_hash

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IRS_REFERENCE_ROOT = reference_path("federal", "irs", "2025")


class SourceRegistryTests(unittest.TestCase):
    def test_registry_is_internally_consistent(self):
        validate_registry()

    def test_hoa_form_pin_matches_manifest_and_local_pdf(self):
        source = require_verified("f1120h", 2025)
        self.assertEqual(source.sha256, manifest_hash("f1120h--2025.pdf"))
        data = reference_path("federal", "irs", "2025", "f1120h--2025.pdf").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), source.sha256)

    def test_every_computing_source_is_verified_with_sha256(self):
        computing = [s for s in sr.SOURCES if s.used_by]
        self.assertTrue(computing)
        for s in computing:
            with self.subTest(form=s.form_id, year=s.year):
                self.assertEqual(s.status, VERIFIED)
                self.assertRegex(s.sha256 or "", r"^[0-9a-f]{64}$")

    def test_computing_modules_exist(self):
        for s in sr.SOURCES:
            for module in s.used_by:
                with self.subTest(module=module):
                    self.assertTrue(os.path.isfile(os.path.join(REPO, module)))

    def test_missing_sha256_rejected(self):
        bad = Source("f9999", 2025, "https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                     None, VERIFIED, ("taxora/form4797.py",))
        with self.assertRaises(SourceRegistryError):
            validate_source(bad)

    def test_malformed_sha256_rejected(self):
        bad = Source("f9999", 2025, "https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                     "9d78b08c", VERIFIED)
        with self.assertRaises(SourceRegistryError):
            validate_source(bad)

    def test_unverified_entry_used_by_computing_module_rejected(self):
        bad = Source("f9999", 2025, "https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                     "a" * 64, UNVERIFIED, ("taxora/form4797.py",))
        with self.assertRaises(SourceRegistryError):
            validate_source(bad)

    def test_blocked_entry_used_by_computing_module_rejected(self):
        bad = Source("f9999", 2025, "https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                     None, BLOCKED, ("taxora/form4797.py",))
        with self.assertRaises(SourceRegistryError):
            validate_source(bad)

    def test_unknown_status_rejected(self):
        bad = Source("f9999", 2025, "https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                     "a" * 64, "maybe")
        with self.assertRaises(SourceRegistryError):
            validate_source(bad)

    def test_require_verified_refuses_unverified_form(self):
        with self.assertRaises(SourceRegistryError):
            require_verified("f1040", 2025)

    def test_unregistered_year_refused(self):
        with self.assertRaises(SourceRegistryError):
            get_source("f4797", 2024)

    def test_unknown_form_refused(self):
        with self.assertRaises(SourceRegistryError):
            get_source("f0000", 2025)

    def test_seeded_hashes_match_existing_pins(self):
        expected = {
            ("f4797", 2025): "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54",
            ("f8995a", 2025): "3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa",
            ("f4562", 2025): "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a",
            ("f8990", 2025): "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5",
            ("f8993", 2025): "1d84d5af53c5ff704e4c310f3643e51d7e6eabdfebc211490f4d43c9af8ba4ad",
            ("i8993", 2025): "14c03d694e0dc5e7612281f9efaad7e4e555bde7169d4ee836cddb510c5e9ef2",
            ("f3800", 2025): "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555",
            ("f6251", 2025): "6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f",
            ("f8949", 2025): "274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525",
            ("f1040sd", 2025): "90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e",
            ("i8960", 2025): "b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428",
            ("f1120", 2025): "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e",
            ("f1065", 2025): "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f",
            ("i1065", 2025): "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786",
            ("f1065sm3", 2025): "e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9",
            ("i1065sm3", 2025): "086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10",
            ("f7205", 2025): "fe61e0c1e5797859d00e03306f22d988c1de9086fed75ffa56b3dc7ca8b33ae1",
            ("i7205", 2025): "78ecddf3c82c17234d9e80cf0a8098fa5f68d1204de7749b2ef712d8b96694dd",
            ("f1120s", 2025): "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d",
            ("f7203", 2025): "e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d",
            ("i1120s", 2025): "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2",
            ("f1120ssk", 2025): "104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0",
            ("i1120ssk", 2025): "fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355",
            ("f1125a", 2025): "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2",
            ("i1120", 2025): "49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358",
            ("f8582", 2025): "d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537",
            ("i8582", 2025): "76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71",
            ("f4835", 2025): "8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c",
            ("f1040sf", 2025): "c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09",
            ("i1040sf", 2025): "857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2",
            ("p946", 2025): "07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4",
            ("p510", 2025): "2ac8115b2433a4a378ed57ffb61cfaea7325cf43e0a63550635951b17534f6c7",
            ("i1040sd", 2025): "650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002",
        }
        for key, sha in expected.items():
            with self.subTest(key=key):
                self.assertEqual(get_source(*key).sha256, sha)
        p946 = IRS_REFERENCE_ROOT / "p946--2025.pdf"
        self.assertTrue(p946.is_file(), f"Required cited source missing: {p946}")
        self.assertEqual(hashlib.sha256(p946.read_bytes()).hexdigest(), expected[("p946", 2025)])
        p510 = IRS_REFERENCE_ROOT / "p510--2025.pdf"
        self.assertTrue(p510.is_file(), f"Required cited source missing: {p510}")
        self.assertEqual(hashlib.sha256(p510.read_bytes()).hexdigest(), expected[("p510", 2025)])

    def test_source_is_immutable(self):
        s = get_source("f4797", 2025)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            s.status = UNVERIFIED


if __name__ == "__main__":
    unittest.main()
