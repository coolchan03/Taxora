"""Form 709 (2025) return assembly (taxora/form709_return.py). Synthetic values, hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form709_return import build_form709
from taxora.form709_split_gifts import FACTS


def gift(donee="Child", amount="1019000.00", kind="other", **kw):
    return {"donee": donee, "amount": amount, "interest": "present", "kind": kind, **kw}


class Form709ReturnTests(unittest.TestCase):
    def test_simple_gift_covered_by_basic_credit(self):
        # 1,019,000 gift - 19,000 exclusion = 1,000,000 taxable; tax 345,800; credit 5,541,800.
        r = build_form709(gifts=[gift()], reviewed=True)
        self.assertEqual((r["schedule_a_part4"]["1"], r["schedule_a_part4"]["2"],
                          r["schedule_a_part4"]["11"]), (D("1019000.00"), D("19000.00"), D("1000000.00")))
        p2 = r["part2"]
        self.assertEqual((p2["1"], p2["2"], p2["3"], p2["4"], p2["6"], p2["7"], p2["12"],
                          p2["15"], p2["19"]),
                         (D("1000000.00"), D("0.00"), D("1000000.00"), D("345800.00"),
                          D("345800.00"), D("5541800.00"), D("345800.00"), D("0.00"), D("0.00")))
        self.assertEqual(r["gift_tax_payable"], D("0.00"))

    def test_prior_periods_reduce_tax_to_current_gifts_only(self):
        # Prior taxable gifts 1,000,000; current taxable 500,000 -> tax on 1,500,000 (545,800)
        # less tax on 1,000,000 (345,800) = 200,000; credit still covers it.
        r = build_form709(gifts=[gift(amount="519000.00")], reviewed=True,
                          prior_periods=[{"credit": "0", "exemption": "30000.00",
                                          "taxable": "1000000.00"}])
        p2 = r["part2"]
        self.assertEqual((p2["2"], p2["3"], p2["4"], p2["5"], p2["6"]),
                         (D("1000000.00"), D("1500000.00"), D("545800.00"), D("345800.00"),
                          D("200000.00")))

    def test_split_gifts_assemble_one_half_shares(self):
        elig = {fact: True for fact in FACTS}
        r = build_form709(gifts=[{"by": "self", "donee": "Child", "amount": "30000.00",
                                  "interest": "present"},
                                 {"by": "spouse", "donee": "Child", "amount": "30000.00",
                                  "interest": "present"}],
                          split_eligibility=elig, reviewed=True)
        self.assertEqual((r["schedule_a_part4"]["1"], r["schedule_a_part4"]["2"],
                          r["schedule_a_part4"]["3"], r["part2"]["1"]),
                         (D("30000.00"), D("19000.00"), D("11000.00"), D("11000.00")))

    def test_schedule_d_gst_tax_flows_to_line_10_and_part2_line_16(self):
        # 1,000,000 gift to grandchild: no exclusion for a future-interest? use present and
        # no GST exemption -> GST 40% x 1,000,000 = 400,000.
        gst = {"line1": "13990000.00", "line2": "0", "line5": "0", "line6": "0",
               "items": [{"item": 1, "donee": "Grandchild", "value": "1000000.00",
                          "nontaxable": "0", "exemption": "0"}]}
        r = build_form709(gifts=[gift(donee="Grandchild")], gst=gst, reviewed=True)
        self.assertEqual((r["schedule_a_part4"]["9"], r["schedule_a_part4"]["10"],
                          r["schedule_a_part4"]["11"]),
                         (D("1000000.00"), D("400000.00"), D("1400000.00")))
        self.assertEqual((r["part2"]["16"], r["part2"]["19"]), (D("400000.00"), D("400000.00")))

    def test_entered_part2_inputs_feed_lines(self):
        # Line 8 comes from Schedule B column (c) = 1,000,000. Line 10 = 20% of a 30,000 specific
        # exemption = 6,000. Line 9 = 5,541,800 - 1,000,000 = 4,541,800; line 11 = 4,535,800.
        # Tax 345,800 is below that, so line 12 = 345,800; the 250 foreign credit makes line 15 = 0,
        # and the 1,000 prepaid is all overpayment on line 20a.
        r = build_form709(gifts=[gift(amount="1019000.00")], reviewed=True,
                          prior_periods=[{"credit": "1000000.00", "exemption": "30000.00",
                                          "taxable": "0"}],
                          specific_exemption_1976="30000.00", foreign_credit="250.00", prepaid="1000.00")
        p2 = r["part2"]
        self.assertEqual((p2["2"], p2["8"], p2["9"], p2["10"], p2["11"], p2["12"], p2["13"], p2["14"]),
                         (D("0.00"), D("1000000.00"), D("4541800.00"), D("6000.00"), D("4535800.00"),
                          D("345800.00"), D("250.00"), D("346050.00")))
        self.assertEqual((p2["17"], p2["19"], p2["20a"]), (D("0.00"), D("0.00"), D("1000.00")))

    def test_line8_and_line10_limits(self):
        periods = [{"credit": "1000.00", "exemption": "0", "taxable": "5000.00"}]
        r = build_form709(gifts=[gift()], reviewed=True, prior_periods=periods, prior_credits="1000.00")
        self.assertEqual(r["part2"]["8"], D("1000.00"))
        with self.assertRaisesRegex(ValueError, "Schedule B"):
            build_form709(gifts=[gift()], reviewed=True, prior_periods=periods, prior_credits="0")
        with self.assertRaisesRegex(ValueError, "30,000"):
            build_form709(gifts=[gift()], reviewed=True, specific_exemption_1976="30000.01")

    def test_noncitizen_spouse_exclusion(self):
        # i709: $190,000 when the gift would otherwise qualify for the marital deduction; no line 4.
        spouse = gift(donee="Spouse", amount="250000.00", kind="noncitizen_spouse",
                      treatment="nonterminable")
        a = build_form709(gifts=[spouse], reviewed=True)["schedule_a_part4"]
        self.assertEqual((a["1"], a["2"], a["4"], a["11"]),
                         (D("250000.00"), D("190000.00"), D("0.00"), D("60000.00")))
        plain = gift(donee="Spouse", amount="250000.00", kind="noncitizen_spouse")
        a = build_form709(gifts=[plain], reviewed=True)["schedule_a_part4"]
        self.assertEqual((a["2"], a["11"]), (D("19000.00"), D("231000.00")))
        with self.assertRaises(ValueError):
            build_form709(gifts=[gift(donee="Spouse", kind="noncitizen_spouse", treatment="qtip")],
                          reviewed=True)

    def test_split_return_with_spouse_and_charity(self):
        # Child halves 30,000 + 10,000 = 40,000 (exclusion 19,000); charity half 50,000 less 19,000 =
        # 31,000 on line 7; spouse 300,000 less 19,000 = 281,000 on line 6.
        # Line 1 = 390,000; line 2 = 57,000; line 3 = 333,000; line 8 = 312,000; line 9 = 21,000.
        elig = {fact: True for fact in FACTS}
        gifts = [{"by": "self", "donee": "Child", "amount": "60000.00", "interest": "present"},
                 {"by": "spouse", "donee": "Child", "amount": "20000.00", "interest": "present"},
                 {"by": "self", "donee": "Charity", "amount": "100000.00", "interest": "present",
                  "kind": "charitable"},
                 gift(donee="Spouse", amount="300000.00", kind="marital", spouse_us_citizen=True,
                      treatment="nonterminable")]
        a = build_form709(gifts=gifts, split_eligibility=elig, reviewed=True)["schedule_a_part4"]
        self.assertEqual((a["1"], a["2"], a["3"], a["6"], a["7"], a["8"], a["9"], a["11"]),
                         (D("390000.00"), D("57000.00"), D("333000.00"), D("281000.00"),
                          D("31000.00"), D("312000.00"), D("21000.00"), D("21000.00")))
        with self.assertRaisesRegex(ValueError, "must be split"):
            build_form709(gifts=gifts + [gift(donee="Niece", amount="5000.00")],
                          split_eligibility=elig, reviewed=True)

    def test_split_gifts_with_gst(self):
        # Grandchild: the donor's 1,000,000 and the spouse's 200,000 are split: one-half shares
        # 500,000 + 100,000 = 600,000; Schedule A exclusion 19,000, line 9 581,000. Schedule D lists
        # both halves; 19,000 nontaxable on the first, no exemption allocated: (b) 481,000 and
        # 100,000, tax 40% = 192,400 + 40,000 = 232,400 on line 10; line 11 = 813,400.
        elig = {fact: True for fact in FACTS}
        gifts = [{"by": "self", "donee": "Grandchild", "amount": "1000000.00",
                  "interest": "present", "direct_skip": True},
                 {"by": "spouse", "donee": "Grandchild", "amount": "200000.00",
                  "interest": "present", "direct_skip": True}]
        gst = {"line1": "13990000.00", "line2": "0", "line5": "0", "line6": "0",
               "items": [{"item": 1, "donee": "Grandchild", "value": "500000.00",
                          "nontaxable": "19000.00", "exemption": "0"},
                         {"item": 2, "donee": "Grandchild", "value": "100000.00",
                          "nontaxable": "0", "exemption": "0"}]}
        r = build_form709(gifts=gifts, split_eligibility=elig, gst=gst, reviewed=True)
        a = r["schedule_a_part4"]
        self.assertEqual((a["9"], a["10"], a["11"], r["part2"]["16"]),
                         (D("581000.00"), D("232400.00"), D("813400.00"), D("232400.00")))
        mixed = gifts + [{"by": "self", "donee": "Grandchild", "amount": "2000.00",
                          "interest": "present"}]
        with self.assertRaisesRegex(ValueError, "both direct skips"):
            build_form709(gifts=mixed, split_eligibility=elig, gst=gst, reviewed=True)
        bad = {**gst, "items": gst["items"][:1]}
        with self.assertRaisesRegex(ValueError, "one-half"):
            build_form709(gifts=gifts, split_eligibility=elig, gst=bad, reviewed=True)

    def test_refusals(self):
        elig = {fact: True for fact in FACTS}
        with self.assertRaisesRegex(ValueError, "2025"):
            build_form709(gifts=[gift()], reviewed=True, tax_year=2024)
        with self.assertRaises(ValueError):
            build_form709(gifts=[gift()], reviewed=False)
        with self.assertRaises(ValueError):
            build_form709(gifts=[gift()], reviewed=True, prepaid="-1")
        with self.assertRaises(ValueError):
            build_form709(gifts=[], reviewed=True)


if __name__ == "__main__":
    unittest.main()
