import unittest
from taxora.diagnostics import DiagnosticError
from taxora.form4562_amortization import part_vi, return_wiring, section_c


def row(**kw):
    base = dict(description="Startup costs", date_amortization_begins="2025-07-01",
                amortizable_amount="18000.00", code_section="195", period_months=180, percentage=None)
    base.update(kw)
    return base


class PartVITests(unittest.TestCase):
    def test_current_year_months_and_total(self):
        # 18,000 / 180 = 100 a month; July-Dec = 6 months -> 600.
        r = part_vi(current_year=[row()])
        self.assertEqual(r["line42"][0]["f"], "600.00")
        self.assertEqual(r["line42"][0]["e"], "180 months")
        self.assertEqual(r["line44"], "600.00")

    def test_previous_period_counts_only_remaining_months_in_2025(self):
        # 12,000 over 120 months starting 2016-01-01: 108 months before 2025, 12 remain -> 1,200.
        r = part_vi(prior_year=[row(description="Intangible", date_amortization_begins="2016-01-01",
                                    amortizable_amount="12000.00", code_section="197", period_months=120)])
        self.assertEqual(r["line42"], [])
        self.assertEqual(r["line43"][0]["f"], "1200.00")
        self.assertEqual(r["line44"], "1200.00")

    def test_previous_period_ending_during_2025(self):
        # 6,000 over 60 months starting 2021-04-01; 45 months elapsed, 15 remain but only 12 in 2025.
        r = part_vi(prior_year=[row(date_amortization_begins="2021-04-01", amortizable_amount="6000.00",
                                    period_months=60)])
        self.assertEqual(r["line43"][0]["f"], "1200.00")

    def test_percentage_method(self):
        r = part_vi(current_year=[row(period_months=None, percentage="0.10")])
        self.assertEqual(r["line42"][0]["e"], "10%")
        self.assertEqual(r["line42"][0]["f"], "1800.00")

    def test_total_adds_both_lines(self):
        r = part_vi(current_year=[row()],
                    prior_year=[row(date_amortization_begins="2016-01-01", amortizable_amount="12000.00", period_months=120)])
        self.assertEqual(r["line44"], "1800.00")

    def test_refusals(self):
        for bad in (row(amortizable_amount="0"), row(amortizable_amount="-5"),
                    row(date_amortization_begins="2024-12-01"),
                    row(period_months=None, percentage=None), row(percentage="0.10"),
                    row(percentage="1.5", period_months=None), row(period_months=True),
                    row(code_section=" "), row(description="")):
            with self.subTest(bad=bad), self.assertRaises(DiagnosticError) as cm:
                part_vi(current_year=[bad])
            self.assertEqual(cm.exception.diagnostic.form, "Form 4562")
        with self.assertRaises(DiagnosticError):
            part_vi(prior_year=[row(date_amortization_begins="2025-01-01")])
        with self.assertRaises(DiagnosticError):
            part_vi(prior_year=[row(date_amortization_begins="2015-01-01", period_months=120)])  # fully amortized
        with self.assertRaises(DiagnosticError):
            part_vi(current_year={"description": "x"})


class SectionCTests(unittest.TestCase):
    def answers(self, **yes):
        return {q: ("Yes" if q in yes else "No") for q in ("37", "38", "39", "40", "41")}

    def test_all_no_requires_section_b(self):
        r = section_c(self.answers())
        self.assertFalse(r["skip_section_b_for_covered_vehicles"])
        self.assertEqual(r["exceptions"], [])

    def test_any_yes_exception(self):
        r = section_c(self.answers(**{"40": True}))
        self.assertTrue(r["skip_section_b_for_covered_vehicles"])
        self.assertEqual(r["exceptions"], ["40"])

    def test_line_38_not_available_for_officer_commuter(self):
        r = section_c(self.answers(**{"38": True}), officer_or_owner_commuter=True)
        self.assertTrue(r["section_b_required_for_officer_commuter"])
        self.assertEqual(r["exceptions"], ["38"])

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            section_c(dict(self.answers(), **{"37": "Maybe"}))
        with self.assertRaises(DiagnosticError):
            section_c({"37": "No"})
        with self.assertRaises(DiagnosticError):
            section_c(self.answers(), officer_or_owner_commuter="no")


class ReturnWiringTests(unittest.TestCase):
    def test_part_vi_line44_and_section_c_together(self):
        r = return_wiring({"part_vi": {"current_year": [row()]},
                           "section_c": {"answers": {"37": "No", "38": "No", "39": "No", "40": "Yes",
                                                      "41": "No"}}})
        self.assertEqual(r["line44"], "600.00")
        self.assertEqual(r["part_vi"]["line44"], "600.00")
        self.assertEqual(r["section_c"]["exceptions"], ["40"])
        self.assertTrue(r["section_c"]["skip_section_b_for_covered_vehicles"])

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            return_wiring({})
        with self.assertRaises(DiagnosticError):
            return_wiring({"unknown": {}})
        with self.assertRaises(DiagnosticError):
            return_wiring({"part_vi": {"tax_year": 2025}})
        with self.assertRaises(DiagnosticError):
            return_wiring({"section_c": {}})


if __name__ == "__main__":
    unittest.main()
