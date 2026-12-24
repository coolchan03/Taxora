"""Hand-checked tests for Colorado 2025 DR 0105 (taxora/state_co_105.py).

Source (data/co-2025-sources-sha256.json): DR0105_2025.pdf, DR 0105 (09/03/25): lines 1-49 and Schedules B, E and F.
"""
import unittest

from taxora import release_scope
from taxora.state_co_105 import compute_co105

BASE = dict(federal_taxable_income="50000", modifications={"3": "2000", "6": "5000"},
            beneficiaries=[{"dni": "30000"}], fiduciary_dni="10000", reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CO105Tests(unittest.TestCase):
    def test_resident(self):
        # 8 = 2,000 - 5,000 = -3,000; the beneficiary holds 75% of DNI: 9 = -2,250, 10 = -750;
        # 11 = 50,000 - 750 = 49,250; 12 = 4.4% = 2,167; 1,000 withheld leaves 1,167 owed.
        r = compute_co105(**BASE, payments={"24": "1000"})
        self.assertEqual((r["8"], r["9"], r["10"], r["11"], r["12"], r["46"], r["47"]),
                         (-3000, -2250, -750, 49250, 2167, 1167, 0))
        self.assertEqual(compute_co105(**BASE, payments={"23": "3000", "48": "500"})["49"], 333)

    def test_nonresident_schedule_e(self):
        # Federal 60,000 - 10,000 = 50,000, Colorado 30,000 - 4,000 = 26,000; line 10 (-750) in both: 49,250 and
        # 25,250; ratio 51.2690%; tentative 2,167 x 51.2690% = 1,111.
        r = compute_co105(**dict(BASE, residency="nonresident",
                                 schedule_e={"income": ("60000", "30000"), "deductions": ("10000", "4000")}))
        self.assertEqual((r["E5"], r["E5_co"], str(r["E6"]), r["E8"], r["12"]), (49250, 25250, "51.2690", 1111, 1111))

    def test_schedule_f(self):
        # 70,000 - 750 = 69,250; 3.47% = 2,402.98 -> 2,403; less the 2,167 normal tax: AMT 236.
        r = compute_co105(**BASE, schedule_f={"1": "70000"})
        self.assertEqual((r["F4"], r["13"], r["14"]), (2403, 236, 2403))

    def test_credit_limit_and_refusals(self):
        r = compute_co105(**BASE, credits={"15": "5000"})
        self.assertEqual((r["19"], r["20"]), (2167, 0))
        for kw in (dict(reviewed=False), dict(residency="nonresident"), dict(schedule_e={"income": ("1", "1")}),
                   dict(payments={"48": "1"})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_co105(**dict(BASE, **kw))
