import unittest
from decimal import Decimal as D

from taxora.form8962_ptc import applicable_figure, line5_percent, poverty_line, ptc, repayment_limit


def months(a, b, f):
    return [{"a": a, "b": b, "f": f} for _ in range(12)]


def run(**kw):
    base = dict(filing_status="single", mfs_exception=False, family_size=1, region="48", modified_agi="30120",
                dependents_modified_agi="0", calculation="monthly", months=months("500", "600", "400"), reviewed=True)
    base.update(kw)
    return ptc(**base)


class Form8962Tests(unittest.TestCase):
    def test_poverty_lines(self):
        self.assertEqual(poverty_line(1, "48"), D(15060))
        self.assertEqual(poverty_line(4, "48"), D(31200))
        self.assertEqual(poverty_line(9, "48"), D(52720 + 5380))
        self.assertEqual(poverty_line(2, "AK"), D(25540))
        self.assertEqual(poverty_line(3, "HI"), D(29690))

    def test_line5_floors_and_caps(self):
        self.assertEqual(line5_percent(D("15045.00"), D(15060)), 99)
        self.assertEqual(line5_percent(D("30120.00"), D(15060)), 200)
        self.assertEqual(line5_percent(D("60240.01"), D(15060)), 401)
        self.assertEqual(line5_percent(D("60240.00"), D(15060)), 400)

    def test_table2_boundaries(self):
        self.assertEqual(applicable_figure(149), D("0.0000"))
        self.assertEqual(applicable_figure(150), D("0.0000"))
        self.assertEqual(applicable_figure(151), D("0.0004"))
        self.assertEqual(applicable_figure(200), D("0.0200"))
        self.assertEqual(applicable_figure(400), D("0.0850"))
        self.assertEqual(applicable_figure(401), D("0.0850"))

    def test_repayment_limits(self):
        self.assertEqual(repayment_limit(199, True), D(375))
        self.assertEqual(repayment_limit(200, False), D(1950))
        self.assertEqual(repayment_limit(399, True), D(1625))
        self.assertIsNone(repayment_limit(400, True))

    def test_monthly_credit_less_than_advance_is_repaid_with_cap(self):
        # income 30,120 = 200% FPL -> 0.0200 -> 602.40 -> 602; month 50. PTC month = min(500, 600-50)=500; APTC 400 -> credit.
        r = run()
        self.assertEqual(r["line5"], 200)
        self.assertEqual(r["line8a"], D(602))
        self.assertEqual(r["line8b"], D(50))
        self.assertEqual(r["line24"], D("6000.00"))
        self.assertEqual(r["line25"], D("4800.00"))
        self.assertEqual(r["line26"], D("1200.00"))
        self.assertEqual(r["line29"], D("0.00"))

    def test_excess_advance_payment_limited_by_table5(self):
        r = run(months=months("500", "600", "700"))
        self.assertEqual(r["line24"], D("6000.00"))
        self.assertEqual(r["line27"], D("2400.00"))
        self.assertEqual(r["line28"], D(975))
        self.assertEqual(r["line29"], D(975))

    def test_above_400_percent_repays_everything(self):
        r = run(modified_agi="70000", months=months("500", "600", "300"))
        self.assertEqual(r["line5"], 401)
        self.assertEqual(r["line7"], D("0.0850"))
        self.assertEqual(r["line8a"], D(5950))
        self.assertIsNone(r["line28"])
        self.assertEqual(r["line29"], r["line27"])

    def test_below_100_percent_without_conditions_repays_advance(self):
        r = run(modified_agi="10000", months=months("500", "600", "300"))
        self.assertEqual(r["line5"], 66)
        self.assertEqual(r["line24"], D("0.00"))
        self.assertEqual(r["line28"], D(375))
        self.assertEqual(r["line29"], D(375))

    def test_annual_requires_flag(self):
        with self.assertRaises(ValueError):
            run(calculation="annual", annual={"a": "6000", "b": "7200", "f": "0"})
        r = run(calculation="annual", annual_allowed=True, annual={"a": "6000", "b": "7200", "f": "0"})
        self.assertEqual(r["rows"][0]["c"], D(602))
        self.assertEqual(r["line24"], D("6000.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part_iv_allocation=True), dict(alternative_marriage=True),
                   dict(part_v={}),
                   dict(filing_status="mfs"), dict(not_lawfully_present_aptc=True), dict(modified_agi="-1"),
                   dict(family_size=0), dict(region="TX"), dict(months=months("1", "1", "1")[:11])):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()


class PartIVAllocations(unittest.TestCase):
    """Form 8962 Part IV, lines 30-34 (i8962 2025): allocated 1095-A columns feed lines 12-23."""

    def test_situation_4_all_three_columns(self):
        # 1095-A: 1,100 / 1,000 / 529 a month, 80% allocated to you all year: (a) 880, (b) 800, (f) 423.20.
        # Household income 77,672, family of 2: 380%, 0.0800, 8a = 6,214, 8b = 518; (e) = 282 a month = 3,384.
        # APTC 5,078.40; excess 1,694.40, limited to 1,625 (300-399%, single).
        pol = {"a": ["1100"] * 12, "b": ["1000"] * 12, "c": ["529"] * 12,
               "allocations": [{"start": 1, "stop": 12, "e": "0.80", "f": "0.80", "g": "0.80"}]}
        r = ptc(filing_status="single", mfs_exception=False, family_size=2, region="48", modified_agi="77672",
                dependents_modified_agi="0", calculation="monthly", part_iv_policies=[pol], reviewed=True)
        self.assertEqual((r["line5"], r["line8b"], r["line24"], r["line25"], r["line29"]),
                         (380, D(518), D("3384.00"), D("5078.40"), D(1625)))
        self.assertTrue(r["part_iv"]["line34_yes"])

    def test_blank_column_f_and_other_policies(self):
        # January-April shared policy, 50% of premiums and APTC, column (f) blank: (b) is the correct SLCSP of 400.
        # May-December another policy, not allocated. 200%: 8b = 50. (e): 350 x 4 + 400 x 8 = 4,600; APTC 3,600.
        pol = {"a": ["800"] * 4 + ["0"] * 8, "b": ["700"] * 4 + ["0"] * 8, "c": ["600"] * 4 + ["0"] * 8,
               "b_correct": ["400"] * 4 + ["0"] * 8,
               "allocations": [{"start": 1, "stop": 4, "e": "0.50", "f": None, "g": "0.50"}]}
        other = [{"a": "0", "b": "0", "f": "0"}] * 4 + [{"a": "400", "b": "450", "f": "300"}] * 8
        r = run(part_iv_policies=[pol], months=other)
        self.assertEqual((r["rows"][0]["e"], r["rows"][0]["f"], r["rows"][4]["e"]), (D("350.00"), D("300.00"), D("400.00")))
        self.assertEqual((r["line24"], r["line25"], r["line26"]), (D("4600.00"), D("3600.00"), D("1000.00")))
        for bad in ({**pol, "b_correct": None},
                    {**pol, "allocations": [{"start": 1, "stop": 4, "e": "0.505", "g": "0.5", "f": "0.5"}]},
                    {**pol, "allocations": [{"start": 1, "stop": 4, "e": "0.5", "f": "0.5"},
                                            {"start": 4, "stop": 6, "e": "0.5", "f": "0.5"}]}):
            with self.assertRaises(ValueError):
                run(part_iv_policies=[bad], months=other)
        with self.assertRaises(ValueError):
            run(part_iv_policies=[pol], calculation="annual", annual_allowed=True, annual={"a": "1", "b": "1", "f": "0"})


class PartVYearOfMarriage(unittest.TestCase):
    """Pub. 974 (2025) example, Paulette Oak and Quentin Cedar (pages 44-46): married July 18; household income
    117,000, family of 4, 375%, 0.0788, 8a = 9,220, 8b = 768. Worksheet 3: 1,500 / 1,266 / 794 a month for
    January-July and 1,350 / 1,167 / 573 for August-December, PTC 5,481, APTC 8,423. Worksheet I (Paulette,
    family of 1): 400 a month; Worksheet III (Quentin, family of 3): 148. Their own 1095-A splits are not printed;
    any split with Paulette's SLCSP at least 400 and Quentin's at least 148 gives the printed 718 a month."""

    def go(self, **kw):
        months_ = [{"a": "1500", "b": "1266", "f": "794"}] * 7 + [{"a": "1350", "b": "1167", "f": "573"}] * 5
        pv = {"marriage_month": 7, "table4_eligible": True,
              "you": {"family_size": 1, "a": ["500"] * 7 + ["0"] * 5, "b": ["466"] * 7 + ["0"] * 5},
              "spouse": {"family_size": 3, "a": ["1000"] * 7 + ["0"] * 5, "b": ["800"] * 7 + ["0"] * 5}}
        base = dict(filing_status="mfj", mfs_exception=False, family_size=4, region="48", modified_agi="117000",
                    dependents_modified_agi="0", calculation="monthly", months=months_, reviewed=True,
                    alternative_marriage=True, part_v=pv)
        base.update(kw)
        return ptc(**base)

    def test_pub974_example(self):
        r = self.go()
        v = r["part_v"]
        self.assertEqual((r["line5"], r["line8a"], r["line8b"]), (375, D(9220), D(768)))
        self.assertEqual((v["sheets"]["you"]["worksheet"]["7"], v["sheets"]["spouse"]["worksheet"]["7"]), (D(400), D(148)))
        self.assertEqual((v["worksheet_v"]["13a"], v["worksheet_v"]["13b"]), (D("5026.00"), D("3486.00")))
        self.assertTrue(v["elected"])
        self.assertEqual((r["rows"][0]["c"], r["rows"][0]["e"], r["rows"][7]["c"], r["rows"][7]["e"]),
                         (D(548), D("718.00"), D(768), D("399.00")))
        self.assertEqual((r["line24"], r["line25"], r["line26"], r["line27"], r["line28"], r["line29"]),
                         (D("7021.00"), D("8423.00"), D("0.00"), D("1402.00"), D(3250), D("1402.00")))
        self.assertEqual(v["line35"], {"a": 1, "b": D(400), "c": "01", "d": "07"})

    def test_refusals_and_no_benefit(self):
        for kw in (dict(filing_status="single"), dict(part_v={"marriage_month": 7}),
                   dict(calculation="annual", annual_allowed=True, annual={"a": "1", "b": "1", "f": "0"})):
            with self.assertRaises(ValueError):
                self.go(**kw)
        # No excess APTC on the regular calculation: Part V is left blank (Worksheet 3 line 14).
        months_ = [{"a": "1500", "b": "1266", "f": "100"}] * 12
        r = self.go(months=months_)
        self.assertFalse(r["part_v"]["elected"])
        self.assertTrue(r["line26"] > 0)
