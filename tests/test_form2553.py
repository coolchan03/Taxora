"""Form 2553 timing, consents, natural business year and ownership tax year (synthetic; i2553 December 2020,
Rev. Proc. 2006-46 sections 5.07 and 5.08)."""
import json
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from taxora import form2553
from taxora.diagnostics import DiagnosticError
from taxora.form2553 import consents, deadline, natural_business_year, ownership_tax_year, timing


class Deadline(unittest.TestCase):
    def test_two_months_and_fifteen_days(self):
        # Jan 1: the 2-month period ends Feb 28 (the day before Mar 1), plus 15 days.
        self.assertEqual(deadline("2025-01-01"), date(2025, 3, 15))
        self.assertEqual(deadline("2024-01-01"), date(2024, 3, 15))      # Feb 29 + 15
        self.assertEqual(deadline("2025-01-07"), date(2025, 3, 21))      # Mar 6 + 15
        self.assertEqual(deadline("2025-12-30"), date(2026, 3, 15))      # no Feb 30: last day of February
        self.assertEqual(deadline("2025-07-01"), date(2025, 9, 15))

    def test_timing(self):
        t = timing(effective_date="2025-01-01", filed_on="2025-03-15", tax_year_ends="2025-12-31")
        self.assertTrue(t["timely"])
        t = timing(effective_date="2025-01-01", filed_on="2025-03-17", tax_year_ends="2025-12-31")
        self.assertFalse(t["timely"])
        self.assertTrue(t["within_late_relief_window"])
        self.assertIsNotNone(t["next_tax_year_note"])
        self.assertEqual(t["late_relief_window_ends"], "2028-03-16")     # 3 years and 75 days
        self.assertTrue(timing(effective_date="2026-01-01", filed_on="2025-11-01",
                               tax_year_ends="2026-12-31")["timely"])  # during the preceding year


class Consents(unittest.TestCase):
    def test_who_consents(self):
        holdings = {"A": [{"from": "2020-01-01", "to": None}],
                    "B": [{"from": "2020-01-01", "to": "2025-02-01"}],
                    "C": [{"from": "2025-02-02", "to": None}]}
        late = consents(effective_date="2025-01-01", filed_on="2025-03-01", holdings=holdings)
        self.assertEqual(late["must_consent"], ["A", "B", "C"])         # B was a shareholder after item E
        early = consents(effective_date="2026-01-01", filed_on="2025-03-01", holdings=holdings)
        self.assertEqual(early["must_consent"], ["A", "C"])             # only those holding on the filing day


def months(values, start=(2022, 2)):
    y, m = start
    out = []
    for v in values:
        out.append({"month": f"{y:04d}-{m:02d}", "amount": str(v)})
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


class NaturalBusinessYear(unittest.TestCase):
    def test_twenty_five_percent(self):
        # 47 months ending December 2025 (from February 2022); November and December carry 30 of each 100.
        vals = [15 if (2 + i) % 12 in (11, 0) else 7 for i in range(47)]
        r = natural_business_year(months(vals), requested_year_end_month=12)
        self.assertTrue(r["meets_25_percent_test"])
        self.assertEqual(r["percentages"], [D("30.00")] * 3)
        self.assertTrue(r["natural_business_year"])
        flat = natural_business_year(months([10] * 47), requested_year_end_month=12)
        self.assertFalse(flat["meets_25_percent_test"])                 # 2 of 12 months is 16.67%
        with self.assertRaises(DiagnosticError):
            natural_business_year(months([10] * 46), requested_year_end_month=11)
        with self.assertRaises(DiagnosticError):
            natural_business_year(months(vals), requested_year_end_month=6)

    def test_a_better_year_end_disqualifies(self):
        # December qualifies at 30%; October-November have more (two 20-unit months), so October ends higher.
        vals = []
        for i in range(47):
            mon = (2 + i - 1) % 12 + 1
            vals.append({10: 20, 11: 20, 12: 10}.get(mon, 50 / 9))
        r = natural_business_year(months([round(v, 2) for v in vals]), requested_year_end_month=12)
        self.assertTrue(r["meets_25_percent_test"])
        self.assertIn(11, [o["year_end_month"] for o in r["other_qualifying_year_ends"]])
        self.assertFalse(r["natural_business_year"])


class OwnershipYear(unittest.TestCase):
    def test_more_than_half(self):
        r = ownership_tax_year({"A": {"shares": 51, "tax_year_end_month": 6, "disregarded_exempt": False},
                                "B": {"shares": 49, "tax_year_end_month": 12, "disregarded_exempt": False}})
        self.assertEqual(r["ownership_tax_year_end_month"], 6)
        r = ownership_tax_year({"A": {"shares": 50, "tax_year_end_month": 6, "disregarded_exempt": False},
                                "B": {"shares": 50, "tax_year_end_month": 12, "disregarded_exempt": False}})
        self.assertIsNone(r["ownership_tax_year_end_month"])


class Pins(unittest.TestCase):
    def test_sources(self):
        data = Path(__file__).resolve().parents[1] / "data" / "irs-niche-2025-pdf-sha256.json"
        pins = {i["file"]: i["sha256"] for i in json.loads(data.read_text())["files"]}
        for name, digest in form2553.SOURCES.items():
            self.assertEqual(pins[name], digest)


if __name__ == "__main__":
    unittest.main()
