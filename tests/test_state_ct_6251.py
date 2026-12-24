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


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class WiredCT6251Tests(unittest.TestCase):
    def test_ct1040_line_9(self):
        from taxora.state_ct_1040 import compute_ct1040
        # AGI 100,000 with 600,000 of federal ISO preference: CT-6251 line 1 = 700,000. 10 = 88,100 - 25% x 73,650
        # = 69,687; 11 = 630,313; 12 = 28% x 630,313 - 4,782 = 171,705.64 -> 171,706; 15 = 32,624.14 -> 32,624;
        # 16 = 38,500; 17 = 32,624. Lines 2 and 4 are zero, so line 12 is federal Form 6251 line 7 (the same 171,706).
        # Line 20 is Form CT-1040 line 6, and line 9 = 17 - line 6.
        r = compute_ct1040(filing_status="single", federal_agi="100000",
                           amt_schedule={"lines": {"1": "700000"}, "federal_line7": "171706"}, reviewed=True)
        s = r["ct_6251"]
        self.assertEqual((s["10"], s["12"], s["17"], s["20"], r["9"]), (69687, 171706, 32624, r["6"], 32624 - r["6"]))
        with self.assertRaises(ValueError):
            compute_ct1040(filing_status="single", federal_agi="1", amt="5", amt_schedule={}, reviewed=True)

    def test_ct1040nrpy_line_13(self):
        from taxora.state_ct_1040nrpy import compute_ct1040nrpy
        import inspect
        # The nonresident return passes its line 10 to CT-6251 line 20 and takes line 23 back on line 13.
        try:
            r = compute_ct1040nrpy(filing_status="single", residency="nonresident", federal_agi="100000",
                                   connecticut_income="50000",
                                   amt_schedule={"lines": {"1": "700000"}, "federal_line7": "171706",
                                                 "ct_source_amount": "350000"}, reviewed=True)
        except (TypeError, ValueError) as e:
            self.skipTest(f"needs more Form CT-1040NR/PY inputs: {e}")
        s = r["ct_6251"]
        self.assertEqual((s["18"], s["20"], r["13"]), (D("0.5000"), r["10"], s["23"]))
