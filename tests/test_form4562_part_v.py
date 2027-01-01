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

    def test_section_179_over_the_limit_is_refused(self):
        from taxora.form4562_listed_property import section_a
        # No allowance: the $12,200 limit applies, so a claimed section 179 of $13,000 is over line 9.
        with self.assertRaises(DiagnosticError):
            section_a([self.asset(cost="30000", business_investment_pct="100", qualified_business_pct="100",
                                  section_179="13000")])
        with self.assertRaises(DiagnosticError):
            section_a([self.asset(cost="30000", business_investment_pct="100", qualified_business_pct="100",
                                  section_179="20300", special_allowance=dict(acquired_after_jan19_2025=False,
                                  long_production_or_aircraft=False, elect_transitional=False))])

    def test_allowance_is_limited_to_what_section_179_leaves(self):
        from taxora.form4562_listed_property import section_a
        # Pub 946 (2025) worksheet: 100% business, $60,000, 179 $15,000, 40% allowance would be $18,000;
        # line 9 is $20,200, line 11 leaves $5,200 for the allowance, no regular depreciation.
        allow = dict(acquired_after_jan19_2025=False, long_production_or_aircraft=False, elect_transitional=False)
        r = section_a([self.asset(cost="60000", business_investment_pct="100", qualified_business_pct="100",
                                  section_179="15000", special_allowance=allow)])
        self.assertEqual((r["line25"], r["line26"][0]["e"], r["line26"][0]["h"], r["line26"][0]["i"]),
                         ("5200.00", "39800.00", "0.00", "15000.00"))
        self.assertEqual((r["line28"], r["line29"]), ("5200.00", "15000.00"))

    def test_full_allowance_is_limited_to_the_passenger_automobile_cap(self):
        from taxora.form4562_listed_property import section_a
        # 100% allowance ($32,000) on an 80% business car is limited to $20,200 x 80% = $16,160.
        allow = dict(acquired_after_jan19_2025=True, long_production_or_aircraft=False, elect_transitional=False)
        r = section_a([self.asset(special_allowance=allow)])
        self.assertEqual((r["line25"], r["line26"][0]["e"], r["line26"][0]["h"]),
                         ("16160.00", "15840.00", "0.00"))
        self.assertEqual(r["line28"], "16160.00")

    def test_refusals(self):
        from taxora.form4562_listed_property import section_a
        for kw in (dict(placed_in_service="2024-05-01"),
                   dict(qualified_business_pct="40", business_investment_pct="40", section_179="10"),
                   dict(qualified_business_pct="90"), dict(convention="mid_month"),
                   dict(section_179="40000"), dict(recovery_years=4)):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                section_a([self.asset(**kw)])


def later(**over):
    row = {"description": "Sedan", "placed_in_service": "2023-03-10", "business_investment_pct": "100", "original_business_pct": "100",
           "qualified_business_pct": "100", "cost": "30000.00", "depreciable_basis": "30000.00", "prior_allowed": "15600.00",
           "passenger_automobile": True, "truck_or_van": False, "recovery_years": 5, "convention": "half_year", "method": "MACRS"}
    row.update(over)
    return row


class LaterYearsTests(unittest.TestCase):
    def h(self, **over):
        from taxora.form4562_listed_property import section_a_later
        r = section_a_later([later(**over)])
        return (r["line26"] or r["line27"])[0]["h"]

    def test_table_rate_below_the_limit(self):
        # 2023 car, third recovery year 19.2% x $30,000 = $5,760.00; limit $11,700 does not bind
        self.assertEqual(self.h(), "5760.00")

    def test_changed_use_takes_this_years_share_without_an_allowance(self):
        # 19.2% x 80% of $30,000; the limit would be 80% of $11,700
        self.assertEqual(self.h(business_investment_pct="80", qualified_business_pct="80"), "4608.00")

    def test_limit_binds(self):
        # 2022 car, fourth year 11.52% x $60,000 = $6,912 cut to the $6,460 limit
        self.assertEqual(self.h(placed_in_service="2022-06-01", cost="60000.00", depreciable_basis="60000.00",
                                prior_allowed="20000.00"), "6460.00")

    def test_after_recovery_period_unrecovered_basis_runs_at_the_limit(self):
        base = dict(placed_in_service="2018-05-01", cost="50000.00", depreciable_basis="50000.00")
        self.assertEqual(self.h(prior_allowed="30000.00", **base), "5760.00")   # unrecovered 20,000 > limit 5,760
        self.assertEqual(self.h(prior_allowed="47000.00", **base), "3000.00")   # unrecovered 3,000 < limit

    def test_partial_business_use(self):
        # 60% use: column (e) 18,000 x 19.2% = 3,456; limit 11,700 x 60% = 7,020 does not bind
        self.assertEqual(self.h(business_investment_pct="60", original_business_pct="60", qualified_business_pct="60",
                                depreciable_basis="18000.00", prior_allowed="9000.00"), "3456.00")

    def test_ads_straight_line(self):
        # 40% use, 2022 car, ADS 5 yrs half-year, fourth year: 8,000 / 5 = 1,600; limit 6,460 x 40% = 2,584
        from taxora.form4562_listed_property import section_a_later
        r = section_a_later([later(placed_in_service="2022-02-02", cost="20000.00", depreciable_basis="8000.00",
                                   prior_allowed="3000.00", business_investment_pct="40", original_business_pct="40",
                                   qualified_business_pct="40", method="ADS")])
        self.assertEqual(r["line27"][0]["h"], "1600.00")
        self.assertEqual(r["line26"], [])

    def test_old_truck_table_4_and_no_limit_for_non_auto(self):
        self.assertEqual(self.h(placed_in_service="2016-07-01", truck_or_van=True, cost="40000.00",
                                depreciable_basis="40000.00", prior_allowed="39000.00"), "1000.00")
        self.assertEqual(self.h(passenger_automobile=False, placed_in_service="2022-06-01", cost="60000.00",
                                depreciable_basis="60000.00", prior_allowed="20000.00"), "6912.00")

    def test_refusals(self):
        from taxora.form4562_listed_property import section_a_later
        for bad in (later(placed_in_service="2025-01-05"), later(placed_in_service="2003-05-01"),
                    later(business_investment_pct="80", qualified_business_pct="80", depreciable_basis="20000.00"),
                    later(business_investment_pct="80", qualified_business_pct="80", placed_in_service="2019-06-01"),
                    later(qualified_business_pct="40"), later(prior_allowed="31000.00"), later(method="other")):
            with self.assertRaises(DiagnosticError):
                section_a_later([bad])


if __name__ == "__main__":
    unittest.main()
