"""Hand-checked tests for Arkansas 2025 Forms AR1002F and AR1002NR (taxora/state_ar_1002.py).

Sources (data/ar-2025-sources-sha256.json): AR1002F_FI_2025_1.pdf, AR1002NR_FI_2025_1.pdf, FiduciaryTaxInstructions_2025.pdf
and TaxTables_FI_2025.pdf (Regular Tax Table rows quoted below).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AR1002Tests(unittest.TestCase):
    def test_resident_trust(self):
        from taxora.state_ar_1002 import compute_ar1002
        # Interest 50,000, fiduciary fees 2,000, 10,000 distributed: 17 = 48,000; 19 = 38,000; 21 = 38,000 - 2,470
        # = 35,530; table row 35,500-35,600 = 966; 26 = 966 - 29 = 937 = 26B; payments 800 -> 37 = 137.
        r = compute_ar1002(lines={"1": "50000", "13": "2000", "18": "10000"}, withholding="500",
                           estimated_payments="300", reviewed=True)
        self.assertEqual((r["17b"], r["19b"], r["21"], r["22"], r["26"], r["26B"], r["31"], r["37"], r["38C"]),
                         (48000, 38000, 35530, 966, 937, 937, 800, 137, 137))

    def test_schedule_a_and_refund(self):
        from taxora.state_ar_1002 import compute_ar1002
        # Schedule A: long-term gain 40,000 -> 7a 40,000; 8 = 50% = 20,000; short-term gain 1,000; 12 = 21,000 = line 4.
        # With interest 11,500: 19 = 32,500; 21 = 30,030; row 30,000-30,100 = 752; 26 = 723. Payments 1,000:
        # 34 = 277; 77 applied to 2026; 36 = 200.
        r = compute_ar1002(lines={"1": "11500"}, schedule_a_lines={"1": "40000", "9": "1000"}, withholding="1000",
                           apply_to_2026="77", reviewed=True)
        a = r["schedule_a"]
        self.assertEqual((a["7aa"], a["8a"], a["12a"], a["12b"], r["4b"], r["21"], r["22"], r["26"]),
                         (40000, 20000, 21000, 21000, 21000, 30030, 752, 723))
        self.assertEqual((r["34"], r["36"], r["37"]), (277, 200, 0))

    def test_schedule_a_limits(self):
        from taxora.state_ar_1002 import schedule_a
        # A long-term loss of 10,000 is limited to 3,000; a 30,000,000 gain is capped at 10,000,000 before the 50%.
        loss = schedule_a({"1": "-10000"})
        big = schedule_a({"1": {"a": "30000000", "b": "0"}})
        self.assertEqual((loss["8a"], loss["12a"], big["7ba"], big["8a"], big["12b"]), (-10000, -3000, 10000000, 5000000, 0))
        with self.assertRaises(ValueError):
            schedule_a({"4": "100", "9": "100"})

    def test_nonresident_apportionment(self):
        from taxora.state_ar_1002 import compute_ar1002
        # Column A: interest 82,470 and rents 40,000; column B: the rents only. 21 = 122,470 - 2,470 = 120,000 (column A);
        # 22 = 3,809 + 3.9% x 20,000 = 4,589; 26 = 4,560; 26C = 40,000 / 122,470 = 0.326611; 26D = 1,489.35 -> 1,489.
        r = compute_ar1002(form="AR1002NR", lines={"1": {"a": "82470", "b": "0"}, "5": "40000"}, reviewed=True)
        self.assertEqual((r["21"], r["22"], r["26"], r["26C"], r["26D"], r["26F"], r["37"]),
                         (120000, 4589, 4560, D("0.326611"), 1489, 1489, 1489))
        with self.assertRaises(ValueError):
            compute_ar1002(form="AR1002NR", lines={"5": {"a": "-100", "b": "50"}}, reviewed=True)
        with self.assertRaises(ValueError):
            compute_ar1002(lines={"4": "1"}, schedule_a_lines={}, reviewed=True)
        with self.assertRaises(ValueError):
            compute_ar1002(lines={"19": "1"}, reviewed=True)
