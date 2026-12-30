"""2024 Form 8995-A, hand-checked against f8995a--2024.pdf and f8995aa--2024.pdf."""
import unittest

from taxora.form1040_from_data import form1040_from_data
from taxora.form8995a import Form8995AError, form8995a


def one(ti, status="single", sstb=False, year=2024):
    return form8995a(trades=[{"qbi": "100000", "w2": "20000", "ubia": "0", "sstb": sstb}],
                     taxable_income=ti, filing_status=status, reit_ptp="0", reit_ptp_carryforward="0",
                     net_capital_gain_and_qualified_dividends="0", dpad="0", tax_year=year)


class Form8995A2024(unittest.TestCase):
    def test_phase_in(self):
        # Line 3 = 20,000; line 10 = 50% x 20,000 = 10,000. Taxable 216,950: line 24 = 25,000/50,000,
        # line 25 = 5,000, line 26 = 15,000.
        r = one("216950")
        self.assertEqual((r["components"][0]["12"], r["lines"]["39"]), ("15000.00", "15000.00"))

    def test_mfj_threshold_and_full_limit(self):
        self.assertEqual(one("383900", "mfj")["lines"]["39"], "20000.00")
        self.assertEqual(one("241950")["lines"]["39"], "10000.00")

    def test_sstb_above_range_gets_nothing(self):
        self.assertEqual(one("241950", sstb=True)["lines"]["39"], "0.00")

    def test_2026_is_provisional_not_final(self):
        result = one("300000", year=2026)
        self.assertTrue(result["provisional_2026"])
        self.assertEqual(result["tax_year"], 2026)
        self.assertEqual(result["rules_tax_year"], 2025)
        self.assertFalse(result["can_file"])
        self.assertFalse(result["can_efile"])

    def test_in_2024_return(self):
        lines = {k: "0" for k in ("2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}
        lines.update({"1z": "231550", "12e": "14600"})
        out = form1040_from_data(filing_status="single", lines=lines, itemized=False, tax_year=2024,
                                 qbi={"trades": [{"qbi": "100000", "w2": "20000", "ubia": "0", "sstb": False}]})
        # Taxable income before the deduction 231,550 - 14,600 = 216,950.
        self.assertEqual(out["form1040"]["13a"], "15000.00")
