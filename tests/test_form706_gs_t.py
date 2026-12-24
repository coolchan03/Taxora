"""Form 706-GS(T) (2025) Schedule A calculation (taxora/form706_gs_t.py). Synthetic values, checked by hand.

Sources: f706gst--2025.pdf Schedule A Parts I-IV and Part III lines 6a-10a; i706gst--2025.pdf Line 15,
Line 25 and the Line 26 maximum-rate table (40% after December 31, 2012).
"""
import unittest
from decimal import Decimal as D

from taxora.form706_gs_t import form706gst_return, schedule_a

TERMINATION = "2025-06-30"


def base(**overrides):
    kw = dict(
        termination_date=TERMINATION,
        value_items=[{"description": "Trust A securities", "value": "1000000.00"},
                     {"description": "Trust A real estate", "value": "500000.00"}],
        general_expenses=[{"description": "Trustee fee", "amount": "30000.00"}],
        specific_expenses=[{"description": "Termination appraisal", "amount": "5000.00"}],
        allocation_percent="50",
        inclusion_ratio="0.250",
        reviewed=True,
    )
    kw.update(overrides)
    return kw


class FormGSTScheduleATests(unittest.TestCase):
    def test_hand_case_quarter_inclusion_ratio(self):
        # Part I: 1,000,000 + 500,000 = 1,500,000 (line 8 = line 10).
        # Part II: 30,000 x 50% = 15,000 (line 16). Part III: 5,000 (line 20).
        # Line 21 = 20,000; line 24 = 1,500,000 - 20,000 = 1,480,000.
        # Line 27 = 0.250 x 0.40 = 0.10; line 28 = 1,480,000 x 0.10 = 148,000.00.
        r = schedule_a(**base())
        self.assertEqual(r["part1_line10"], D("1500000.00"))
        self.assertEqual(r["part2_line16"], D("15000.00"))
        self.assertEqual(r["part4_line21"], D("20000.00"))
        self.assertEqual(r["part4_line24"], D("1480000.00"))
        self.assertEqual(r["part4_line27"], D("0.1000"))
        self.assertEqual(r["part4_line28"], D("148000.00"))
        self.assertEqual(r["part3_line7"], D("148000.00"))
        self.assertEqual(r["part3_line9"], D("148000.00"))
        self.assertEqual(r["part3_line10a"], D("0.00"))

    def test_zero_inclusion_ratio_means_no_tax(self):
        r = schedule_a(**base(inclusion_ratio="0.000"))
        self.assertEqual(r["part4_line28"], D("0.00"))
        self.assertEqual(r["part3_line9"], D("0.00"))

    def test_full_inclusion_ratio_applies_the_40_percent_rate(self):
        # 1,480,000 x 1.000 x 0.40 = 592,000.00.
        r = schedule_a(**base(inclusion_ratio="1.000"))
        self.assertEqual(r["part4_line26"], D("0.40"))
        self.assertEqual(r["part4_line28"], D("592000.00"))

    def test_line15_percentage_rounds_half_up_to_the_cent(self):
        # 1.01 x 50% = 0.505 -> 0.51 (half up).
        r = schedule_a(**base(general_expenses=[{"description": "fee", "amount": "1.01"}],
                              specific_expenses=[], allocation_percent="50",
                              value_items=[{"description": "x", "value": "1000.00"}],
                              inclusion_ratio="0.000"))
        self.assertEqual(r["part2_line16"], D("0.51"))
        self.assertEqual(r["part4_line24"], D("999.49"))

    def test_payment_and_overpayment_lines(self):
        # Tax 148,000.00 with a 150,000.00 Form 7004 payment -> overpayment 2,000.00 (line 10a).
        r = schedule_a(**base(payments="150000.00"))
        self.assertEqual(r["part3_line9"], D("0.00"))
        self.assertEqual(r["part3_line10a"], D("2000.00"))
        # A 100,000.00 payment leaves 48,000.00 due (line 9).
        r = schedule_a(**base(payments="100000.00"))
        self.assertEqual(r["part3_line9"], D("48000.00"))
        self.assertEqual(r["part3_line10a"], D("0.00"))

    def test_no_expenses_taxable_amount_is_full_value(self):
        r = schedule_a(**base(general_expenses=[], specific_expenses=[]))
        self.assertEqual(r["part4_line24"], D("1500000.00"))
        self.assertEqual(r["part4_line28"], D("150000.00"))  # 1,500,000 x 0.25 x 0.40


