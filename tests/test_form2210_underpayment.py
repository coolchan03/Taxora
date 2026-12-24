import unittest
from datetime import date as D
from decimal import Decimal as Dec

from taxora.form2210_underpayment import underpayment

EX3 = [(D(2025, 4, 30), "2000"), (D(2025, 6, 15), "3000"), (D(2025, 9, 15), "4000"), (D(2026, 1, 15), "4000")]


def run(**kw):
    base = dict(tax_after_credits="20000", other_taxes="0", other_payments="0", withholding="0",
                prior_year_amount_line8="16000", payments=EX3, reviewed=True)
    base.update(kw)
    return underpayment(**base)


class Form2210Tests(unittest.TestCase):
    def test_instruction_example_3_underpayments(self):
        r = run()
        self.assertEqual(r["line9"], Dec("16000.00"))
        self.assertEqual([c["line17"] for c in r["columns"]], [Dec(4000), Dec(3000), Dec(3000), Dec(3000)])

    def test_penalty_worksheet_hand_computed(self):
        # a: 2000 x 15/365 x .07 = 5.75; 2000 x 61/365 x .07 = 23.40; b: 3000 x 15/365 x .07 = 8.63, x 77/365 = 44.30;
        # c: 8.63 + 52.93 + 8.63; d: 3000 x 90/365 x .07 = 51.78 -> 204.05
        self.assertEqual(run()["penalty"], Dec("204.05"))

    def test_withholding_spread_equally(self):
        r = run(withholding="16000", payments=[])
        self.assertEqual(r["penalty"], Dec("0.00"))
        self.assertEqual(r["reason"], "line 9 is not more than line 6")

    def test_small_balance_no_penalty(self):
        r = run(tax_after_credits="900")
        self.assertEqual(r["penalty"], Dec("0.00"))

    def test_full_waiver_flag_zero_penalty(self):
        r = run(box_a=True)
        self.assertEqual(r["penalty"], Dec("0.00"))
        self.assertTrue(r["box_a"])

    def test_unpaid_installments_run_to_april_15(self):
        r = run(payments=[], prior_year_amount_line8="4000", tax_after_credits="5000")
        # one installment of 1000 per column, all unpaid: a 1000 x 365/365 x .07 = 70.00 less nothing:
        # a: 76+92+92+105 = 365 days -> 70.00; b: 15+92+92+105 = 304 -> 1000 x 304/365 x .07 = 58.30
        # c: 15+92+105 = 212 -> 40.66 as pieces: 15 -> 2.88, 92 -> 17.64, 105 -> 20.14 = 40.66; d: 90 -> 17.26
        self.assertEqual(r["penalty"], Dec("70.00") + Dec("58.30") + Dec("40.66") + Dec("17.26"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(box_b=True), dict(box_c=True), dict(box_d=True), dict(fiscal_year=True),
                   dict(form_1041=True), dict(payments=[(D(2024, 1, 1), "5")]), dict(tax_after_credits="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
