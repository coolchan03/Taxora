"""Oregon 2025 Forms OR-40-N and OR-40-P, Schedules OR-A, OR-ASC and OR-ASC-NP. Expected figures worked by hand from the form lines and instructions."""
import unittest
from decimal import Decimal

from taxora.state_or_form40np import compute_or40n, compute_or40p, oregon_percentage
from taxora.state_or_schedules import compute_kids_addback, compute_or_a, compute_or_asc, compute_or_asc_np
from test_state_mo_schedules import keys


class OregonNonresident(unittest.TestCase):
    def test_table_4_percentages(self):
        for s, f, want in ((8000, 30000, "26.7"), (20000, 15000, "100"), (-1000, 15000, "0"), (1000, -5000, "100"), (-2000, -8000, "100"),
                           (-10000, -6000, "60"), (0, 0, "0")):
            self.assertEqual(oregon_percentage(Decimal(s), Decimal(f)), Decimal(want), (s, f))

    def test_or_40_p_instruction_example(self):
        # Page 22: single, line 43 of 41,100 and 65 percent: 3,286 and 2,136.
        r = keys(compute_or40p, filing_status="single", line_7f="43935", line_7s="28558", line_57="2500", federal_earned_income_credit="1000")
        self.assertEqual((r["35"], r["43"], r["44"], r["45"]), (65, 41100, 3286, 2136))
        self.assertEqual((r["50"], r["55"], r["61"], r["64"]), (166, 1970, 59, 2559))  # 256 x 65%, 90 x 65% = 58.5
        self.assertEqual((r["65"], r["76"], r["35a"], r["35b"]), (589, 589, 65, 0))
        r = keys(compute_or40p, filing_status="single", line_7f="43935", line_7s="28558", alternative_method="farm income averaging", alternative_tax="2000")
        self.assertEqual((r["44"], r["45"]), (2000, 2000))

    def test_or_40_n(self):
        # Joint, page 21 chart: 76,200 is 6,048. 60% share: (5,670 + 8,500) x .6 = 8,502 off the Oregon income.
        r = keys(compute_or40n, filing_status="mfj", line_7f="141170", line_7s="84702", line_40="9000", regular_exemptions=2, dependents=1,
                 line_58="100", line_68="10")
        self.assertEqual((r["35"], r["42"], r["45"], r["46"]), (60, 8502, 76200, 6048))
        self.assertEqual((r["51"], r["56"], r["67"], r["71"]), (461, 5587, 5487, 5497))

    def test_kids_credit_uses_the_larger_income(self):
        base = dict(filing_status="hoh", line_7f="26000", line_7s="13000", dependents=1, children_under_6_count=1)
        self.assertEqual(keys(compute_or40n, **base)["63"], 525)
        # Federal tax takes line 34F to 25,000 but adjusted gross income stays 28,050: 30% phase-out of 1,050, half of 735.
        r = keys(compute_or40n, **{**base, "line_7f": "28050", "line_7s": "14025", "line_40": "3050"})
        self.assertEqual(r["63"], 368)

    def test_refusals(self):
        base = dict(filing_status="single", line_7f="50000", line_7s="50000")
        for kw, words in (({"filing_status": "x"}, "must be one"), ({"line_55": "9000"}, "carryforward"), ({"line_73": "1"}, "refund"),
                          ({"alternative_tax": "1"}, "needs its method"), ({"alternative_method": "x"}, "alternative method"),
                          ({"federal_earned_income_credit": "-1"}, "negative"), ({"kids_credit_addback": "-1"}, "negative"),
                          ({"filing_status": "mfs", "dependents": 1, "children_under_6_count": 1}, "separately")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_or40n, **{**base, **kw})
        self.assertEqual(keys(compute_or40n, noncitizen_without_permanent_residence=True, **base)["38"], 0)


class OregonSchedules(unittest.TestCase):
    def test_or_a(self):
        r = keys(compute_or_a, line_1="10000", line_2="100000", line_5="30000", line_6="12000", line_10="50", line_12="8000", line_18="500")
        self.assertEqual((r["3"], r["4"], r["9"], r["11"], r["23"]), (7500, 2500, 40000, 40050, 51050))
        self.assertEqual(keys(compute_or_a, line_6="25000", married_filing_separately=True)["9"], 20000)
        with self.assertRaisesRegex(ValueError, "sales tax"):
            keys(compute_or_a, line_5="1", sales_tax_deducted_on_federal_return=True)

    def test_or_asc(self):
        r = keys(compute_or_asc, line_a1="150", line_a2="100", line_b1="321", line_b2="50", line_b5="355", line_b6="7", line_d13="802", line_d15="40",
                 line_e1="835", line_e2="30", line_e3="20", line_e4="45")
        self.assertEqual((r["a5"], r["b7"], r["d16"], r["e9"]), (100, 57, 40, 45))
        for kw, words in (({"line_a2": "1"}, "needs the code"), ({"line_a1": "300", "line_a2": "1"}, "code from 100 to 199"),
                          ({"line_e1": "835", "line_e4": "1"}, "used cannot be more")):
            with self.assertRaisesRegex(ValueError, words):
                keys(compute_or_asc, **kw)

    def test_or_asc_np(self):
        r = keys(compute_or_asc_np, line_a1="5", line_a2="100", line_a3="60", line_c4="399", line_c5="8", line_c6="4", line_e5="680", line_e6="9",
                 line_g1="815", line_g3="11", line_h5="889", line_h6="10", line_h8="10", line_i1="900", line_i2="3")
        self.assertEqual([r[k] for k in ("a7", "a8", "c7", "c8", "e7", "g16", "h9", "i7")], [100, 60, 8, 4, 9, 11, 10, 3])

    def test_kids_addback(self):
        # Instruction example 2: business loss 15,500 and rental loss 8,000 add back 3,500.
        r = keys(compute_kids_addback, line_11b="15500", line_11d="8000", line_12="100", line_2="40")
        self.assertEqual((r["11"], r["13"], r["addback"]), (3500, 3600, 3640))
        with self.assertRaisesRegex(ValueError, "only on the Form OR-40"):
            keys(compute_kids_addback, line_2="1", form_or40n_or_or40p=True)


if __name__ == "__main__":
    unittest.main()
