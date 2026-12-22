"""Form 1041 (2025) page 1 line 15b from Form 172 carryforwards (taxora/form1041_return.py).

Sources (pinned 2025 copies only, references/federal/irs/2025):
  i172--2025.pdf "NOL deduction limitation" and "How to Claim an NOL Deduction" (80% of taxable income
    without regard to the NOL deduction, QBI or section 250 deductions, after pre-2018 NOLs);
    the farming carryback exception (2-year carryback, not built here).
  i1041--2025.pdf "Line 15b--Net Operating Loss Deduction" (figured on a separate sheet);
    page 1 lines 17-24; Schedule G line 1a rate schedule; Form 8960 estates and trusts line 19b
    threshold $15,650.

Hand checks (other_trust exemption 100; NIIT 3.8% of the lesser of NII or AGI less 15,650 = 165.30
on 20,000 of interest with AGI 20,000):
  A  interest 20,000, no distributions, post-2017 NOL 50,000: base 20,000 - 100 = 19,900;
     80% = 15,920 = line 15b; line 17 4,080; line 23 3,980; line 1a 514.20.
  B  as A, with a 5,000 distribution (Schedule B line 15): line 18 depends on line 17, so the
     deduction settles at 11,920 with base 14,900; line 17 8,080; line 22 5,100; line 23 2,980;
     line 1a 298.00.
  C  pre-2018 NOL 10,000 absorbed first, post-2017 NOL 50,000: 10,000 + 80% of (19,900 - 10,000)
     = 17,920; post-2017 carryover 42,080; line 23 1,980; line 1a 198.00.
  E  no income: base -100, deduction 0, the full carryover kept.
"""
import unittest
from decimal import Decimal as D

from taxora.diagnostics import DiagnosticError
from taxora.form1041_return import build
from taxora.form1041_nol import nol_deduction_limit_80 as limit80

PAGE1_ZERO = dict(
    business_income="0", rents_royalties="0", farm_income="0", ordinary_gain="0", other_income="0",
    interest_expense="0", charitable="0", attorney_accountant_fees="0", other_deductions="0",
    estate_tax_deduction="0", qbi_deduction="0", inversion_gain="0", excess_inclusions="0",
    other_schedule_g_taxes="0", interest="0", ordinary_dividends="0", capital_gain="0", taxes="0",
    fiduciary_fees="0", qualified_dividends_beneficiaries="0", qualified_dividends_estate="0")
G_PART1 = {"1b": "0", "1d": "0", "2a": "0", "2b": "0", "2c": "0", "2d": "0", "6a": "0", "6b": "0",
           "6c": "0", "7": "0", "8": "0"}
PART2 = {"10": "8000", "11": "0", "13": "0", "14": "0", "15": "0", "16": "0", "17": "0",
         "18a": "0", "18b": "0", "18c": "0"}
SCHEDULE_B_5000 = dict(tax_exempt_interest="0", net_gain_schedule_d="0", schedule_a_line4="0",
                       schedule_a_line5="0", page1_line4_gain="0", accounting_income="20000",
                       required_current="0", other_distributions="5000",
                       tax_exempt_in_distributions="0")


def trust_q(interest="20000", form172=None, page1_extra=None, schedule_b=None, no_distributions=True):
    page1 = dict(PAGE1_ZERO, entity_type="other_trust", interest=interest)
    page1.update(page1_extra or {})
    if schedule_b is not None:
        page1["schedule_b"] = schedule_b
    elif no_distributions:
        page1["no_distributions"] = True
    q = {"page1": page1,
         "schedule_g": {"part1": dict(G_PART1), "part2": PART2},
         "form8960": {"nii": "20000", "deductions_18b": "0", "agi": "20000"}}
    if form172 is not None:
        q["form172"] = form172
    return q


