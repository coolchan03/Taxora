"""Form 8978 Part III line 17 interest (synthetic facts; 2024 Instructions for Form 8978, line 17).

Hand checks: daily compounding (1 + r/365)^days - 1 with r = short-term rate + 5 points for an audit
and + 3 points for an AAR.
"""
from decimal import Decimal as D
import unittest

from taxora.form8978_interest import compute
from taxora.individual_payroll import WorkpaperError

RATES = [{"quarter_start": "2025-04-01", "percent": "4", "ruling": "Rev. Rul. 2025-07"}]


def q(filing="audit", **year):
    y = {"column": "a", "tax_year": 2024, "due_date": "2025-03-31", "extended_due_date": None,
         "line13": "1000.00", "line15": "0.00"}
    y.update(year)
    return {"filing": filing, "payment_date": "2025-06-30", "years": [y], "short_term_rates": RATES,
            "source_id": "rates-2025", "reviewed": True}


class Line17(unittest.TestCase):
    def test_audit_rate_is_short_term_plus_5(self):
        # 1,000 x ((1 + 0.09/365)^91 - 1) = 22.689...
        r = compute(q())
        self.assertEqual(r["columns"]["a"]["line17"], D("22.69"))
        self.assertEqual(r["line18"], D("22.69"))

    def test_aar_rate_is_short_term_plus_3(self):
        # 1,000 x ((1 + 0.07/365)^91 - 1) = 17.603...
        self.assertEqual(compute(q("aar"))["line18"], D("17.60"))

    def test_no_interest_on_a_decrease(self):
        r = compute(q(line13="-500.00"))
        self.assertEqual(r["line18"], D("0.00"))
        self.assertTrue(r["columns"]["a"]["no_interest_on_decrease"])

    def test_penalties_from_the_extended_due_date(self):
        # 200 x ((1 + 0.09/365)^30 - 1) = 1.4824... from May 31 to June 30
        r = compute(q(line13="0.00", line15="200.00", extended_due_date="2025-05-31"))
        self.assertEqual(r["columns"]["a"]["interest_on_penalties"], D("1.48"))

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "short-term|rate"):
            compute(q(due_date="2024-12-31"))          # no rate for the quarter from January 1, 2025
        with self.assertRaisesRegex(WorkpaperError, "audit or aar"):
            compute(q("push-out"))
        bad = q()
        bad["years"].append(dict(bad["years"][0]))
        with self.assertRaisesRegex(WorkpaperError, "its own column"):
            compute(bad)


if __name__ == "__main__":
    unittest.main()
