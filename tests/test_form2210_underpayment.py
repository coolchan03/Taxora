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


class ScheduleAIAndBoxes(unittest.TestCase):
    """Form 2210 (2025) boxes B, C (Schedule AI) and D."""

    COLS = [{"agi": a, "standard_deduction": "15750"} for a in ("10000", "20000", "30000", "100000")]

    def test_schedule_ai(self):
        # Column (a): 10,000 x 4 = 40,000 - 15,750 = 24,250; Tax Table row 24,250-24,300 (midpoint
        # 24,275): 2,674.50 -> 2,675; x 22.5% = 601.88. Column (b): 48,000 - 15,750 = 32,250: 3,635 x
        # 45% = 1,635.75 less 601.88 = 1,033.87; line 26 = 3,000 + (3,000 - 601.88). Column (d):
        # 84,250: 13,455 x 90% = 12,109.50 less 2,210.63 = 9,898.87, against line 26 9,789.37.
        from taxora.form2210_underpayment import schedule_ai
        r = schedule_ai(filing_status="single", line9="12000", columns=self.COLS)
        a, b, _, d = r["columns"]
        self.assertEqual((a["11"], a["14"], a["21"], a["27"]),
                         (Dec("24250.00"), Dec("2675.00"), Dec("601.88"), Dec("601.88")))
        self.assertEqual((b["14"], b["23"], b["26"], b["27"]),
                         (Dec("3635.00"), Dec("1033.87"), Dec("5398.12"), Dec("1033.87")))
        self.assertEqual((d["14"], d["23"], d["26"], d["27"]),
                         (Dec("13455.00"), Dec("9898.87"), Dec("9789.37"), Dec("9789.37")))
        self.assertEqual(sum(r["line27"]), Dec("12000.00"))

    def test_self_employment_part2(self):
        # Column (a) net earnings 10,000, no wages: 44,025 limit; 0.496 x 10,000 = 4,960 and
        # 0.116 x 10,000 = 1,160: line 36 6,120 on line 15.
        from taxora.form2210_underpayment import schedule_ai
        cols = [dict(c, se_net_earnings="10000") for c in self.COLS]
        r = schedule_ai(filing_status="single", line9="12000", columns=cols)
        self.assertEqual((r["columns"][0]["33"], r["columns"][0]["35"], r["columns"][0]["15"]),
                         (Dec("4960.00"), Dec("1160.00"), Dec("6120.00")))

    def test_box_c_lowers_the_penalty(self):
        base = dict(tax_after_credits="13000", other_taxes="0", other_payments="0", withholding="0",
                    prior_year_amount_line8="12000", payments=[(D(2026, 1, 15), "12000")], reviewed=True)
        regular = underpayment(**base)["penalty"]
        annual = underpayment(box_c=True, schedule_ai_columns=self.COLS, filing_status="single", **base)
        self.assertLess(annual["penalty"], regular)
        # Line 9 is the smaller of 90% of 13,000 (11,700) and 12,000: Schedule AI line 24 is 2,925.
        from taxora.form2210_underpayment import schedule_ai
        self.assertEqual([c["line10"] for c in annual["columns"]],
                         schedule_ai(filing_status="single", line9="11700", columns=self.COLS)["line27"])
        self.assertEqual(annual["schedule_ai"]["columns"][3]["27"], Dec("9489.37"))

    def test_box_d_and_box_b(self):
        # Line 9 11,700 (90% of 13,000), line 6 10,000. Spread evenly, 2,500 of withholding falls in
        # each column against 2,925 installments; withheld by March 31 instead, column (a) has it all.
        base = dict(tax_after_credits="13000", other_taxes="0", other_payments="0", withholding="10000",
                    prior_year_amount_line8="12000", payments=[], reviewed=True)
        spread = underpayment(**base)
        early = underpayment(box_d=True, withholding_payments=[(D(2025, 3, 31), "10000")], **base)
        self.assertEqual([c["line11"] for c in early["columns"]], [Dec("10000.00"), Dec("0.00"), Dec("0.00"), Dec("0.00")])
        self.assertEqual([c["line11"] for c in spread["columns"]], [Dec("2500.00")] * 4)
        self.assertLess(early["penalty"], spread["penalty"])
        waived = underpayment(box_d=True, box_b=True, waiver_amount="10",
                              withholding_payments=[(D(2025, 3, 31), "10000")], **base)
        self.assertEqual(waived["penalty"], early["penalty"] - Dec("10"))
        with self.assertRaisesRegex(ValueError, "add up to line 6"):
            underpayment(box_d=True, withholding_payments=[(D(2025, 12, 15), "100")], **base)


class NonresidentWithoutWages(unittest.TestCase):
    def test_three_installments(self):
        # Line 9 8,000: column (a) skipped, (b) 4,000, (c) and (d) 2,000. 2,000 paid on each of
        # June 15, September 15 and January 15: each payment first covers the earlier shortfall, so
        # 2,000 is late 92 days (6/15-9/15), 122 days (9/15-1/15) and 90 days (1/15-4/15) at 7%:
        # about 140 x 304 / 365 = 116.60 (116.59 with each rate period rounded to the cent).
        r = underpayment(tax_after_credits="12000", other_taxes="0", other_payments="0", withholding="0",
                         prior_year_amount_line8="8000", reviewed=True, nr_without_wages=True,
                         payments=[(D(2025, 6, 15), "2000"), (D(2025, 9, 15), "2000"), (D(2026, 1, 15), "2000")])
        self.assertEqual([c["line10"] for c in r["columns"]],
                         [Dec("0.00"), Dec("4000.00"), Dec("2000.00"), Dec("2000.00")])
        self.assertEqual([c["line17"] for c in r["columns"]],
                         [Dec("0.00"), Dec("2000.00"), Dec("2000.00"), Dec("2000.00")])
        self.assertEqual(r["penalty"], Dec("116.59"))

    def test_withholding_in_thirds(self):
        r = underpayment(tax_after_credits="12000", other_taxes="0", other_payments="0", withholding="3000",
                         prior_year_amount_line8="8000", reviewed=True, nr_without_wages=True, payments=[])
        self.assertEqual([c["line11"] for c in r["columns"]],
                         [Dec("0.00"), Dec("1000.00"), Dec("1000.00"), Dec("1000.00")])
