"""Post-1986 depreciation adjustment from an asset list (taxora/amt_depreciation.py).

Sources: 2025 i1065 Code A line 17a, 2025 i1120s line 15a, 2025 i6251 line 2l, and Publication 946
(2025) Tables A-1 to A-5 and A-14 to A-18. Assets are synthetic; the expected amounts are figured by
hand from the printed table percentages.
"""
import unittest
from decimal import Decimal as D

from taxora.amt_depreciation import (AmtDepreciationError, amt_rates, asset_adjustment,
                                     post1986_adjustment)


def asset(**kw):
    a = {"asset_id": "A1", "placed_in_service_year": 2023, "basis": "10000.00", "regular_method": "200DB",
         "recovery_years": 5, "convention": "half_year", "section_1250": False,
         "special_allowance": "not_eligible"}
    a.update(kw)
    return a


class Tables(unittest.TestCase):
    def test_columns_read_from_publication_946(self):
        self.assertEqual(amt_rates(5)[2], D("0.1785"))             # Table A-14, 5-year, year 3
        self.assertEqual(amt_rates(7, "mid_quarter_q4")[1], D("0.2085"))   # Table A-18, 7-year, year 2
        self.assertEqual(amt_rates(10, "mid_quarter_q1")[10], D("0.0109"))  # Table A-15, 10-year, year 11
        for convention in ("half_year", "mid_quarter_q1", "mid_quarter_q2", "mid_quarter_q3", "mid_quarter_q4"):
            for period in (3, 5, 7, 10):
                self.assertEqual(sum(amt_rates(period, convention)), 1)

    def test_other_periods_refused(self):
        with self.assertRaises(AmtDepreciationError):
            amt_rates(15)


class Adjustment(unittest.TestCase):
    def test_five_year_half_year_third_year(self):
        # Regular 19.20% of 10,000 = 1,920.00; AMT 17.85% = 1,785.00; adjustment 135.00.
        r = asset_adjustment(asset())
        self.assertEqual((r["recovery_year"], r["regular"], r["amt"], r["adjustment"]),
                         (3, D("1920.00"), D("1785.00"), D("135.00")))

    def test_seven_year_fourth_quarter_second_year(self):
        # Regular 27.55% of 20,000 = 5,510.00; AMT 20.85% = 4,170.00; adjustment 1,340.00.
        r = asset_adjustment(asset(placed_in_service_year=2024, basis="20000.00", recovery_years=7,
                                   convention="mid_quarter_q4"))
        self.assertEqual((r["regular"], r["amt"], r["adjustment"]), (D("5510.00"), D("4170.00"), D("1340.00")))

    def test_last_year_takes_the_rounding_and_can_be_negative(self):
        # 3-year half-year on 1,000.01: regular rows 333.30, 444.50, 148.10, 74.10 + 0.01;
        # AMT rows 250.00, 375.00, 250.00, 125.00 + 0.01; year 4 adjustment 74.11 - 125.01.
        r = asset_adjustment(asset(placed_in_service_year=2022, basis="1000.01", recovery_years=3))
        self.assertEqual((r["regular"], r["amt"], r["adjustment"]), (D("74.11"), D("125.01"), D("-50.90")))

    def test_fully_depreciated_property_is_zero(self):
        r = asset_adjustment(asset(placed_in_service_year=2019, recovery_years=3))
        self.assertEqual((r["regular"], r["amt"], r["adjustment"]), (D("0.00"), D("0.00"), D("0.00")))

    def test_property_not_refigured(self):
        for kw in ({"regular_method": "150DB", "recovery_years": 15}, {"regular_method": "SL"},
                   {"regular_method": "ADS"}, {"special_allowance": "claimed"},
                   {"special_allowance": "elected_out", "placed_in_service_year": 2020},
                   {"section_1250": True, "regular_method": "SL", "recovery_years": 39}):
            r = asset_adjustment(asset(**kw))
            self.assertEqual(r["adjustment"], D("0.00"), kw)
            self.assertIn("not refigured", r["reason"])

    def test_total_over_assets(self):
        out = post1986_adjustment([asset(), asset(asset_id="A2", special_allowance="claimed"),
                                   asset(asset_id="A3", placed_in_service_year=2022, basis="1000.01",
                                         recovery_years=3)])
        self.assertEqual(out["adjustment"], D("84.10"))           # 135.00 + 0 - 50.90
        self.assertEqual(out["regular"], D("1994.11"))            # 1,920.00 + 74.11
        self.assertEqual(out["amt"], D("1910.01"))                # 1,785.00 + 125.01

    def test_refusals(self):
        bad = (asset(placed_in_service_year=1998), asset(section_1250=True),
               asset(special_allowance="elected_out", placed_in_service_year=2015),
               asset(recovery_years=15), asset(placed_in_service_year=2026), asset(basis="-1"),
               asset(basis="1.005"), {"asset_id": "A1"})
        for a in bad:
            with self.assertRaises(AmtDepreciationError):
                asset_adjustment(a)
        for kw in ({"short_year": True}, {"disposals": True}):
            with self.assertRaises(AmtDepreciationError):
                post1986_adjustment([asset()], **kw)
        with self.assertRaises(AmtDepreciationError):
            post1986_adjustment([asset(), asset()])


if __name__ == "__main__":
    unittest.main()
