"""Form 709 Schedule D (taxora/form709_schedule_d.py). Synthetic values, hand-checked.
Source: f709--2025.pdf Schedule D; i709--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form709_schedule_d import schedule_d


def run(**kw):
    a = dict(line1="13990000.00", line2="0", line5="0", line6="0", items=[], reviewed=True)
    a.update(kw)
    return schedule_d(**a)


def item(value, nontaxable="0", exemption="0", donee="Grandchild", n=1):
    return {"item": n, "donee": donee, "value": value, "nontaxable": nontaxable,
            "exemption": exemption}


class ScheduleDTests(unittest.TestCase):
    def test_hand_case_partial_exemption(self):
        # Value 1,019,000, nontaxable 19,000 -> b = 1,000,000; exemption 400,000.
        # d = 0.400; e = 0.600; f = 0.240; g = 1,000,000 x 0.240 = 240,000.
        r = run(items=[item("1019000.00", "19000.00", "400000.00")])
        row = r["rows"][0]
        self.assertEqual((row["b"], row["d"], row["e"], row["f"], row["g"]),
                         (D("1000000.00"), D("0.400"), D("0.600"), D("0.2400"), D("240000.00")))
        self.assertEqual((r["part2"]["4"], r["part2"]["8"], r["total_gst_tax"]),
                         (D("400000.00"), D("13590000.00"), D("240000.00")))

    def test_fully_exempt_item_has_zero_tax(self):
        r = run(items=[item("500000.00", exemption="500000.00")])
        self.assertEqual((r["rows"][0]["e"], r["total_gst_tax"]), (D("0.000"), D("0.00")))

    def test_rounding_third_decimal(self):
        # 1/3: c = 100,000 of b = 300,000 -> d = 0.333; e = 0.667; f = 0.2668; g = 80,040.00.
        r = run(items=[item("300000.00", exemption="100000.00")])
        self.assertEqual((r["rows"][0]["d"], r["total_gst_tax"]),
                         (D("0.333"), D("80040.00")))

    def test_feeds_gift_tax_line_16(self):
        from taxora.form709_tax import gift_tax
        r = run(items=[item("1000000.00")])
        # 40% x 1,000,000 = 400,000 GST tax on an unexempted direct skip.
        t = gift_tax(sched_a_line11_current_taxable="1000000.00",
                     line16_gst_tax=str(r["part2_line_16"]))
        self.assertEqual(r["total_gst_tax"], D("400000.00"))
        self.assertEqual(t["17"], D("400000.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "column c"):
            run(items=[item("1000.00", exemption="1000.01")])
        with self.assertRaisesRegex(ValueError, "line 7"):
            run(line2="13990000.00", items=[item("1000.00", exemption="1000.00")])
        with self.assertRaisesRegex(ValueError, "13,990,000"):
            run(line1="13990000.01")
        with self.assertRaisesRegex(ValueError, r"19,000"):
            run(items=[item("100000.00", "19000.00", n=1), item("100000.00", "0.01", n=2)])
        with self.assertRaisesRegex(ValueError, "donee"):
            run(items=[{"item": 1, "value": "1.00", "nontaxable": "0", "exemption": "0"}])
        with self.assertRaises(ValueError):
            run(line5=None)
        with self.assertRaises(ValueError):
            run(reviewed=False)



class AutomaticAllocationTests(unittest.TestCase):
    """Section 2632(c) automatic allocation (i709 2025 Schedule D line 5, Schedule A Part 3 column (n))."""

    def skip(self, n, value, gst_trust=True, election=None):
        return {"item": n, "value": value, "gst_trust": gst_trust, "election": election}

    def test_unused_exemption_goes_to_gst_trusts_in_order(self):
        # Exemption left after a 1,000,000 direct skip allocation: 13,990,000 - 10,000,000 (line 2)
        # - 1,000,000 = 2,990,000. Trust 1 (2,000,000) takes it all; trust 2 (500,000, elected out) gets
        # none; a non-GST trust gets none unless election 3; trust 4 (1,500,000) takes the last 990,000.
        r = run(line2="10000000", line5=None, items=[item("1000000.00", exemption="1000000.00")],
                indirect_skips=[self.skip(1, "2000000"), self.skip(2, "500000", election="1"),
                                self.skip(3, "300000", gst_trust=False), self.skip(4, "1500000")])
        self.assertEqual([a["allocated"] for a in r["automatic_allocation"]],
                         [D("2000000.00"), D("0.00"), D("0.00"), D("990000.00")])
        self.assertEqual((r["part2"]["5"], r["part2"]["7"], r["part2"]["8"]),
                         (D("2990000.00"), D("3990000.00"), D("0.00")))
        # Line 6 is taken first: 500,000 of other allocations leave 2,490,000 for a 3,000,000 indirect skip.
        r = run(line2="10000000", line5=None, line6="500000", items=[item("1000000.00", exemption="1000000.00")],
                indirect_skips=[self.skip(1, "3000000")])
        self.assertEqual((r["part2"]["5"], r["part2"]["7"]), (D("2490000.00"), D("3990000.00")))
        r = run(line5=None, indirect_skips=[self.skip(1, "300000", gst_trust=False, election="3")])
        self.assertEqual(r["part2"]["5"], D("300000.00"))
        with self.assertRaises(ValueError):  # line 5 entered and figured
            run(line5="1", indirect_skips=[])

    def test_direct_skip_to_trust_exclusion(self):
        ok = dict(item("50000.00", nontaxable="19000.00"), to_trust=True, section_2642c2_met=True)
        self.assertEqual(run(items=[ok])["rows"][0]["b"], D("31000.00"))
        with self.assertRaises(ValueError):
            run(items=[dict(ok, section_2642c2_met=False)])


if __name__ == "__main__":
    unittest.main()


class EtipTests(unittest.TestCase):
    def test_etip_close_values(self):
        from taxora.form709_schedule_d import schedule_d
        base = {"item": "1", "donee": "Granddaughter", "exemption": "0",
                "etip_close": {"closed_on": "2025-06-30", "value_at_close": "800000", "late_filed_value": None,
                               "gift_year": 2015, "schedule_a_item": "3"}}
        r = schedule_d(line1="13990000", line2="0", line5="0", line6="0", items=[base], reviewed=True)
        # 800,000 at 40% with no exemption = 320,000.
        self.assertEqual(r["rows"][0]["g"], D("320000.00"))
        late = dict(base, exemption="100000", etip_close=dict(base["etip_close"], late_filed_value="900000"))
        with self.assertRaises(ValueError):
            schedule_d(line1="13990000", line2="0", line5="0", line6="0", reviewed=True,
                       items=[dict(late, exemption="0")])
        r = schedule_d(line1="13990000", line2="0", line5="0", line6="0", items=[late], reviewed=True)
        self.assertEqual(r["rows"][0]["b"], D("900000.00"))
        with self.assertRaises(ValueError):
            schedule_d(line1="13990000", line2="0", line5="0", line6="0", reviewed=True,
                       items=[{"item": "2", "donee": "G", "value": "1", "nontaxable": "0", "exemption": "0",
                               "etip_open": True}])
