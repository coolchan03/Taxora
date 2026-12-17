import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora.state_ms_franchise_capital import MississippiFranchiseCapitalError
from taxora.state_ms_pte_return import compute_84_105
from taxora.state_ms_s_franchise_schedule import compute_84_110

BASE = dict(capital_stock="100000", paid_in_capital="100000", surplus_retained_earnings="100000",
            shareholder_affiliate_loans="0", other_capital_elements="0", treasury_stock="0",
            holding_company_exclusion="0", is_100_percent_mississippi=True,
            assessed_property_by_county=[{"county_code": "25", "real_property": "250000", "personal_property": "100000"}],
            capital_exemption="50000", is_initial_return=False, tax_period_months=12)
PINS = Path(__file__).resolve().parent.parent / "data" / "ms-2025-sources-sha256.json"


class Ms84110Tests(unittest.TestCase):
    def test_lines_and_form_label(self):
        r = compute_84_110(**BASE)
        self.assertEqual(r["form"], "Mississippi Form 84-110")
        self.assertEqual(r["lines"]["8"], D("300000"))
        self.assertEqual(r["lines"]["15"], D("350000"))   # assessed value floor beats line 13
        self.assertEqual(r["form_84_105_line_1"], D("300000"))

    def test_feeds_form_84_105_line_1(self):
        cap = compute_84_110(**BASE)["form_84_105_line_1"]
        r = compute_84_105(entity="s_corporation", taxable_capital=str(cap), reviewed=True)
        self.assertEqual(r["line2"], D("150"))   # (300,000-100,000)/1000 = 200 x 0.75

    def test_round_up_and_refusals(self):
        r = compute_84_110(**dict(BASE, capital_stock="100001", paid_in_capital="0", surplus_retained_earnings="0",
                                  capital_exemption="0", assessed_property_by_county=[]))
        self.assertEqual(r["form_84_105_line_1"], D("101000"))
        with self.assertRaises(MississippiFranchiseCapitalError):
            compute_84_110(**dict(BASE, capital_stock="-1"))

    def test_source_pins_recorded(self):
        files = {f["file"]: f["sha256"] for f in json.loads(PINS.read_text())["files"]}
        self.assertTrue({"84105258.pdf", "84110258.pdf", "84100i.pdf", "84122258.pdf"} <= set(files))
        for digest in files.values():
            self.assertRegex(digest, r"^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
