"""Schedule K-1 (Form 1041) 2025 beneficiary shares (taxora/form1041_k1.py). Synthetic values,
checked by hand.

Sources: f1041sk1--2025.pdf boxes 1-8, 13A, 14A; i1041--2025.pdf "Inclusion of Amounts in
Beneficiaries' Income", "Character of income", Schedule B line 12.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_chain import schedule_b
from taxora.form1041_k1 import beneficiary_shares, line12_tax_exempt_interest

CLASSES = {"interest": "10000", "ordinary_dividends": "20000",
           "qualified_dividends": "15000", "tax_exempt": "10000"}


def sb(required, other, line12):
    return schedule_b(adjusted_total_income="30000", tax_exempt_interest="10000",
                      net_gain_schedule_d="0", schedule_a_line4="0", schedule_a_line5="0",
                      page1_line4_gain="0", accounting_income="50000",
                      required_current=required, other_distributions=other,
                      tax_exempt_in_distributions=line12)


class Line12(unittest.TestCase):
    def test_both_cases(self):
        # DNI 40,000 <= distributions 50,000: line 12 = line 2.
        self.assertEqual(line12_tax_exempt_interest(line2="10000", line7="40000",
                                                    line11="50000"), D("10000.00"))
        # DNI more than distributions: 10,000 x 12,000 / 40,000 = 3,000.
        self.assertEqual(line12_tax_exempt_interest(line2="10000", line7="40000",
                                                    line11="12000"), D("3000.00"))


class TwoTiers(unittest.TestCase):
    def test_tier_two_limited_to_dni_left(self):
        b = sb("30000", "20000", "10000")
        self.assertEqual((b["7"], b["15"]), (D("40000.00"), D("30000.00")))
        r = beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
            {"name": "A", "required_current": "20000", "other_amounts": "0"},
            {"name": "B", "required_current": "10000", "other_amounts": "0"},
            {"name": "C", "required_current": "0", "other_amounts": "20000"}])
        a, bb, c = r["k1"]
        # Tier 1 fits DNI; tier 2 gets the 10,000 left. Shares 50/25/25 of each class.
        self.assertEqual((a["tier1"], c["tier2"]), (D("20000.00"), D("10000.00")))
        self.assertEqual((a["1"], a["2a"], a["2b"], a["14A"]),
                         (D("5000.00"), D("10000.00"), D("7500.00"), D("5000.00")))
        self.assertEqual((c["1"], c["2a"], c["2b"], c["14A"]),
                         (D("2500.00"), D("5000.00"), D("3750.00"), D("2500.00")))
        self.assertEqual(r["taxable_total"], D("30000.00"))

    def test_distribution_below_dni(self):
        b = sb("12000", "0", "3000")
        self.assertEqual(b["15"], D("9000.00"))
        r = beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
            {"name": "A", "required_current": "12000", "other_amounts": "0"}])
        k1 = r["k1"][0]
        # 12,000 / 40,000 = 30% of each class.
        self.assertEqual((k1["1"], k1["2a"], k1["2b"], k1["14A"]),
                         (D("3000.00"), D("6000.00"), D("4500.00"), D("3000.00")))

    def test_tier_one_over_dni_is_shared_pro_rata(self):
        b = sb("50000", "0", "10000")
        r = beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
            {"name": "A", "required_current": "30000", "other_amounts": "0"},
            {"name": "B", "required_current": "20000", "other_amounts": "0"}])
        a, bb = r["k1"]
        # DNI 40,000 split 60/40.
        self.assertEqual((a["tier1"], bb["tier1"], a["1"], bb["2a"]),
                         (D("24000.00"), D("16000.00"), D("6000.00"), D("8000.00")))

    def test_cents_add_up_per_box(self):
        b = {"7": D("200.01"), "11": D("300.00"), "15": D("200.01")}
        r = beneficiary_shares(schedule_b_result=b,
                               classes={"interest": "100.00", "ordinary_dividends": "100.01"},
                               beneficiaries=[{"name": n, "required_current": "100",
                                               "other_amounts": "0"} for n in "XYZ"])
        self.assertEqual([k["1"] for k in r["k1"]], [D("33.33"), D("33.33"), D("33.34")])
        self.assertEqual([k["2a"] for k in r["k1"]], [D("33.34"), D("33.34"), D("33.33")])

    def test_estimated_tax_credit_box_13a(self):
        b = sb("12000", "0", "3000")
        r = beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
            {"name": "A", "required_current": "12000", "other_amounts": "0",
             "estimated_tax_credit": "400"}], schedule_g_line11="400")
        self.assertEqual(r["k1"][0]["13A"], D("400.00"))
        with self.assertRaisesRegex(ValueError, "13 code A"):
            beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
                {"name": "A", "required_current": "12000", "other_amounts": "0",
                 "estimated_tax_credit": "400"}], schedule_g_line11="500")

    def test_refusals(self):
        b = sb("12000", "0", "3000")
        one = [{"name": "A", "required_current": "12000", "other_amounts": "0"}]
        with self.assertRaisesRegex(ValueError, "line 7"):
            beneficiary_shares(schedule_b_result=b, classes={**CLASSES, "interest": "9999"},
                               beneficiaries=one)
        with self.assertRaisesRegex(ValueError, "negative"):
            beneficiary_shares(schedule_b_result=b, classes={**CLASSES, "business": "-1"},
                               beneficiaries=one)
        with self.assertRaisesRegex(ValueError, "line 11"):
            beneficiary_shares(schedule_b_result=b, classes=CLASSES, beneficiaries=[
                {"name": "A", "required_current": "11000", "other_amounts": "0"}])
        with self.assertRaisesRegex(ValueError, "charitable"):
            # Tier 1 of 50,000 is more than DNI of 40,000 with a charitable deduction.
            beneficiary_shares(schedule_b_result=sb("50000", "0", "10000"), classes=CLASSES,
                               beneficiaries=[{"name": "A", "required_current": "50000",
                                               "other_amounts": "0"}],
                               charitable_deduction_in_dni="1")
        with self.assertRaisesRegex(ValueError, "2b"):
            beneficiary_shares(schedule_b_result=b, classes={
                **CLASSES, "qualified_dividends": "20000.01"}, beneficiaries=one)
        with self.assertRaisesRegex(ValueError, "line 15"):
            beneficiary_shares(schedule_b_result=sb("12000", "0", "0"), classes=CLASSES,
                               beneficiaries=one)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            beneficiary_shares(schedule_b_result=b, classes={**CLASSES, "wages": "1"},
                               beneficiaries=one)


if __name__ == "__main__":
    unittest.main()


class TierOneWithCharity(unittest.TestCase):
    def test_regulation_example(self):
        # 26 CFR 1.662(b)-2 Example 1: 40,000 taxable interest, 10,000 tax-exempt, 30,000 required to A, 50,000 to
        # charity, 10,000 to B. Charity counts for A's character only to 50,000 - 30,000 = 20,000 (16,000 interest,
        # 4,000 tax-exempt), so A has 24,000 of interest and 6,000 of tax-exempt income; B has nothing (DNI is 0).
        from decimal import Decimal as D
        from taxora.form1041_k1 import tier1_with_charity
        r = tier1_with_charity(classes_before_charity={"interest": "40000", "tax_exempt": "10000"},
                               charitable_deduction="50000", trust_income="50000", dni_line7="0",
                               beneficiaries=[{"name": "A", "required_current": "30000", "other_amounts": "0"},
                                              {"name": "B", "required_current": "0", "other_amounts": "10000"}])
        a, b = r["k1"]
        self.assertEqual((a["1"], a["14A"], b["1"], b["14A"]), (D("24000.00"), D("6000.00"), D("0.00"), D("0.00")))
        self.assertEqual((r["charity_for_tier1_character"], r["taxable_total"]), (D("20000.00"), D("24000.00")))
        with self.assertRaises(ValueError):
            tier1_with_charity(classes_before_charity={"interest": "40000", "tax_exempt": "10000"},
                               charitable_deduction="5000", trust_income="50000", dni_line7="45000",
                               beneficiaries=[{"name": "A", "required_current": "30000", "other_amounts": "5000"}])
