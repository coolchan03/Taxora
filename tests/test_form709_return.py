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
        r = build_form709(gifts=[gift(amount="1019000.00")], reviewed=True,
                          prior_credits="1000000.00", specific_exemption="500000.00",
                          foreign_credit="250.00", prepaid="1000.00")
        p2 = r["part2"]
        # credit 5,541,800 - prior 1,000,000 = 4,541,800; less specific exemption 500,000 = 4,041,800.
        # Tax 345,800 is below that, so line 12 = 345,800; foreign credit makes line 15 = 0.
        self.assertEqual((p2["8"], p2["9"], p2["10"], p2["11"], p2["12"], p2["13"], p2["14"]),
                         (D("1000000.00"), D("4541800.00"), D("500000.00"), D("4041800.00"),
                          D("345800.00"), D("250.00"), D("346050.00")))

    def test_refusals(self):
        elig = {fact: True for fact in FACTS}
        with self.assertRaisesRegex(ValueError, "2024 and 2025"):
            build_form709(gifts=[gift()], reviewed=True, tax_year=2023)
        with self.assertRaises(ValueError):
            build_form709(gifts=[gift()], reviewed=False)
        with self.assertRaisesRegex(ValueError, "split gifts with GST"):
            build_form709(gifts=[{"by": "self", "donee": "Child", "amount": "100.00",
                                  "interest": "present"}],
                          split_eligibility=elig, reviewed=True,
                          gst={"line1": "100", "line2": "0", "line5": "0", "line6": "0", "items": []})
        with self.assertRaises(ValueError):
            build_form709(gifts=[gift()], reviewed=True, prepaid="-1")
        with self.assertRaises(ValueError):
            build_form709(gifts=[], reviewed=True)


if __name__ == "__main__":
    unittest.main()
