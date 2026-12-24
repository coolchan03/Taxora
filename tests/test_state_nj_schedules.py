"""Hand-checked tests for the New Jersey 2025 shared schedules (taxora/state_nj_schedules.py).

Sources (data/nj-2025-sources-sha256.json): resbus2-2025.pdf (NJ-BUS-2 lines 6-12),
schedulenjdop-wcc-2025.pdf (NJ-DOP line 4; NJ-WWC lines 2-5).
"""
import unittest

from taxora import release_scope
from taxora.state_nj_schedules import business_schedules, caregiver_credit, dispositions


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class NJSchedulesTests(unittest.TestCase):
    def test_bus2(self):
        # Business 30,000, partnership loss -10,000, rents 5,000, 2024 carryforward 2,000.
        # 6a = 35,000 (losses enter zero); 6b = 30,000 - 10,000 + 5,000 - 2,000 = 23,000;
        # 9 = 35,000 - 23,000 = 12,000; 11 = 50% = 6,000; 12 = 0.
        w = business_schedules("NJ-1040", {"1": 30000, "2": "-10000", "4": 5000, "5": 2000})
        self.assertEqual((w["w7"], w["w8"], w["w9"], w["w11"], w["w12"]), (35000, 23000, 12000, 6000, 0))
        # A net loss on 6b: line 8 is zero and line 12 carries the loss to 2026.
        w = business_schedules("NJ-1040", {"1": 1000, "2": "-5000"})
        self.assertEqual((w["w8"], w["w9"], w["w11"], w["w12"]), (0, 1000, 500, 4000))

    def test_dop_loss_enters_zero(self):
        self.assertEqual(dispositions("NJ-1040", {"1": "-3000", "2": 1000})["4"], 0)
        self.assertEqual(dispositions("NJ-1040", {"1": 3000, "2": 1000, "3": 500})["4"], 4500)

    def test_wwc(self):
        self.assertEqual(caregiver_credit("NJ-1040", {"1": 2000})["5"], 675)       # lesser of line 1 or 675
        self.assertEqual(caregiver_credit("NJ-1040", {"1": 500, "4": 40})["5"], 200)
        with self.assertRaises(ValueError):
            caregiver_credit("NJ-1040", {"1": 500, "4": 120})