class FormGSTRefusalTests(unittest.TestCase):
    def test_unreviewed_input_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(reviewed=False))

    def test_each_refused_yes_answer_is_refused(self):
        for flag in ("contributions_since_last", "unreported_terminations", "not_explicit_trust"):
            with self.subTest(flag=flag):
                with self.assertRaises(ValueError):
                    schedule_a(**base(**{flag: True}))

    def test_additional_schedules_are_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(additional_schedules=1))

    def test_pre_2013_termination_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(termination_date="2012-12-31"))

    def test_bad_termination_date_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(termination_date="06/30/2025"))

    def test_empty_property_list_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(value_items=[]))

    def test_inclusion_ratio_must_have_three_decimals(self):
        for bad in ("0.25", "0.2500", "1.001", "-0.001", "1.1"):
            with self.subTest(ratio=bad):
                with self.assertRaises(ValueError):
                    schedule_a(**base(inclusion_ratio=bad))

    def test_percentage_out_of_range_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(allocation_percent="100.5"))

    def test_negative_taxable_amount_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(value_items=[{"description": "x", "value": "10000.00"}],
                              general_expenses=[{"description": "fee", "amount": "20000.00"}],
                              allocation_percent="100", specific_expenses=[]))

    def test_negative_money_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(value_items=[{"description": "x", "value": "-1.00"}]))

    def test_unknown_input_is_refused(self):
        with self.assertRaises(ValueError):
            schedule_a(**base(made_up_flag=True))


if __name__ == "__main__":
    unittest.main()


class FormGSTReturnTests(unittest.TestCase):
    def test_seven_schedules_use_line_6b(self):
        # Each schedule as in the hand case: (1,500,000 - 15,000 - 5,000) x 0.250 x 40% = 148,000.
        sched = {k: v for k, v in base().items()}
        out = form706gst_return(schedules=[dict(sched) for _ in range(7)], payments="1000000.00")
        self.assertEqual((out["6a6"], out["6b"], out["7"], out["10a"]),
                         (D("148000.00"), D("148000.00"), D("1036000.00"), D("0.00")))
        self.assertEqual(out["9"], D("36000.00"))

    def test_part1_answers_are_taken_with_statements(self):
        out = form706gst_return(schedules=[base(deemed_allocation=True, special_qtip=True)])
        self.assertEqual(len(out["schedules"][0]["attachments"]), 2)

    def test_part2_yes_needs_its_statement(self):
        with self.assertRaises(ValueError):
            form706gst_return(schedules=[base()], not_explicit_trust=True)
        out = form706gst_return(schedules=[base()], not_explicit_trust=True, statements={"13": "Life estate"})
        self.assertTrue(out["part2_answers"]["not_explicit_trust"])

    def test_alternate_valuation_must_lower_value_and_tax(self):
        items = [{"description": "Stock", "value": "1400000.00", "termination_value": "1500000.00"}]
        out = form706gst_return(schedules=[base(alternate_valuation=True, value_items=items)])
        # (1,400,000 - 20,000) x 0.1 = 138,000 against 148,000 at the termination date.
        self.assertEqual(out["7"], D("138000.00"))
        items[0]["termination_value"] = "1300000.00"
        with self.assertRaises(ValueError):
            form706gst_return(schedules=[base(alternate_valuation=True, value_items=items)])
        with self.assertRaises(ValueError):
            form706gst_return(schedules=[base(alternate_valuation=True)])


class FormGSTAuditTests(unittest.TestCase):
    def test_alternate_valuation_tested_per_death(self):
        up = [{"description": "Stock", "value": "1400000.00", "termination_value": "1500000.00"}]
        down = [{"description": "Land", "value": "1600000.00", "termination_value": "1500000.00"}]
        with self.assertRaises(ValueError):
            form706gst_return(schedules=[base(alternate_valuation=True, value_items=up, termination_date="2025-03-01"),
                                         base(alternate_valuation=True, value_items=down)])
        with self.assertRaises(ValueError):  # a same-death schedule left without the election
            form706gst_return(schedules=[base(alternate_valuation=True, value_items=up), base()])

    def test_bad_inputs_raise_value_error(self):
        for bad in (["x"], 5, [{"description": "A"}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                schedule_a(**base(value_items=bad))
        with self.assertRaises(ValueError):
            schedule_a(**base(general_expenses="abc"))
        sched = base(); del sched["reviewed"]
        with self.assertRaises(ValueError):
            form706gst_return(schedules=[sched])
