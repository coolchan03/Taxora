"""Hand-checked tests for Connecticut 2025 Form CT-6251 (taxora/state_ct_6251.py).

Source (data/ct-2025-sources-sha256.json): ct-6251_1225.pdf (amounts and rates quoted below).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ct_6251 import compute_ct6251


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CT6251Tests(unittest.TestCase):
    def test_resident_with_modifications(self):
        # 1 = 700,000, 2 = 20,000, 4 = 5,000 -> 5 = 715,000; 8 = 88,650; 9 = 22,162.50 -> 22,163; 10 = 65,937;
        # 11 = 649,063; 12 = 28% x 649,063 - 4,782 = 176,955.64 -> 176,956; 15 = 33,621.64 -> 33,622;
        # 16 = 39,325; 17 = 33,622; CT tax 30,000 -> 3,622. Schedule A: 100,000 / 715,000 = 0.1399 x 3,622 = 506.72
        # -> 507, limited to 400 paid -> 23 = 3,222.
        r = compute_ct6251(filing_status="single", lines={"1": "700000", "2": "20000", "4": "5000", "20": "30000"},
                           schedule_a={"53": "715000", "columns": [("100000", "400")]}, reviewed=True)
        self.assertEqual((r["5"], r["10"], r["11"], r["12"], r["15"], r["17"], r["21"], r["56_1"], r["58_1"], r["23"]),
                         (715000, 65937, 649063, 176956, 33622, 33622, 3622, D("0.1399"), 507, 3222))

    def test_part2_capital_gains_and_nonresident(self):
        # Joint, 5 = 400,000 (modification 10,000): 11 = 263,000. Part 2 with 100,000 of capital gains (13 = 15 =
        # 100,000), federal line 20 = 50,000: 29 = 163,000 x 26% = 42,380; 33 = 46,700; 35 = 46,700; 36 = 53,300;
        # 41 = 600,050 - 46,700 = 553,350; 42 = 53,300 x 15% = 7,995; 45 = 0; 50 = 50,375; 51 = 68,858; 12 = 50,375.
        # 15 = 9,571.25 -> 9,571; 16 = 22,000. Nonresident with 40% from Connecticut: 19 = 3,828.40 -> 3,828.
        r = compute_ct6251(filing_status="mfj", residency="nonresident", lines={"1": "390000", "2": "10000"},
                           federal_part3={"13": "100000", "14": "0", "15": "100000", "20": "50000", "27": "0"},
                           ct_source_amount="160000", reviewed=True)
        self.assertEqual((r["11"], r["30"], r["43"], r["50"], r["51"], r["12"], r["15"], r["18"], r["19"]),
                         (263000, 42380, 7995, 50375, 68858, 50375, 9571, D("0.4000"), 3828))

    def test_below_exemption_and_refusals(self):
        r = compute_ct6251(filing_status="mfs", lines={"1": "60000"}, reviewed=True)
        self.assertEqual((r["11"], r["23"]), (0, 0))
        for kw in (dict(reviewed=False), dict(under_24=True), dict(form_2555=True), dict(filing_status="x"),
                   dict(lines={"3": "1"}), dict(residency="nonresident", lines={"1": "500000"},
                                                schedule_a={"53": "1", "columns": [("1", "1")]})):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compute_ct6251(**dict(dict(filing_status="single", reviewed=True), **kw))
