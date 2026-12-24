"""Hand-checked tests for Connecticut 2025 Form CT-2210 (taxora/state_ct_2210.py).

Source (data/ct-2025-sources-sha256.json): ct-2210_1225.pdf.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class CT2210Tests(unittest.TestCase):
    def test_regular_installments(self):
        from taxora.state_ct_2210 import compute_ct2210
        # Tax 10,000, withholding 4,000, 2024 tax 8,000: 2 = 9,000; 6 = 8,000; 7 = 4,000. Line 10 = 2,000, 4,000,
        # 6,000, 8,000; withholding spread 1,000 a quarter; 16 = 1,000, 2,000, 3,000, 4,000 with no estimates.
        # Interest at 1% a month: A 2 months = 20; B 3 = 60; C 4 = 120; D 3 = 120; total 320.
        r = compute_ct2210(line1="10000", withholding="4000", prior_year_tax="8000")
        self.assertEqual((r["2"], r["6"], r["7"], r["10B"], r["11bB"], r["16A"], r["16D"]), (9000, 8000, 4000, 4000, 2000, 1000, 4000))
        self.assertEqual((r["17A"], r["17B"], r["17C"], r["17D"], r["17"]), (20, 60, 120, 120, 320))
        # 500 paid late in the first month of Worksheet A: 10.00 + 5.00 = 15; filed and paid by January 31: no D.
        r = compute_ct2210(line1="10000", withholding="4000", prior_year_tax="8000", late_payments={"A": ["500"]},
                           paid_by_january_31=True)
        self.assertEqual((r["BA1"], r["BA2"], r["17A"], r["17D"], r["17"]), (D("10.00"), D("5.00"), 15, 0, 195))

    def test_farmer_and_thresholds(self):
        from taxora.state_ct_2210 import compute_ct2210
        # Farmer: 2 = 66 2/3% of 9,000 = 6,000; only column D; 6,000 x 3% = 180.
        r = compute_ct2210(line1="9000", farmer=True)
        self.assertEqual((r["2"], r["10A"], r["10D"], r["17D"], r["17"]), (6000, 0, 6000, 180, 180))
        # Under $1,000 after withholding, or required payment covered: no interest.
        self.assertEqual(compute_ct2210(line1="10000", withholding="9100")["interest"], 0)
        self.assertEqual(compute_ct2210(line1="10000", withholding="5000", prior_year_tax="5000")["interest"], 0)
        with self.assertRaises(ValueError):
            compute_ct2210(line1="10000", no_2024_liability=True)

    def test_ct1040_line_29(self):
        from taxora.state_ct_1040 import compute_ct1040
        r = compute_ct1040(filing_status="single", federal_agi="200000", withholding="2000",
                           ct2210={"prior_year_tax": "100000"}, reviewed=True)
        s = r["ct_2210"]
        six = (r["14"] * D("0.9")).quantize(D(1))
        self.assertEqual((s["1"], s["3"], s["6"]), (r["14"], 2000, six))
        self.assertEqual(r["29"], s["17"])
        self.assertGreater(s["17"], 0)
        with self.assertRaises(ValueError):
            compute_ct1040(filing_status="single", federal_agi="200000", underpayment_interest="5", ct2210={},
                           reviewed=True)

    def test_ct1040nrpy_line_31(self):
        from taxora.state_ct_1040nrpy import compute_ct1040nrpy
        r = compute_ct1040nrpy(filing_status="single", residency="nonresident", federal_agi="200000",
                               connecticut_income="200000", ct2210={}, reviewed=True)
        s = r["ct_2210"]
        self.assertEqual((s["1"], s["6"], r["31"]), (r["16"], (r["16"] * D("0.9")).quantize(D(1)), s["17"]))
        self.assertGreater(r["31"], 0)
