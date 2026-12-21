import unittest
from decimal import Decimal as D

from taxora.state_ga_form500 import form500, low_income_credit


def run(**kw):
    base = dict(status="mfj", federal_agi="90000", schedule1_net_adjustment="-5000", qualified_dependents=3,
                unborn_dependents=1, withholding_w2_1099="2500", credited_to_next_year="100", reviewed=True)
    base.update(kw)
    return form500(**base)


class GaForm500Tests(unittest.TestCase):
    def test_mfj_standard_deduction_return(self):
        r = run()
        self.assertEqual(r["line10"], D("85000.00"))
        self.assertEqual(r["line11"], D("24000"))
        self.assertEqual(r["line13"], D("61000.00"))
        self.assertEqual(r["line14"], D("16000"))     # 4 dependents x 4,000
        self.assertEqual(r["line15a"], D("45000.00"))
        self.assertEqual(r["line16"], D("2336"))      # 45,000 x 5.19% = 2,335.50 -> 2,336
        self.assertEqual(r["line23"], D("2336"))
        self.assertEqual(r["line28"], D("2500.00"))
        self.assertEqual(r["line30"], D("164.00"))
        self.assertEqual(r["line31"], D("100.00"))

    def test_itemizing_and_itemizer_credit(self):
        r = run(status="single", federal_agi="80000", schedule1_net_adjustment="0", qualified_dependents=0, unborn_dependents=0,
                itemized_deductions_12a="30000", itemized_adjustment_12b="2000", eligible_itemizer_credit="150",
                withholding_w2_1099="0", credited_to_next_year="0")
        self.assertEqual(r["line12c"], D("28000.00"))
        self.assertEqual(r["line15c"], D("52000.00"))
        self.assertEqual(r["line16"], D("2699"))      # 52,000 x 5.19% = 2,698.80
        self.assertEqual(r["line22"], D("150.00"))
        self.assertEqual(r["line29"], D("2549.00"))

    def test_low_income_credit_table(self):
        for agi, credit in (("5999", 26), ("6000", 20), ("7999", 20), ("8000", 14), ("10000", 8), ("14999", 8), ("15000", 5), ("19999", 5)):
            self.assertEqual(low_income_credit(agi, 1, 0)["line17b"], D(credit), agi)
        self.assertEqual(low_income_credit("20000", 1, 0)["line17c"], D("0.00"))
        self.assertEqual(low_income_credit("7000", 2, 0)["line17c"], D("40"))       # 2 exemptions x $20
        self.assertEqual(low_income_credit("18000", 1, 1)["line17c"], D("10"))      # (1 + 1) x $5
        self.assertEqual(low_income_credit("7000", 1, 2, claimed_as_dependent=True)["line17c"], D("0.00"))

    def test_low_income_flows_into_credits(self):
        r = run(status="single", federal_agi="18000", schedule1_net_adjustment="0", qualified_dependents=0, unborn_dependents=0,
                low_income_exemptions=1, age_65_count=1, withholding_w2_1099="0", credited_to_next_year="0")
        self.assertEqual(r["line16"], D("311"))       # 6,000 x 5.19% = 311.40
        self.assertEqual(r["line22"], D("10"))
        self.assertEqual(r["line23"], D("301"))

    def test_nol_eighty_percent_limit(self):
        r = run(status="single", federal_agi="112000", schedule1_net_adjustment="0", qualified_dependents=0, unborn_dependents=0,
                nol_before_2018="10000", nol_2018_and_later="100000", withholding_w2_1099="0", credited_to_next_year="0")
        self.assertEqual(r["line15a"], D("100000.00"))
        self.assertEqual(r["line15b"], D("90000.00"))   # 10,000 + min(100,000, 80,000, 90,000)
        self.assertEqual(r["line15c"], D("10000.00"))
        self.assertEqual(r["line16"], D("519"))

    def test_refusals(self):
        cases = (dict(part_year_or_nonresident=True), dict(status="x"), dict(federal_agi="abc"),
                 dict(itemized_deductions_12a="100", itemized_adjustment_12b="200"),
                 dict(status="mfs", spouse_itemizes=True), dict(eligible_itemizer_credit="10"),
                 dict(other_state_credit="999999"), dict(credited_to_next_year="99999"),
                 dict(qualified_dependents=-1), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)

    def test_other_state_credit_worksheet_feeds_line_18(self):
        ws = dict(other_state_income="30000", georgia_agi="100000", georgia_deductions="4000",
                  georgia_dependent_credit="4000", other_state_tax="2000", reviewed=True)
        r = run(other_state_credit_inputs=ws)
        # Ratio 30,000 / 100,000 = 30%; (4,000 + 4,000) x 30% = 2,400; 27,600 x 5.19% = 1,432.44 -> 1,432.
        self.assertEqual(r["line18"], D("1432"))
        # line 16 2,336 - (1,432 + low income credit 0) = 904; withholding 2,500 -> refund 1,596.
        self.assertEqual(r["line22"], D("1432"))
        self.assertEqual(r["line23"], D("904"))
        self.assertEqual(r["line30"], D("1596.00"))
        with self.assertRaises(ValueError):
            run(other_state_credit="5", other_state_credit_inputs=ws)
        bad = dict(ws, georgia_agi="0")
        with self.assertRaises(ValueError):
            run(other_state_credit_inputs=bad)
        with self.assertRaises(ValueError):
            run(other_state_credit_inputs=dict(ws, reviewed=False))

    def test_schedule1_inputs_compute_line_9_additions(self):
        # Additions 3,000 + 2,000 = 5,000; no subtractions; Schedule 1 line 14 = +5,000.
        s1 = dict(additions=("3000", "2000", "0", "0", "0"), reviewed=True)
        r = run(schedule1_net_adjustment="0", schedule1_inputs=s1, credited_to_next_year="0")
        self.assertEqual(r["line10"], D("95000.00"))       # 90,000 + 5,000
        self.assertEqual(r["line13"], D("71000.00"))       # less the $24,000 standard deduction
        self.assertEqual(r["line29"], D("355.00"))         # 55,000 x 5.19% = 2,855 less 2,500 withheld
        self.assertEqual(r, run(schedule1_net_adjustment="5000", credited_to_next_year="0"))
        with self.assertRaises(ValueError):
            run(schedule1_net_adjustment="1", schedule1_inputs=s1)
        with self.assertRaises(ValueError):
            run(schedule1_net_adjustment="0", schedule1_inputs=dict(s1, reviewed=False))

    def test_schedule1_inputs_compute_line_9_subtractions(self):
        # Social Security 4,000 + US obligations 1,000 = 5,000 subtraction; line 14 = -5,000.
        s1 = dict(social_security="4000", us_obligations="1000", reviewed=True)
        r = run(schedule1_net_adjustment="0", schedule1_inputs=s1)
        self.assertEqual(r["line10"], D("85000.00"))       # 90,000 - 5,000
        self.assertEqual(r["line13"], D("61000.00"))
        self.assertEqual(r, run(schedule1_net_adjustment="-5000"))

    def test_donations_penalties_and_refund_lines(self):
        r = run(credited_to_next_year="0", donations=("40",) + ("0",) * 9,
                estimated_tax_penalty="25", late_penalty="10", interest="5")
        self.assertEqual(r["line30"], D("164.00"))
        self.assertEqual(r["line32"], D("40"))
        self.assertEqual((r["line33"], r["line41"]), (D("0"), D("0")))
        self.assertEqual((r["line42"], r["line43"], r["line44"]), (D("25.00"), D("10.00"), D("5.00")))
        self.assertEqual(r["line45"], D("0"))
        self.assertEqual(r["line46"], D("84.00"))      # 164 - (40 + 25 + 10 + 5)

    def test_balance_due_adds_donations_penalties_and_interest(self):
        r = run(withholding_w2_1099="0", credited_to_next_year="0", donations=("25",) + ("0",) * 9,
                estimated_tax_penalty="15", late_penalty="10", interest="5")
        self.assertEqual(r["line29"], D("2336.00"))
        self.assertEqual(r["line30"], D("0"))
        self.assertEqual(r["line45"], D("2391.00"))   # 2,336 + 25 + 15 + 10 + 5
        self.assertEqual(r["line46"], D("0"))

    def test_donation_and_refund_refusals(self):
        for kw in (dict(donations=("1",) * 9), dict(donations=("1.50",) + ("0",) * 9),
                   dict(donations=("-1",) + ("0",) * 9), dict(donations=("200",) + ("0",) * 9),
                   dict(estimated_tax_penalty="-1"), dict(interest="abc")):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                run(**kw)

    def test_itemizer_credit_cap_per_taxpayer(self):
        ok = dict(itemized_deductions_12a="30000", eligible_itemizer_credit="600")
        self.assertEqual(run(**ok)["line19"], D("600.00"))
        with self.assertRaises(ValueError):
            run(itemized_deductions_12a="30000", eligible_itemizer_credit="601")
        with self.assertRaises(ValueError):
            run(status="single", itemized_deductions_12a="30000", eligible_itemizer_credit="301")


if __name__ == "__main__":
    unittest.main()
