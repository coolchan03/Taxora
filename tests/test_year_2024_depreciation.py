"""2024 Section 4562 listed property, amortization and Form 4797 Part III rules (synthetic).

Sources downloaded to references/federal/irs/2024/:
- f4562--2024.pdf / i4562--2024.pdf (2024 section 179 limits, 60% bonus, Part V Tables 1-4)
- rp-24-13.pdf (Rev. Proc. 2024-13: 2024 first-year auto limits $20,400 with / $12,400 without)
- f4797--2024.pdf (identical Part III/IV captions to 2025)
"""
import unittest

from taxora.form4562_listed_property import passenger_limit, section_a, section_a_later
from taxora.form4562_amortization import part_vi, section_c
from taxora.form4797_part3 import calculate, render_text
from taxora.individual_payroll import WorkpaperError, digest
from taxora.diagnostics import DiagnosticError


def asset(**over):
    a = dict(description="Sedan", placed_in_service="2024-03-01", business_investment_pct="100",
             qualified_business_pct="100", cost="30000", passenger_automobile=True, recovery_years=5,
             convention="half_year", section_179="0", special_allowance=None)
    a.update(over)
    return a


def later(**over):
    r = dict(description="Sedan", placed_in_service="2023-03-10", business_investment_pct="100",
             original_business_pct="100", qualified_business_pct="100", cost="30000.00",
             depreciable_basis="30000.00", prior_allowed="15600.00", passenger_automobile=True,
             truck_or_van=False, recovery_years=5, convention="half_year", method="MACRS")
    r.update(over)
    return r


ALLOW_2024 = dict(acquired_after_jan19_2025=False, long_production_or_aircraft=False, elect_transitional=False)


class ListedPropertyYear2024(unittest.TestCase):
    def test_first_year_without_allowance_and_limit(self):
        # 100% business, $30,000, 5-year 200 DB half-year = 20% x 30,000 = 6,000; $12,400 cap not hit.
        r = section_a([asset()], tax_year=2024)
        self.assertEqual((r["line25"], r["line26"][0]["h"], r["line28"]), ("0.00", "6000.00", "6000.00"))
        self.assertIn("2024", r["source"])
        # $70,000 gives 20% = 14,000, cut to the $12,400 first-year limit (no allowance).
        r = section_a([asset(cost="70000")], tax_year=2024)
        self.assertEqual(r["line26"][0]["h"], "12400.00")

    def test_first_year_with_60_percent_allowance_and_20400_cap(self):
        # 60% allowance (2024 i4562 What's New) on 30,000 = 18,000; remaining 12,000 x 20% = 2,400.
        r = section_a([asset(special_allowance=dict(ALLOW_2024))], tax_year=2024)
        self.assertEqual((r["line25"], r["line26"][0]["e"], r["line26"][0]["h"]),
                         ("18000.00", "12000.00", "2400.00"))
        # $70,000: allowance would be 42,000, capped to the 20,400 limit; 20% x 49,600 = 9,920
        # would push the total over the limit, so line 26 is zero and line 25 is 20,400.
        r = section_a([asset(cost="70000", special_allowance=dict(ALLOW_2024))], tax_year=2024)
        self.assertEqual((r["line25"], r["line26"][0]["h"]), ("20400.00", "0.00"))

    def test_section_179_over_2024_limit_refused(self):
        # $70,000, 100% use: section 179 cap $12,400 without allowance.
        with self.assertRaises(DiagnosticError):
            section_a([asset(cost="70000", section_179="13000")], tax_year=2024)

    def test_placed_year_must_match_tax_year(self):
        with self.assertRaises(DiagnosticError):
            section_a([asset(placed_in_service="2025-02-01")], tax_year=2024)
        with self.assertRaises(DiagnosticError):
            section_a([asset(placed_in_service="2024-02-01")])   # default 2025

    def test_later_years_2024_tables(self):
        # 2023-placed car in 2024 is its second tax year: 32% x 30,000 = 9,600 below $19,500.
        r = section_a_later([later()], tax_year=2024)
        self.assertEqual(r["line26"][0]["h"], "9600.00")
        self.assertIn("2024", r["source"])
        # Limit binds: 32% x 120,000 = 38,400 cut to the 2024 $19,500 second-year limit.
        r = section_a_later([later(cost="120000.00", depreciable_basis="120000.00")], tax_year=2024)
        self.assertEqual(r["line26"][0]["h"], "19500.00")
        # 2022-placed car in 2024 is in its third tax year: 19.2% x 60,000 = 11,520 cut to the 2024
        # Table 2 third-year limit of $10,800 (i4562 (2024) page 14).
        r = section_a_later([later(placed_in_service="2022-06-01", cost="60000.00",
                                   depreciable_basis="60000.00", prior_allowed="20000.00")], tax_year=2024)
        self.assertEqual(r["line26"][0]["h"], "10800.00")
        # The same car in 2025 is in its fourth year: 11.52% x 60,000 = 6,912 cut to $6,460.
        r = section_a_later([later(placed_in_service="2022-06-01", cost="60000.00",
                                   depreciable_basis="60000.00", prior_allowed="31520.00")], tax_year=2025)
        self.assertEqual(r["line26"][0]["h"], "6460.00")

    def test_later_year_range_and_tables(self):
        with self.assertRaises(DiagnosticError):
            section_a_later([later(placed_in_service="2024-05-01")], tax_year=2024)
        self.assertEqual(passenger_limit(2024, 2023, False), 19500)
        self.assertEqual(passenger_limit(2025, 2023, False), 11700)
        with self.assertRaises(DiagnosticError):
            passenger_limit(2023, 2022, False)

    def test_other_years_refused(self):
        for year in (2023, 2026):
            with self.subTest(year=year), self.assertRaises(DiagnosticError):
                section_a([asset()], tax_year=year)
            with self.subTest(year=year, call="later"), self.assertRaises(DiagnosticError):
                section_a_later([later()], tax_year=year)


