import dataclasses
import os
import unittest

from taxora import source_registry as sr
from taxora.source_registry import (
    BLOCKED, UNVERIFIED, VERIFIED, Source, SourceRegistryError,
    get_source, require_verified, validate_source, validate_registry,
)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SourceRegistryTests(unittest.TestCase):
    def test_registry_is_internally_consistent(self):
        validate_registry()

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

    def test_source_identity_and_official_url_are_validated(self):
        for kwargs in (
            {"form_id": "", "year": 2025},
            {"form_id": "f9999", "year": True},
            {"form_id": "f9999", "year": 2025, "url": "http://example.test/source.pdf"},
        ):
            base = dict(form_id="f9999", year=2025,
                        url="https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                        sha256="a" * 64, status=VERIFIED)
            base.update(kwargs)
            with self.assertRaises(SourceRegistryError):
                validate_source(Source(**base))

    def test_source_metadata_shapes_are_validated(self):
        base = dict(form_id="f9999", year=2025,
                    url="https://www.irs.gov/pub/irs-prior/f9999--2025.pdf",
                    sha256="a" * 64, status=VERIFIED)
        for field, value in (("used_by", ["taxora/f9999.py"]), ("note", 7)):
            candidate = dict(base)
            candidate[field] = value
            with self.assertRaises(SourceRegistryError):
                validate_source(Source(**candidate))

    def test_require_verified_accepts_download_verified_form1040(self):
        self.assertEqual(require_verified("f1040", 2025).sha256,
            "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982")

    def test_unregistered_year_refused(self):
        with self.assertRaises(SourceRegistryError):
            get_source("f4797", 2024)

    def test_unknown_form_refused(self):
        with self.assertRaises(SourceRegistryError):
            get_source("f0000", 2025)

    def test_seeded_hashes_match_existing_pins(self):
        expected = {
            ("f1040", 2025): "3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982",
            ("f4797", 2025): "e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54",
            ("f8995a", 2025): "3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa",
            ("f4562", 2025): "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a",
            ("f8990", 2025): "60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5",
            ("f3800", 2025): "cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555",
            ("f6251", 2025): "6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f",
            ("f8949", 2025): "274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525",
            ("f1040sd", 2025): "90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e",
            ("i8960", 2025): "b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428",
            ("f1120", 2025): "016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e",
            ("i1120", 2025): "49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358",
            ("f706", 2025): "7cd9b5370e1eb29f89916a00fe4fd762b13f3244926a4d1d0818385e1415885d",
            ("i706", 2025): "2a770dc8b7866838395d272b0ccfd4c6d4dc24efa6a1d9adf05c28f19f3d0411",
            ("f709", 2025): "e84d666fa09fccceaac3c5408e4b0fab8528efa8122fb528e8fbe43d2a6273dc",
            ("i709", 2025): "7de1ce3877fc368ec6ed685d49c5ff62face9cfb137538d70d95f08a47b75bcf",
            ("f990ez", 2025): "290b3f9018ae12837b0ffdc32a8cb7beca78917caffdaf313c85d17d4e73a27c",
            ("i990ez", 2025): "966672706e26f6e2e8fb42755af210b0a84dd06f6d1a93027e6524b07b1650c7",
            ("f8582", 2025): "d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537",
            ("i8582", 2025): "76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71",
            ("f1040s8", 2025): "6936462d67e2309d14a795aa0b88ef613cc6d79617431cfda3a2edf44aea52db",
            ("i1040s8", 2025): "bb9788cdf068f9d3a666b2fc351b6bd963e1e848f295d0d01df63848628e1794",
            ("f8960", 2025): "9b323b7166b5845a776f781b8c82eef94ccd998354e88fc33a1051c3b3789731",
            ("f1040sse", 2025): "05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347",
            ("i1040sse", 2025): "ea9e3120706f9d5e21ce1c6cbec256b5e2e2bf02c44759773d9236462cf4d800",
            ("i1040gi", 2025): "482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a",
            ("f8959", 2025): "13e64004948331d2b708c80b1b664bf69675028edd0b84f2de6e3ca9afaa996d",
            ("i8959", 2025): "1d223be73b4bac959a00e9b55784297bafa73a986567987c083671abf687b68f",
            ("f8863", 2025): "a251a1cfbd613d5dd81646b276b1cc3562d7efb8bed969491eada7c8eb0d8e00",
            ("i8863", 2025): "195cfd5e93892f0db4162c5b8882236c4d27b26e2934ed99493743ceccf9ea29",
            ("f4835", 2025): "8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c",
            ("i1040sd", 2025): "650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002",
        }
        for key, sha in expected.items():
            with self.subTest(key=key):
                self.assertEqual(get_source(*key).sha256, sha)

    def test_source_is_immutable(self):
        s = get_source("f4797", 2025)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            s.status = UNVERIFIED


if __name__ == "__main__":
    unittest.main()