class Line15bFromForm172(unittest.TestCase):
    def test_a_no_distributions_80_percent_limit_binds(self):
        r = build(trust_q(form172={"post_2017_nol": "50000"}))
        self.assertEqual(r["page1"]["15b"], D("15920.00"))
        self.assertEqual(r["page1"]["17"], D("4080.00"))
        self.assertEqual(r["page1"]["23"], D("3980.00"))
        self.assertEqual(r["schedule_g"]["1a"], D("514.20"))
        self.assertEqual(r["form172"]["post_2017_carryover"], D("34080.00"))
        self.assertEqual(r["form172"]["taxable_income_before_nol"], D("19900.00"))

    def test_b_distribution_deduction_depends_on_line_17_and_settles(self):
        r = build(trust_q(form172={"post_2017_nol": "50000"}, schedule_b=SCHEDULE_B_5000,
                          no_distributions=False))
        self.assertEqual(r["page1"]["15b"], D("11920.00"))
        self.assertEqual(r["page1"]["17"], D("8080.00"))
        self.assertEqual(r["page1"]["18"], D("5000.00"))
        self.assertEqual(r["page1"]["22"], D("5100.00"))
        self.assertEqual(r["page1"]["23"], D("2980.00"))
        self.assertEqual(r["schedule_g"]["1a"], D("298.00"))
        self.assertEqual(r["form172"]["post_2017_carryover"], D("38080.00"))

    def test_c_pre_2018_nol_is_absorbed_first_and_outside_the_80_percent_limit(self):
        r = build(trust_q(form172={"pre_2018_nol": "10000", "post_2017_nol": "50000"}))
        self.assertEqual(r["page1"]["15b"], D("17920.00"))
        self.assertEqual(r["page1"]["23"], D("1980.00"))
        self.assertEqual(r["schedule_g"]["1a"], D("198.00"))
        self.assertEqual(r["form172"]["pre_2018_carryover"], D("0.00"))
        self.assertEqual(r["form172"]["post_2017_carryover"], D("42080.00"))

    def test_e_no_income_gives_no_deduction_and_keeps_the_carryover(self):
        r = build(trust_q(interest="0", form172={"post_2017_nol": "50000"}))
        self.assertEqual(r["page1"]["15b"], D("0.00"))
        self.assertEqual(r["form172"]["post_2017_carryover"], D("50000.00"))

    def test_hand_entered_line_15b_is_refused_with_form172(self):
        q = trust_q(form172={"post_2017_nol": "50000"})
        q["page1"]["nol_deduction"] = "0.00"
        with self.assertRaises(DiagnosticError):
            build(q)
        q["page1"]["nol_deduction"] = "5000.00"
        with self.assertRaises(DiagnosticError):
            build(q)

    def test_farming_carryback_is_refused(self):
        with self.assertRaises(DiagnosticError):
            build(trust_q(form172={"post_2017_nol": "50000", "farming_loss": "3000"}))
        with self.assertRaises(DiagnosticError):
            build(trust_q(form172={"post_2017_nol": "50000", "farming_carryback": "3000"}))

    def test_insurance_carryback_is_refused(self):
        with self.assertRaises(DiagnosticError):
            build(trust_q(form172={"post_2017_nol": "50000", "insurance_carryback": "3000"}))

    def test_unknown_form172_input_is_refused(self):
        with self.assertRaises(DiagnosticError):
            build(trust_q(form172={"post_2017_nol": "50000", "tax_year": "2026"}))

    def test_without_form172_a_hand_entered_line_15b_still_works(self):
        q = trust_q()
        q["page1"]["nol_deduction"] = "0.00"
        r = build(q)
        self.assertEqual(r["page1"]["17"], D("20000.00"))
        self.assertNotIn("15b", r["page1"])
        self.assertIsNone(r["form172"])

    def test_limit_function_rounds_the_80_percent_amount_to_cents(self):
        r = limit80(tax_year=2025, taxable_income="14900.01", post_2017_nol="50000")
        self.assertEqual(r["deduction"], D("11920.01"))


if __name__ == "__main__":
    unittest.main()
