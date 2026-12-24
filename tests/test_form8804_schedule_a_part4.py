"""Schedule A (Form 8804) 2025 Part IV adjusted seasonal method (synthetic)."""
import unittest

from taxora.form8804_schedule_a_part4 import adjusted_seasonal
from taxora.individual_payroll import WorkpaperError, digest


def prior(*, months=None, year=None):
    months = months or ["250.00", "400.00", "650.00", "900.00"]
    year = year or ["300.00", "500.00", "750.00", "1000.00"]
    return {"period_ecti": list(months), "full_year_cumulative": list(year)}


def request(**over):
    q = {
        "tax_year": 2025,
        "line_1_form_8804_line_5f": "40000.00",
        "prior_years": [prior(), prior(), prior()],
        "current_period_ecti": ["2500.00", "4000.00", "6500.00", "9000.00"],
        "extraordinary_items": ["0.00", "0.00", "0.00", "0.00"],
        "line_23_reductions": ["100.00", "100.00", "100.00", "100.00"],
        "corporate_share": ["0", "0", "0", "0"],
        "expanded_schedule_attached": False,
        "mixed_partner_statement_attached": False,
        "source_id": "ws-8804sa-part4",
        "reviewed": True,
    }
    q.update(over)
    return q


def run(q=None):
    q = request() if q is None else q
    return adjusted_seasonal(q, digest(q))


class PartIVTests(unittest.TestCase):
    def test_base_period_and_adjusted_seasonal_amount(self):
        out = run()
        # Each prior year: 250/1000, 400/1000, 650/1000, 900/1000; average is the same.
        self.assertEqual(out["17"], ["0.250000", "0.400000", "0.650000", "0.900000"])
        self.assertEqual(out["21"], ["0.250000", "0.400000", "0.650000", "0.900000"])
        # 2,500 / 0.25 = 10,000 in each column; line 24 = 9,900; 37% = 3,663.
        self.assertEqual(out["22a"], ["10000.00"] * 4)
        self.assertEqual(out["24"], ["9900.00"] * 4)
        self.assertEqual((out["25a"][0], out["25b"][0], out["25c"][0]),
                         ("3663.00", "0.00", "3663.00"))

    def test_installments_from_line_29_to_line_43(self):
        out = run()
        # Line 26a: first 4, 6 and 9 months over the entire year: 300/1000, 500/1000, 750/1000.
        # Each prior year is the same, so line 28 is the same; line 29 = 3,663 x 0.3, 0.5, 0.75 and 3,663.
        self.assertEqual(out["26a"], ["0.300000", "0.500000", "0.750000"])
        self.assertEqual(out["26b"], ["0.300000", "0.500000", "0.750000"])
        self.assertEqual(out["28"], ["0.300000", "0.500000", "0.750000"])
        self.assertEqual(out["29"], ["1098.90", "1831.50", "2747.25", "3663.00"])
        self.assertEqual(out["40"], ["10000.00"] * 4)
        self.assertEqual(out["43"], ["1098.90", "732.60", "915.75", "915.75"])
        self.assertEqual(out["line_43"], out["43"])
        # The installments can feed the main Schedule A Part III calculation.
        self.assertTrue(out["review"][0].startswith("Check the adjusted seasonal"))

    def test_extraordinary_items_add_to_the_period(self):
        out = run(request(extraordinary_items=["500.00", "0.00", "0.00", "0.00"]))
        # Column (a): 10,000 + 500 = 10,500; minus 100 = 10,400; x 37% = 3,848.
        self.assertEqual((out["22b"][0], out["22c"][0], out["24"][0], out["25c"][0]),
                         ("500.00", "10500.00", "10400.00", "3848.00"))
        out = run(request(extraordinary_items=["-500.00", "0.00", "0.00", "0.00"]))
        self.assertEqual((out["22c"][0], out["24"][0], out["25c"][0]),
                         ("9500.00", "9400.00", "3478.00"))

    def test_mixed_corporate_and_non_corporate_partners(self):
        # Column (b) 25% corporate: line 24 9,900 -> corporate 2,475, non-corporate 7,425.
        # 7,425 x 37% = 2,747.25; 2,475 x 21% = 519.75; total 3,267.00.
        q = request(corporate_share=["0", "0.25", "0", "0"], mixed_partner_statement_attached=True)
        out = run(q)
        self.assertEqual((out["25a"][1], out["25b"][1], out["25c"][1]),
                         ("2747.25", "519.75", "3267.00"))
        self.assertTrue(any("Mixed corporate" in r for r in out["review"]))
        with self.assertRaisesRegex(WorkpaperError, "Mixed"):
            run(request(corporate_share=["0", "0.25", "0", "0"], mixed_partner_statement_attached=False))

    def test_all_corporate_partners(self):
        out = run(request(corporate_share=["1", "1", "1", "1"]))
        # 9,900 x 21% = 2,079.00.
        self.assertEqual((out["25a"][0], out["25b"][0], out["25c"][0]),
                         ("0.00", "2079.00", "2079.00"))

    def test_refusals(self):
        for kw in (dict(tax_year=2024),
                   dict(expanded_schedule_attached=True),
                   dict(prior_years=[prior()] * 2),
                   dict(prior_years=[prior(year=["300.00", "500.00", "750.00", "0.00"])] * 3),
                   dict(prior_years=[prior(months=["1100.00", "400.00", "650.00", "900.00"])] * 3),
                   dict(current_period_ecti=["2500.00"]),
                   dict(extraordinary_items=["0.00"]),
                   dict(line_23_reductions=["-1.00", "0.00", "0.00", "0.00"]),
                   dict(corporate_share=["0", "1.1", "0", "0"]),
                   dict(corporate_share=["0", "0.25"]),
                   dict(reviewed=False)):
            q = request(**kw)
            with self.subTest(kw=kw), self.assertRaises(WorkpaperError):
                adjusted_seasonal(q, digest(q))
        q = request()
        with self.assertRaises(WorkpaperError):
            adjusted_seasonal(q, "0" * 64)


if __name__ == "__main__":
    unittest.main()
