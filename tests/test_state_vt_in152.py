"""Vermont 2025 Worksheet IN-152 (underpayment of estimated tax): official pinned source and hand-worked cases."""
import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

from taxora import release_scope
from taxora.state_vt_in152 import compute_in152

ROOT = Path(__file__).resolve().parents[1]
BASE = dict(tax_minus_credits="20000", withholding_total="10000", prior_year_tax_minus_credits="18000",
            estimated_payments=["0", "1000", "1000", "1000"], reviewed=True)


class SwitchOffTests(unittest.TestCase):
    def test_refused_when_off(self):
        with mock.patch.dict("os.environ", {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "not active"):
                compute_in152(**BASE)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class VermontIn152Tests(unittest.TestCase):
    def test_pin_names_the_official_worksheet(self):
        pins = json.loads((ROOT / "data" / "vt-2025-sources-sha256.json").read_text(encoding="utf-8"))["files"]
        row = {r["file"]: r for r in pins}["IN-152-2025.pdf"]
        self.assertTrue(row["url"].startswith("https://tax.vermont.gov/"))

    def test_hand_worked_underpayment_interest_and_penalty(self):
        # 20,000 x 90% = 18,000 annual payment; 25% = 4,500 a quarter. Withholding 10,000 x 25% = 2,500 a quarter.
        # Estimated payments 0, 1,000, 1,000, 1,000 leave underpayments of 2,000, 1,000, 1,000 and 1,000.
        # Each column ends April 15, 2026: 261/200/108 days in 2025 and 104/104/104/90 days in 2026.
        # Q1: 261/365 x 8.50% x 2,000 = 121.56; 104/365 x 7.75% x 2,000 = 44.16; penalty 12 x 1% x 2,000 = 240.00
        # Q2: 200/365 x 8.50% x 1,000 = 46.58; 104/365 x 7.75% x 1,000 = 22.08; penalty 10 x 1% x 1,000 = 100.00
        # Q3: 108/365 x 8.50% x 1,000 = 25.15; 104/365 x 7.75% x 1,000 = 22.08; penalty 7 x 1% x 1,000 = 70.00
        # Q4: 0 days in 2025; 90/365 x 7.75% x 1,000 = 19.11; penalty 3 x 1% x 1,000 = 30.00
        r = compute_in152(**BASE)
        self.assertEqual((r["1"], r["2"], r["3"], r["4"], r["5a"]), (D("18000.00"), D("18000.00"), D("18000.00"),
                                                                     D("4500.00"), D("2500.00")))
        self.assertEqual([c["line5c"] for c in r["columns"]], [D("2500.00"), D("3500.00"), D("3500.00"), D("3500.00")])
        self.assertEqual([c["line6"] for c in r["columns"]], [D("2000.00"), D("1000.00"), D("1000.00"), D("1000.00")])
        self.assertEqual([c["line8a"] for c in r["columns"]], [261, 200, 108, 0])
        self.assertEqual([c["line8b"] for c in r["columns"]], [104, 104, 104, 90])
        self.assertEqual([c["line9a"] for c in r["columns"]], [D("121.56"), D("46.58"), D("25.15"), D("0.00")])
        self.assertEqual([c["line9b"] for c in r["columns"]], [D("44.16"), D("22.08"), D("22.08"), D("19.11")])
        self.assertEqual([c["line12"] for c in r["columns"]], [12, 10, 7, 3])
        self.assertEqual([c["line13"] for c in r["columns"]], [D("240.00"), D("100.00"), D("70.00"), D("30.00")])
        self.assertEqual((r["11"], r["14"], r["15"]), (D("300.72"), D("440.00"), D("740.72")))
        self.assertFalse(r["de_minimis"])

    def test_prior_year_lesser_and_missing_prior_year(self):
        r = compute_in152(**{**BASE, "prior_year_tax_minus_credits": "15000"})
        self.assertEqual((r["2"], r["3"], r["4"]), (D("15000.00"), D("15000.00"), D("3750.00")))
        r = compute_in152(**{**BASE, "prior_year_tax_minus_credits": None})
        self.assertEqual(r["3"], D("18000.00"))
        self.assertNotIn("2", r)
        r = compute_in152(**{**BASE, "prior_year_tax_minus_credits": "25000"})
        self.assertEqual(r["3"], D("18000.00"))          # line 1 is smaller

    def test_de_minimis_under_500(self):
        r = compute_in152(tax_minus_credits="10000", withholding_total="9700", prior_year_tax_minus_credits="9000",
                          reviewed=True)
        self.assertTrue(r["de_minimis"])
        self.assertEqual((r["11"], r["14"], r["15"]), (D("0.00"), D("0.00"), D("0.00")))

    def test_excess_withholding_carries_to_the_next_quarter(self):
        r = compute_in152(tax_minus_credits="20000", withholding_total="20000", prior_year_tax_minus_credits="18000",
                          estimated_payments=["0", "0", "0", "0"], reviewed=True)
        self.assertEqual([c["line5a"] for c in r["columns"]], [D("5000.00")] * 4)
        self.assertEqual([c["line5c"] for c in r["columns"]], [D("4500.00")] * 4)
        self.assertEqual(r["15"], D("0.00"))

    def test_payment_date_and_partial_month(self):
        r = compute_in152(**{**BASE, "payment_dates": {"q1": "2025-07-01"}})
        q1 = r["columns"][0]
        self.assertEqual((q1["line7"], q1["line8a"], q1["line8b"]), ("2025-07-01", 77, 0))
        self.assertEqual(q1["line9a"], D("35.86"))       # 77/365 x 8.5% x 2,000 = 35.855 -> 35.86
        self.assertEqual((q1["line12"], q1["line13"]), (3, D("60.00")))   # April 15 to July 1 is part of a 3rd month

    def test_refusals(self):
        for bad in (dict(reviewed=False), dict(tax_minus_credits="-1"), dict(withholding_total="-1"),
                    dict(estimated_payments=["1", "2", "3"]), dict(estimated_payments={"q1": "1", "q5": "2"}),
                    dict(payment_dates={"q1": "not-a-date"}), dict(payment_dates={"q1": "2025-04-14"}),
                    dict(prior_year_tax_minus_credits="-1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compute_in152(**{**BASE, **bad})


if __name__ == "__main__":
    unittest.main()
