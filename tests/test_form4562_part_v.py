import unittest
from taxora.diagnostics import DiagnosticError
from taxora.form4562_listed_property import vehicle_mileage, part_v_totals, review_record


class FormPartVTests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"vehicle":{"business":"8000","commuting":"2000","personal":"1000","evidence":"Yes","written":"Yes"},"rows":[]})
        self.assertEqual(result["vehicle"]["line33"],"11000")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(ValueError):
            review_record({"vehicle":{},"rows":[],"extra":{}})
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
        with self.assertRaises(DiagnosticError):
            vehicle_mileage(business="NaN", commuting="0", personal="0", evidence="Yes", written="Yes")

    def test_part_v_lines_28_and_29(self):
        # Line 28 = column (h) for lines 25-27. Line 29 = column (i) for line 26 only.
        rows = [dict(pct="80", basis="10000.00", h="1000.00", i="500.00"),
                dict(pct="40", basis="2000.00", h="300.00", i="100.00")]
        r = part_v_totals(rows)
        self.assertEqual(r["line28"], "1300.00")
        self.assertEqual(r["line29"], "500.00")
        self.assertEqual(r["line26_h"], "1000.00")
        self.assertEqual(r["line27_h"], "300.00")
        self.assertEqual(r["line26_i"], "500.00")
        self.assertEqual(r["classified"], ["26", "27"])

    def test_part_v_rejects_percent_above_100(self):
        with self.assertRaises(DiagnosticError):
            part_v_totals([dict(pct="101", basis="0.00", h="1.00", i="0.00")])

    def test_part_v_rejects_negative_depreciation_or_section_179(self):
        with self.assertRaises(DiagnosticError):
            part_v_totals([dict(pct="75", basis="0.00", h="-1.00", i="0.00")])
        with self.assertRaises(DiagnosticError):
            part_v_totals([dict(pct="75", basis="0.00", h="1.00", i="-1.00")])

    def test_part_v_totals_include_reviewed_basis_by_use_class(self):
        rows = [dict(pct="80", basis="10000.00", h="1000.00", i="500.00"),
                dict(pct="40", basis="2000.00", h="300.00", i="100.00")]
        result = part_v_totals(rows)
        self.assertEqual(result["line26_basis"], "10000.00")
        self.assertEqual(result["line27_basis"], "2000.00")
        self.assertEqual(result["basis_total"], "12000.00")

    def test_review_record_calculates_listed_property_column_h(self):
        result = review_record({"vehicle": {"business":"8000", "commuting":"0", "personal":"2000",
                                             "evidence":"Yes", "written":"Yes"},
            "rows": [{"business_use_pct":"80", "qualified_business_use_pct":"80",
                      "cost_basis":"10000.00", "section_179":"0.00", "bonus":"0.00",
                      "recovery_years":5, "convention":"half_year", "recovery_year":1,
                      "property_kind":"other", "passenger_automobile":False,
                      "no_recapture_required":True, "placed_in_service_date":"2025-03-01",
                      "half_year_convention_confirmed":True}]
        })
        row = result["part_v_totals"]["assets"][0]
        self.assertEqual(row["line26_h"], "1600.00")
        self.assertEqual(result["part_v_totals"]["line28"], "1600.00")

    def test_listed_property_includes_reviewed_bonus_and_section_179(self):
        result = part_v_totals([{"business_use_pct":"80", "qualified_business_use_pct":"80",
            "cost_basis":"10000.00", "section_179":"500.00", "bonus":"1000.00",
            "recovery_years":5, "convention":"half_year", "recovery_year":1,
            "property_kind":"other", "passenger_automobile":False,
            "no_recapture_required":True, "placed_in_service_date":"2025-03-01",
            "half_year_convention_confirmed":True}])
        self.assertEqual(result["line25"], "1000.00")
        self.assertEqual(result["line26_h"], "1300.00")
        self.assertEqual(result["line29"], "500.00")
        self.assertEqual(result["line28"], "2300.00")

    def test_current_year_bonus_and_section_179_require_2025_placed_service(self):
        row = {"business_use_pct":"80", "qualified_business_use_pct":"80",
               "cost_basis":"10000.00", "section_179":"500.00", "bonus":"1000.00",
               "recovery_years":5, "convention":"half_year", "recovery_year":1,
               "property_kind":"other", "passenger_automobile":False,
               "no_recapture_required":True, "placed_in_service_date":"2024-12-31",
               "half_year_convention_confirmed":True}
        with self.assertRaises(DiagnosticError):
            part_v_totals([row])

    def test_50_percent_qualified_use_uses_ads_straight_line(self):
        result = part_v_totals([{"business_use_pct":"70", "qualified_business_use_pct":"50",
            "cost_basis":"10000.00", "section_179":"0.00", "bonus":"0.00",
            "recovery_years":5, "convention":"half_year", "recovery_year":1,
            "property_kind":"vehicle", "passenger_automobile":False,
            "no_recapture_required":True, "placed_in_service_date":"2025-03-01",
            "half_year_convention_confirmed":True}])
        self.assertEqual(result["classified"], ["27"])
        self.assertEqual(result["assets"][0]["line27_h"], "700.00")
        self.assertIn("publication_946", result["source_evidence"])

    def test_ads_half_year_final_recovery_year_absorbs_rounding(self):
        result = part_v_totals([{"business_use_pct":"70", "qualified_business_use_pct":"50",
            "cost_basis":"10000.01", "section_179":"0.00", "bonus":"0.00",
            "recovery_years":5, "convention":"half_year", "recovery_year":6,
            "property_kind":"vehicle", "passenger_automobile":False,
            "no_recapture_required":True, "placed_in_service_date":"2020-03-01",
            "half_year_convention_confirmed":True}])
        self.assertEqual(result["line27_h"], "700.01")

    def test_listed_property_rejects_unimplemented_passenger_auto_limits(self):
        base = {"business_use_pct":"80", "qualified_business_use_pct":"80",
                "cost_basis":"10000.00", "section_179":"0.00", "bonus":"0.00",
                "recovery_years":5, "convention":"half_year", "recovery_year":1,
                "property_kind":"vehicle", "passenger_automobile":True,
                "no_recapture_required":True, "placed_in_service_date":"2025-03-01",
                "half_year_convention_confirmed":True}
        with self.assertRaises(DiagnosticError):
            part_v_totals([base])
        modern_computer = dict(base, property_kind="computer", passenger_automobile=False)
        with self.assertRaises(DiagnosticError):
            part_v_totals([modern_computer])

    def test_listed_property_requires_recapture_review_and_finite_inputs(self):
        base = {"business_use_pct":"80", "qualified_business_use_pct":"80",
                "cost_basis":"10000.00", "section_179":"0.00", "bonus":"0.00",
                "recovery_years":5, "convention":"half_year", "recovery_year":2,
                "property_kind":"other", "passenger_automobile":False,
                "no_recapture_required":False, "placed_in_service_date":"2024-03-01",
                "half_year_convention_confirmed":True}
        with self.assertRaises(DiagnosticError):
            part_v_totals([base])
        no_convention_review = dict(base, no_recapture_required=True,
                                    half_year_convention_confirmed=False)
        with self.assertRaises(DiagnosticError):
            part_v_totals([no_convention_review])
        invalid = dict(base, no_recapture_required=True, qualified_business_use_pct="NaN")
        with self.assertRaises(DiagnosticError):
            part_v_totals([invalid])


if __name__ == "__main__":
    unittest.main()