def row(start, amount="12000.00", months=12, pct=None):
    return dict(description="Startup costs", date_amortization_begins=start, amortizable_amount=amount,
                code_section="195", period_months=months, percentage=pct)


class AmortizationYear2024(unittest.TestCase):
    def test_current_year_starts_in_2024(self):
        # 12,000 over 12 months starting July 2024: 6 months in 2024 -> 6,000.
        r = part_vi(current_year=[row("2024-07-01")], tax_year=2024)
        self.assertEqual(r["line42"][0]["f"], "6000.00")
        self.assertIn("2024", r["source"])

    def test_prior_period_uses_2024_months(self):
        # 12,000 over 120 months starting 2019-01-01: 60 months before 2024, 12 in 2024 -> 1,200.
        r = part_vi(prior_year=[row("2019-01-01", months=120)], tax_year=2024)
        self.assertEqual(r["line43"][0]["f"], "1200.00")

    def test_2024_date_on_line_43_refused(self):
        with self.assertRaises(DiagnosticError):
            part_vi(prior_year=[row("2024-01-01")], tax_year=2024)

    def test_section_c_2024(self):
        answers = {str(n): "No" for n in range(37, 42)}
        r = section_c(answers, tax_year=2024)
        self.assertIn("2024", r["source"])

    def test_other_years_refused(self):
        for year in (2023, 2026):
            with self.subTest(year=year), self.assertRaises(DiagnosticError):
                part_vi(tax_year=year)
            with self.subTest(year=year, call="c"), self.assertRaises(DiagnosticError):
                section_c({str(n): "No" for n in range(37, 42)}, tax_year=year)


class Form4797Part3Year2024(unittest.TestCase):
    def q(self):
        return {"tax_year": 2024, "filer": "partnership", "source_id": "src-4797", "reviewed": True,
                "part_iv": [],
                "properties": [{"property_id": "EQ", "description": "Synthetic EQ",
                                "date_acquired": "2020-03-01", "date_sold": "2024-06-30",
                                "section": "1245", "casualty_or_theft": False, "line_20": "10000.00",
                                "line_21": "8000.00", "line_22": "3000.00", "detail": {}}]}

    def test_2024_calculation_and_text(self):
        x = self.q()
        r = calculate(x, digest(x))
        self.assertEqual(r["properties"][0]["lines"]["25b"], "3000.00")
        self.assertEqual(r["summary"]["31"], "3000.00")
        self.assertEqual(r["tax_year"], 2024)
        self.assertIn("Form 4797 (2024)", render_text(r))
        self.assertIn("2024", r["source"])
        # Section 1252 percentages are unchanged in 2024.
        x = self.q()
        x["filer"] = "individual"
        x["properties"][0].update(section="1252", detail={"line_27a": "1000.00"}, date_acquired="2018-07-01")
        r = calculate(x, digest(x))
        self.assertEqual(r["properties"][0]["lines"]["27b"], "800.00")   # 6th year after acquisition

    def test_sale_year_must_match(self):
        x = self.q()
        x["properties"][0]["date_sold"] = "2025-06-30"
        with self.assertRaises(WorkpaperError):
            calculate(x, digest(x))

    def test_other_years_refused(self):
        for year in (2023, 2026):
            x = self.q()
            x["tax_year"] = year
            with self.subTest(year=year), self.assertRaises(WorkpaperError):
                calculate(x, digest(x))


if __name__ == "__main__":
    unittest.main()
