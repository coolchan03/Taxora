import unittest
from decimal import Decimal as D
from unittest import mock

from taxora import release_scope
from taxora.state_ne_1041n import compute_ne1041n, fiduciary_tax


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            for call in (lambda: compute_ne1041n(reviewed=True), lambda: fiduciary_tax(1)):
                with self.assertRaisesRegex(ValueError, "not active"):
                    call()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Ne1041nTests(unittest.TestCase):
    def test_rate_schedule(self):
        # 660 x 2.46%; 16.24 + 5,630 x 3.51%; 213.85 + 14,010 x 5.01%; 915.75 + 1,000 x 5.2%
        self.assertEqual([fiduciary_tax(t) for t in (0, 660, 6290, 20300, 21300)], [0, 16, 214, 916, 968])

    def test_resident(self):
        r = compute_ne1041n(total_federal_income="30000", federal_taxable_income="21000", adjustments={"3": 500, "4": 1000, "6": 200}, lump_sum_tax=100, esbt_tax=11,
                            other_state={"2": 5325, "4": 400}, credits={"13": 40}, payments={"27": 1000, "31": 50, "35": 25},
                            nonresident_beneficiaries=[{"income": 3000, "deductions": 1000}, {"income": 900, "form_12n": "yes"}], reviewed=True)
        self.assertEqual((r["7"], r["8"], r["9"], r["11"]), (21300, 968, 30, 1009))
        self.assertEqual((r["o3"], r["12"], r["22"], r["23"]), (252, 252, 292, 717))            # 5,325 / 21,300 x 1,009 = 252.25
        self.assertEqual((r["bg1"], r["bd2"], "bg2" in r, r["bb5"], r["be5"], r["24"]), (104, "X", False, 3900, 2000, 104))
        self.assertEqual((r["25"], r["32"], r["33"], r["34"], r["36"]), (821, 1050, 0, 229, 204))

    def test_nonresident(self):
        r = compute_ne1041n(residency="nonresident", total_federal_income="30000", federal_taxable_income="21300", lump_sum_tax=100, esbt_tax=7,
                            nebraska_income={"5": 9000, "6": "1500", "7": "-500"}, reviewed=True)
        self.assertEqual((r["i4"], r["i8"], r["i9r"], r["i9"], r["11"], r["33"], "8" in r), (998, 10000, D("0.3333"), 333, 340, 340, False))

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(residency="x"), dict(nebraska_income={"5": 1}), dict(residency="nonresident", other_state={"2": 1}),
                    dict(residency="nonresident"), dict(nonresident_beneficiaries=[{"income": 1}] * 5), dict(payments={"35": 1}), dict(credits={"12": 1})):
            with self.assertRaises(ValueError, msg=str(bad)):
                compute_ne1041n(**{"reviewed": True, **bad})
        with self.assertRaises(ValueError):
            fiduciary_tax(-1)
