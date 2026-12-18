import unittest
from taxora.diagnostics import DiagnosticError
from taxora.form4562_listed_property import vehicle_mileage, part_v_totals


class FormPartVTests(unittest.TestCase):
    def test_vehicle_total_miles_include_commuting_and_personal(self):
        # Form 4562 Part V Section B lines 30-33: line 33 = 30 + 31 + 32.
        r = vehicle_mileage(business="8000", commuting="2000", personal="1000", evidence="Yes", written="Yes")
        self.assertEqual(r["line33"], "11000")
        self.assertEqual(r["business_pct"], "72.73")

    def test_zero_total_miles_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            vehicle_mileage(business="0", commuting="0", personal="0", evidence="Yes", written="Yes")
        self.assertEqual(cm.exception.diagnostic.form, "Form 4562")
        self.assertIn("Part V", cm.exception.diagnostic.line)

    def test_no_evidence_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            vehicle_mileage(business="8000", commuting="0", personal="0", evidence="No", written="No")
        self.assertIn("24a", cm.exception.diagnostic.line)
        self.assertTrue(cm.exception.diagnostic.fix)

    def test_evidence_yes_but_not_written_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            vehicle_mileage(business="8000", commuting="0", personal="0", evidence="Yes", written="No")
        self.assertIn("24b", cm.exception.diagnostic.line)

    def test_negative_miles_rejected(self):
        with self.assertRaises(DiagnosticError):
            vehicle_mileage(business="-1", commuting="0", personal="0", evidence="Yes", written="Yes")

    def test_part_v_lines_28_and_29(self):
        # Line 28 = column (h) for lines 25-27. Line 29 = column (i) for line 26 only.
        rows = [dict(pct="80", h="1000.00", i="500.00"),   # >50% qualified use -> line 26
                dict(pct="40", h="300.00", i="100.00")]    # <=50% -> line 27, no column (i) to line 29
        r = part_v_totals(rows)
        self.assertEqual(r["line28"], "1300.00")
        self.assertEqual(r["line29"], "500.00")
        self.assertEqual(r["classified"], ["26", "27"])

    def test_part_v_rejects_percent_above_100(self):
        with self.assertRaises(DiagnosticError):
            part_v_totals([dict(pct="101", h="1.00", i="0.00")])




class SectionATests(unittest.TestCase):
    def asset(self, **kw):
        a = dict(description="Sedan", placed_in_service="2025-03-01", business_investment_pct="80",
                 qualified_business_pct="80", cost="40000", passenger_automobile=True, recovery_years=5,
                 convention="half_year", section_179="0", special_allowance=None)
        a.update(kw)
        return a

    def test_instructions_truck_example_limit(self):
        from taxora.form4562_listed_property import section_a
        r = section_a([self.asset(description="Van", cost="100000", business_investment_pct="60",
                                  qualified_business_pct="60")])
        self.assertEqual(r["line26"][0]["h"], "7320.00")
        self.assertEqual(r["line28"], "7320.00")

    def test_more_than_half_and_line_27(self):
        from taxora.form4562_listed_property import section_a
        r = section_a([self.asset(), self.asset(description="Car 2", business_investment_pct="40",
                                                qualified_business_pct="40", recovery_years=5,
                                                convention="mid_quarter_q4")])
        self.assertEqual((r["line26"][0]["e"], r["line26"][0]["h"], r["line26"][0]["g"]),
                         ("32000.00", "6400.00", "200 DB-HY"))
        self.assertEqual((r["line27"][0]["e"], r["line27"][0]["h"], r["line27"][0]["g"]),
                         ("16000.00", "400.00", "S/L-MQ"))
        self.assertEqual(r["line28"], "6800.00")

    def test_special_allowance_and_section_179(self):
        from taxora.form4562_listed_property import section_a
        allow = dict(acquired_after_jan19_2025=False, long_production_or_aircraft=False, elect_transitional=False)
        r = section_a([self.asset(passenger_automobile=False, special_allowance=allow, section_179="2000")])
        self.assertEqual((r["line25"], r["line26"][0]["e"], r["line26"][0]["h"], r["line29"]),
                         ("12000.00", "18000.00", "3600.00", "2000.00"))
        self.assertEqual(r["line28"], "15600.00")

    def test_limit_cuts_back_regular_depreciation_after_section_179(self):
        from taxora.form4562_listed_property import section_a
        # 100% business, $30,000: 179 of 10,000 leaves 20,000 x 20% = 4,000 regular; the 12,200 limit leaves 2,200.
        r = section_a([self.asset(cost="30000", business_investment_pct="100", qualified_business_pct="100",
                                  section_179="10000")])
        self.assertEqual((r["line26"][0]["h"], r["line26"][0]["i"], r["line28"], r["line29"]),
                         ("2200.00", "10000.00", "2200.00", "10000.00"))

    def test_179_plus_allowance_over_the_limit_is_refused(self):
        from taxora.form4562_listed_property import section_a
        with self.assertRaises(DiagnosticError):
            section_a([self.asset(cost="30000", business_investment_pct="100", qualified_business_pct="100",
                                  section_179="13000")])

    def test_refusals(self):
        from taxora.form4562_listed_property import section_a
        allow = dict(acquired_after_jan19_2025=True, long_production_or_aircraft=False, elect_transitional=False)
        for kw in (dict(special_allowance=allow), dict(placed_in_service="2024-05-01"),
                   dict(qualified_business_pct="40", business_investment_pct="40", section_179="10"),
                   dict(qualified_business_pct="90"), dict(convention="mid_month"),
                   dict(section_179="40000"), dict(recovery_years=4)):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                section_a([self.asset(**kw)])


if __name__ == "__main__":
    unittest.main()
