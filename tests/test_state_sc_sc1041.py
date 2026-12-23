import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_sc_sc1041 import compute_sc1041


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}), self.assertRaisesRegex(ValueError, "not active"):
            compute_sc1041(reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Sc1041Tests(unittest.TestCase):
    def test_booklet_example_and_brackets(self):
        tax = lambda t: compute_sc1041(federal_taxable_income=t, reviewed=True)["8"]
        self.assertEqual([tax(t) for t in ("25000", "3559", "3560", "17829", "17830", "-5")], [858, 0, 0, 428, 428, 0])   # 25,000 is the instructions' example

    def test_resident_with_beneficiaries(self):
        r = compute_sc1041(federal_taxable_income="20000", exemption=600, principal_modifications="-1000",
                           adjustments={"1a": 900, "1e": 300, "2a": 100, "4": "-100"},
                           beneficiaries=[{"income": 3000, "nonresident": "yes", "exempt": 500}, {"income": 5000}], fiduciary_income=2000,
                           south_carolina_sources={"3": {"b": 9000, "c": "6000"}, "4": {"b": 1000, "c": 1000}, "12": {"b": 700, "c": 500}, "20": {"b": 600}},
                           taxes={"9": 10, "10": 20}, payments={"14a": 100, "14b": 50, "15a": 1000, "18a": 5, "19": 7, "21": 30}, reviewed=True)
        self.assertEqual((r["a1f"], r["a2f"], r["a3"], r["a5"]), (1200, 100, 1100, 1000))
        self.assertEqual((r["b3a"], r["b3b"], r["b3i"], r["b4a"], r["b4b"], r["b4i"], r["b2t"]), (30, 50, 20, 300, 500, 200, 10000))
        self.assertEqual((r["c9b"], r["c22b"], r["c22c"], r["c23c"], r["c24c"], "c22d" in r), (10000, 8700, 6500, 30, 1950, False))
        # gain 1,000 x 30% = 300; ordinary 5,500 x 30% = 1,650; less 500 exempt = 1,450 x 6% = 87
        self.assertEqual((r["dca"], r["dda"], r["dfa"], r["12"]), (300, 1650, 87, 87))
        # 20,000 + 600 - 1,000 + 200 = 19,800; less 600 = 19,200 x 6% - 642 = 510
        self.assertEqual((r["5"], r["7"], r["8"], r["11"], r["13"], r["16"], r["17"], r["20"], r["22"]), (19800, 19200, 510, 500, 587, 1150, 551, 0, 521))

    def test_nonresident(self):
        r = compute_sc1041(residency="nonresident", exemption=300, beneficiaries=[{"income": 1}], fiduciary_income=1, undistributed_gain="4000",
                           south_carolina_sources={"5": {"b": 40000, "c": 20000}, "11": {"b": 2000, "c": 1000}}, reviewed=True)
        # column D: 20,000 x 50% + 4,000 = 14,000 less 500 = 13,500; exemption 300 x 35% = 105; 13,395 x 3% - 107 = 294.85
        self.assertEqual((r["c5d"], r["c4d"], r["c22d"], r["e2"], r["e3"], r["1"], r["7"], r["8"]), (10000, 4000, 13500, 35, 105, 13500, 13395, 295))

    def test_percentages(self):
        r = compute_sc1041(adjustments={"1a": 1000}, beneficiaries=[{"income": 1}, {"income": 995}], fiduciary_income=4, reviewed=True)
        self.assertEqual((r["b3a"], r["b3b"], r["b3i"], r["b4i"]), (D("0.1"), D("99.5"), D("0.4"), 4))

    def test_refusals(self):
        away = [{"income": 1, "nonresident": "yes"}]
        for bad in (dict(reviewed=False), dict(residency="x"), dict(beneficiaries=[{"income": 1}] * 9), dict(beneficiaries=away * 6, south_carolina_sources={"1": {"b": 1}}),
                    dict(beneficiaries=away), dict(south_carolina_sources={"1": {"b": 1}}), dict(residency="nonresident"), dict(beneficiaries=[{"nonresident": "yes"}]),
                    dict(residency="nonresident", federal_taxable_income="5", south_carolina_sources={"1": {"b": 1}}), dict(taxes={"10": 1}), dict(payments={"21": 1}),
                    dict(adjustments={"1f": 1}), dict(south_carolina_sources={"18": {"c": 1}}, beneficiaries=away)):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_sc1041(**{"reviewed": True, **bad})
