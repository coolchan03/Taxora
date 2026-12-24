"""Hand-checked tests for New York Form IT-112-R (2025), taxora/state_ny_it112r.py, IT-112-R-I (2025)."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT112R(unittest.TestCase):
    def test_wages_example(self):
        # IT-112-R-I Part 1 example: 65,000 of wages, 20,000 earned in Pennsylvania. Line 26 =
        # 20,000 / 65,000 = 0.3077; New York tax payable 3,500 x 0.3077 = 1,077; Pennsylvania tax 900:
        # line 28 900.
        from taxora.state_ny_it112r import compute_it112r
        r = compute_it112r(column_a={"1": "65000"}, column_b={"1": "20000"}, line24a="900", line25="3500",
                           line31="3500", reviewed=True)
        self.assertEqual((r["26"], r["27"], r["28"], r["34"]), (D("0.3077"), D("1077"), D("900"), D("900")))

    def test_pte_example_and_ratio_over_one(self):
        # Line 24a -5,000 and 24b 10,000: line 24 5,000 (the instructions' PTET example).
        from taxora.state_ny_it112r import compute_it112r
        r = compute_it112r(column_a={"11": "15000"}, column_b={"11": "25000"}, line24a="-5000", line24b="10000",
                           line25="800", line31="800", reviewed=True)
        self.assertEqual((r["24"], r["26"], r["27"], r["28"]), (D("5000"), D("1.6667"), D("1333"), D("1333")))
        self.assertEqual(r["34"], D("800"))       # limited to line 33

    def test_floor_and_dual_residency(self):
        from taxora.state_ny_it112r import compute_it112r
        r = compute_it112r(column_a={"1": "65000"}, column_b={"1": "20000"}, line24a="2000", line25="3500",
                           line31="3500", tax_if_excluded="2800", reviewed=True)
        self.assertEqual((r["27"], r["28_limit"], r["28"]), (D("1077"), D("700"), D("700")))
        r = compute_it112r(column_a={"1": "65000"}, column_b={"1": "20000"}, line24a="0", line25="3500",
                           line31="3500", dual_residency_other_total_income="80000",
                           dual_residency_other_tax="2400", reviewed=True)
        self.assertEqual(r["24"], D("600"))       # 20,000 / 80,000 x 2,400

    def test_it201_line_41(self):
        # IT-201: AGI 65,000, standard deduction 8,000: line 39 2,972. Line 27 2,972 x 0.3077 = 914; the
        # floor (tax on 37,000 of taxable income is 1,872) leaves 1,100; credit 900 on line 41; line 44 2,072.
        from taxora.state_ny_it201 import compute_it201
        r = compute_it201(filing_status="single", federal_agi="65000", reviewed=True,
                          it112r=[{"column_a": {"1": "65000"}, "column_b": {"1": "20000"}, "line24a": "900"}])
        x = r["it112r"][0]
        self.assertEqual((x["25"], x["27"], x["28_limit"], x["34"]), (D("2972"), D("914"), D("1100"), D("900")))
        self.assertEqual((r["41"], r["44"]), (D("900"), D("2072")))
        with self.assertRaisesRegex(ValueError, "come from the return"):
            compute_it201(filing_status="single", federal_agi="65000", reviewed=True,
                          it112r=[{"column_a": {"1": "65000"}, "column_b": {"1": "20000"}, "line24a": "900",
                                   "line25": "1"}])

    def test_two_authorities(self):
        # The second form's line 28 goes on the first form's line 29.
        from taxora.state_ny_it201 import compute_it201
        r = compute_it201(filing_status="single", federal_agi="65000", reviewed=True,
                          it112r=[{"column_a": {"1": "65000"}, "column_b": {"1": "20000"}, "line24a": "900"},
                                  {"column_a": {"1": "65000"}, "column_b": {"1": "5000"}, "line24a": "100"}])
        first, second = r["it112r"]
        self.assertEqual((second["28"], first["29"], first["30"], r["41"]), (D("100"), D("100"), D("1000"), D("1000")))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT203Attachment(unittest.TestCase):
    def test_line_1_from_it112r(self):
        # IT-203 line 40 1,800 and line 46 1,500, IT-203-ATT line 19 100: IT-112-R line 25 1,800, line 31 1,600.
        # 10,000 / 40,000 = 0.2500; line 27 450; other tax 600 so line 28 450; floor entered 1,500 (limit 300).
        from taxora.state_ny_it203 import compute_it203_att
        form = {"column_a": {"1": "40000"}, "column_b": {"1": "10000"}, "line24a": "600"}
        r = compute_it203_att(it203_line_46="1500", other_taxes="100", it203_line_40="1800",
                              it112r=[dict(form, tax_if_excluded="1500")], reviewed=True)
        x = r["it112r"][0]
        self.assertEqual((x["25"], x["27"], x["28_limit"], x["28"], x["31"], x["34"]),
                         (D("1800"), D("450"), D("300"), D("300"), D("1600"), D("300")))
        self.assertEqual(r["1"], D("300"))
        with self.assertRaisesRegex(ValueError, "tax_if_excluded"):
            compute_it203_att(it203_line_46="1500", it203_line_40="1800", it112r=[form], reviewed=True)
        with self.assertRaisesRegex(ValueError, "line 40"):
            compute_it203_att(it203_line_46="1500", it112r=[dict(form, tax_if_excluded="0")], reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT205Line10(unittest.TestCase):
    def test_resident_trust(self):
        # Same trust as tests/test_state_ny_it205 (line 8 = 2,046 with line 10 = 50 entered). IT-112-R line 25
        # 2,046; 10,000 / 40,190 = 0.2488; line 27 509; other tax 400 so line 28 400; floor 1,500 limits it to 546,
        # not binding; line 10 = 50 + 400 = 450; line 11 = 2,046 - 450 = 1,596.
        from taxora.state_ny_it205 import compute_it205
        args = dict(nyc_resident=True, yonkers_resident=True, income={"43": 20000, "46": "30000"},
                    deductions={"54": 3000, "58": 7000, "60": 100}, adjustment={"63": 1000, "67": 400},
                    beneficiaries=[{"income": 7000}], fiduciary_income=13000, principal_modifications="-100",
                    federal_agi="40000", state_taxes={"10": 50}, reviewed=True)
        plain = compute_it205(**args)
        r = compute_it205(it112r=[{"column_a": {"11": "40190"}, "column_b": {"11": "10000"}, "line24a": "400",
                                   "tax_if_excluded": "1500"}], **args)
        x = r["it112r"][0]
        self.assertEqual((x["25"], x["26"], x["27"], x["28"], x["34"]), (D("2046"), D("0.2488"), D("509"), D("400"), D("400")))
        self.assertEqual((plain["11"], r["10"], r["11"]), (1996, 450, 1596))
