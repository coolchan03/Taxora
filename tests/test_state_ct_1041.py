import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ct_1041 import compute_ct1041


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_ct1041(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ct1041Tests(unittest.TestCase):
    def test_resident(self):
        r = compute_ct1041(federal_taxable_income="60000", adjustments={"1": 3000, "4": 1000, "7": 400, "10a": 100},
                           beneficiaries=[{"income": 10000, "pe_credit": 20}, {"income": 5000}], fiduciary_income=15000, fiduciary_pe_credit=30,
                           jurisdictions=[{"income": 15438, "tax": 700}, {"income": 6175, "tax": 900}], jurisdiction_loss=0,
                           taxes={"6": 25, "8": 10}, payments={"10": 1000, "11": 500, "12": 100, "20": 1, "21": 2, "22": 3}, reviewed=True)
        b, f = r["schedule_1041b"], r["schedule_1041fa"]
        self.assertEqual((r["a6"], r["a12"], r["a13"]), (4000, 500, 3500))
        self.assertEqual((b["b4a"], b["b4b"], b["b4e"], b["b5a"], b["b5b"], b["b5e"]), (D("33.33"), D("16.67"), 50, 1167, 583, 1750))
        self.assertEqual((r["schedule_1041c"]["c6"], r["1"], r["2"]), (61750, 61750, 4316))                 # 4,316.33
        self.assertEqual((r["d3a"], r["d5a"], r["d7a"], r["d3b"], r["d5b"], r["4"]), (D("0.25"), D("1079"), 700, D("0.1"), 432, 1132))   # 0.2500, 431.60
        self.assertEqual((f["g4a"], f["g4e"], f["g4t"], f["g2e"]), (20, 30, 50, D("0.5")))
        self.assertEqual((r["5"], r["7"], r["9"], r["13"], r["19"], r["23"]), (3184, 3209, 3199, 1630, 1569, 1575))

    def test_inter_vivos_trust_with_nonresident_beneficiaries(self):
        r = compute_ct1041(federal_taxable_income="100000", noncontingent={"1": 1, "2": 2}, fiduciary_income=80000,
                           connecticut_sources={"4": {"a": 20000, "b": 5000}, "5": {"a": 90000, "b": 33000}, "12": {"a": 5000, "b": 3000}, "18": {"b": 1000}},
                           jurisdictions=[{"income": 30000, "tax": 1500}], payments={"11": 9000, "15": 100}, reviewed=True)
        c, f = r["schedule_1041c"], r["schedule_1041fa"]
        self.assertEqual((f["f9b"], f["f17b"], f["f22b"], f["f23b"], f["f24b"]), (38000, 35000, 36000, 5000, 31000))
        # 31,000 + 5,000 - 1,000 = 35,000; 65,000 x 1/3 (0.3333) = 21,664.50
        self.assertEqual((c["c7"], c["c8c"], c["c9"], c["c10"], c["c11"], c["c12"], c["c14"]), (31000, 4000, 35000, 65000, D("0.3333"), 21665, 56665))
        # tax 3,960.88; 9,999 / 56,665 = 0.1765, 699.12; tax paid 1,500 x 0.3333 = 499.95
        self.assertEqual((r["2"], r["d2a"], r["d3a"], r["d5a"], r["d6a"], r["4"], r["9"]), (3961, 9999, D("0.1765"), 699, 500, 500, 3461))
        self.assertEqual((r["14"], r["18"]), (5539, 5439))

    def test_nonresident(self):
        r = compute_ct1041(residency="nonresident", federal_taxable_income="50000", adjustments={"5": 2000}, beneficiaries=[{"income": 10000}],
                           fiduciary_income=30000, connecticut_sources={"5": {"a": 60000, "b": 20000}}, reviewed=True)
        f = r["schedule_1041fa"]
        # 51,500 x 6.99% = 3,599.85; 15,000 / 51,500 = 0.2913, 1,048.68
        self.assertEqual((f["f3"], f["f4"], f["f9"], f["f10"], f["f11"], f["f12"], r["3"], r["9"]), (51500, 15000, 51500, 3600, D("0.2913"), 1049, 1049, 1049))
        r = compute_ct1041(residency="nonresident", federal_taxable_income="10000", connecticut_sources={"5": {"b": 20000}}, reviewed=True)
        self.assertEqual((r["schedule_1041fa"]["f9"], r["schedule_1041fa"]["f11"], r["3"]), (20000, 1, 1398))

    def test_part_year_trust(self):
        r = compute_ct1041(residency="part-year trust", federal_taxable_income="50000", noncontingent={"1": 3, "2": 1}, beneficiaries=[{"income": 1000}],
                           fiduciary_income=3000, connecticut_sources={"5": {"b": 40000}, "4": {"b": 6000}},
                           residency_portion={"4d": 8000, "4g": 2000}, reviewed=True)
        f = r["schedule_1041fa"]
        # 30,000 + 6,000 = 36,000; 8,000 x 75% + 2,000 = 8,000 left out; 28,000 + 8,000 x 75% = 34,000 x 6.99%
        self.assertEqual((f["f4a"], f["f4c"], f["f4e"], f["f4h"], f["f4"], f["f7"], f["f8"], f["f11"], r["3"]),
                         (30000, 36000, D("0.75"), 8000, 28000, 6000, 34000, 1, 2377))

    def test_refusals(self):
        for error, kw in (
            ("reviewed", {"reviewed": False}), ("residency", {"residency": "x"}), ("four", {"beneficiaries": [{"income": 1}] * 5}),
            ("shares of", {"beneficiaries": [{"pe_credit": 1}]}), ("Part 3", {"residency": "nonresident"}), ("Part 3", {"noncontingent": {"2": 1}}),
            ("lines 1 and 2", {"noncontingent": {"3": 1}}), ("resident inter vivos", {"residency": "nonresident", "noncontingent": {"2": 1}}),
            ("4d and 4g", {"residency": "part-year trust", "connecticut_sources": {"5": {"b": 1}}, "residency_portion": {"4d": 1}}),
            ("Schedule B is", {"jurisdictions": [{"income": 1}] * 3}),
            ("Schedule B is", {"residency": "nonresident", "connecticut_sources": {"5": {"b": 1}}, "jurisdictions": [{"income": 1}]}),
            ("line 8", {"taxes": {"8": 1}}), ("line 15", {"payments": {"15": 1}}),
        ):
            with self.subTest(error), self.assertRaisesRegex(ValueError, error):
                compute_ct1041(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
