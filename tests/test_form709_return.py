"""Form 709 (2025) Schedules A-D and Part II. Synthetic gifts; every figure worked by hand.

Sources: f709--2025.pdf (Schedule A Part 4 lines 1-11, Schedule B lines 1-3, Schedule C
lines 1-5, Schedule D Parts 1-3, Part II lines 1-20a) and i709--2025.pdf ($19,000 annual
exclusion; $190,000 for a spouse who is not a citizen; split-gift exclusion; $13,990,000
basic exclusion and GST exemption; inclusion ratio to three decimals; 40% GST rate).
"""
import unittest
from decimal import Decimal as D

from taxora.form709_return import form709, schedule_a, schedule_b, schedule_c


def gift(part, donee, value, interest="present", **kw):
    return dict(part=part, donee=donee, value=value, interest=interest, **kw)


class ScheduleATests(unittest.TestCase):
    def test_child_charity_and_citizen_spouse(self):
        # A: 19,000 excluded of 50,000 present; 10,000 future gets none.
        # Charity 100,000 less 19,000 = 81,000 on line 7. Spouse 300,000 less 19,000 = 281,000.
        out = form709([
            gift(1, "A", "50000"), gift(1, "A", "10000", "future"),
            gift(1, "X", "100000", donee_kind="charity"),
            gift(1, "S", "300000", donee_kind="us_citizen_spouse", marital=True),
        ])
        p4 = out["schedule_a"]["part4"]
        self.assertEqual(p4["1"], D("460000.00"))
        self.assertEqual(p4["2"], D("57000.00"))
        self.assertEqual(p4["3"], D("403000.00"))
        self.assertEqual((p4["4"], p4["5"], p4["6"]), (D("300000.00"), D("19000.00"), D("281000.00")))
        self.assertEqual(p4["7"], D("81000.00"))
        self.assertEqual(p4["9"], D("41000.00"))
        self.assertEqual(p4["11"], D("41000.00"))
        p2 = out["part2"]
        # 8,200 + 24% x 1,000 = 8,440, all covered by the 5,541,800 credit.
        self.assertEqual(p2["4"], D("8440.00"))
        self.assertEqual(p2["7"], D("5541800.00"))
        self.assertEqual(p2["12"], D("8440.00"))
        self.assertEqual(p2["19"], D("0.00"))

    def test_split_gifts_and_spouse_half(self):
        out = schedule_a([
            gift(1, "B", "60000", split=True),        # (h) 30,000, (i) 30,000
            gift(1, "B", "20000", from_spouse=True),  # spouse's gift: (i) 10,000
            gift(1, "C", "30000", split=True),        # (i) 15,000, exclusion 15,000
        ], gift_splitting=True)
        self.assertEqual([r["h"] for r in out["rows"]], [D("30000.00"), D("10000.00"), D("15000.00")])
        self.assertEqual(out["exclusions_by_donee"], {"B": D("19000.00"), "C": D("15000.00")})
        self.assertEqual(out["part4"]["1"], D("55000.00"))
        self.assertEqual(out["part4"]["11"], D("21000.00"))

    def test_split_rules_refused(self):
        with self.assertRaises(ValueError):  # third-party gift left unsplit
            schedule_a([gift(1, "B", "60000", split=True), gift(1, "C", "1000")], gift_splitting=True)
        with self.assertRaises(ValueError):  # split without the election
            schedule_a([gift(1, "B", "60000", split=True)])
        with self.assertRaises(ValueError):  # spouse gift split
            schedule_a([gift(1, "S", "60000", donee_kind="us_citizen_spouse", split=True)],
                       gift_splitting=True)

    def test_noncitizen_spouse_190000(self):
        out = schedule_a([gift(1, "S", "250000", donee_kind="noncitizen_spouse")])
        self.assertEqual(out["part4"]["2"], D("190000.00"))
        self.assertEqual(out["part4"]["9"], D("60000.00"))
        with self.assertRaises(ValueError):
            schedule_a([gift(1, "S", "250000", donee_kind="noncitizen_spouse", marital=True)])

    def test_mixed_donee_refused(self):
        with self.assertRaises(ValueError):
            schedule_a([gift(1, "G", "1000"), gift(2, "G", "1000")])
        with self.assertRaises(ValueError):
            schedule_a([gift(1, "A", "1000"), gift(1, "A", "1000", donee_kind="charity")])


class PriorPeriodAndCreditTests(unittest.TestCase):
    def test_schedule_b_specific_exemption_over_30000(self):
        out = schedule_b([
            {"specific_exemption": "30000", "taxable_gifts": "50000"},
            {"specific_exemption": "6000", "taxable_gifts": "20000"},
        ])
        self.assertEqual((out["1d"], out["1e"], out["2"], out["3"]),
                         (D("36000.00"), D("70000.00"), D("6000.00"), D("76000.00")))

    def test_prior_gifts_credit_and_overpayment(self):
        # Prior taxable 13,980,000, credit used 5,537,800. Line 3 14,021,000.
        # Line 4 = 345,800 + 40% x 13,021,000 = 5,554,200; line 6 = 16,400.
        # Line 9 = 5,541,800 - 5,537,800 = 4,000; line 15 = 12,400; prepaid 15,000 -> 20a 2,600.
        out = form709([gift(1, "A", "60000")],
                      prior_periods=[{"credit": "5537800", "taxable_gifts": "13980000"}],
                      prepaid="15000")
        p2 = out["part2"]
        self.assertEqual(p2["1"], D("41000.00"))
        self.assertEqual(p2["4"], D("5554200.00"))
        self.assertEqual(p2["6"], D("16400.00"))
        self.assertEqual(p2["9"], D("4000.00"))
        self.assertEqual(p2["15"], D("12400.00"))
        self.assertEqual(p2["19"], D("0.00"))
        self.assertEqual(p2["20a"], D("2600.00"))

    def test_schedule_c_dsue(self):
        out = schedule_c(dsue_applied="1000000")
        # 345,800 + 40% x 13,990,000 = 5,941,800.
        self.assertEqual((out["4"], out["5"]), (D("14990000.00"), D("5941800.00")))
        self.assertEqual(schedule_c()["5"], D("5541800.00"))

    def test_nonresident_gets_no_credit_and_1976_exemption(self):
        out = form709([gift(1, "A", "60000")], nonresident_noncitizen=True)
        self.assertEqual(out["part2"]["7"], D("0.00"))
        self.assertEqual(out["part2"]["19"], D("8440.00"))
        with self.assertRaises(ValueError):
            form709([gift(1, "A", "60000")], nonresident_noncitizen=True, dsue_applied="1")
        out = form709([gift(1, "A", "60000")], specific_exemption_1976="30000")
        self.assertEqual(out["part2"]["10"], D("6000.00"))


class GstTests(unittest.TestCase):
    def test_automatic_allocation_zero_ratio(self):
        out = form709([gift(2, "G", "1019000")])
        d = out["schedule_d"]
        self.assertEqual(d["part1"][0]["e"], D("1000000.00"))
        self.assertEqual(d["part3"][0]["c"], D("1000000.00"))
        self.assertEqual(d["part3"][0]["e"], D("0.000"))
        self.assertEqual(d["gst_tax"], D("0.00"))
        self.assertEqual(d["part2"]["8"], D("12990000.00"))

    def test_partial_allocation_grosses_up_line_10(self):
        # Net 500,000, allocated 200,000: (d) .400, (e) .600, (f) .24, tax 120,000.
        out = form709([gift(2, "H", "519000", gst_allocated="200000")])
        d = out["schedule_d"]["part3"][0]
        self.assertEqual((d["d"], d["e"], d["f"], d["g"]),
                         (D("0.400"), D("0.600"), D("0.24000"), D("120000.00")))
        p4 = out["schedule_a"]["part4"]
        self.assertEqual((p4["9"], p4["10"], p4["11"]), (D("500000.00"), D("120000.00"), D("620000.00")))
        p2 = out["part2"]
        # Tax on 620,000 = 155,800 + 37% x 120,000 = 200,200; credit covers it; line 16 120,000.
        self.assertEqual(p2["4"], D("200200.00"))
        self.assertEqual(p2["15"], D("0.00"))
        self.assertEqual(p2["16"], D("120000.00"))
        self.assertEqual(p2["19"], D("120000.00"))
        self.assertEqual(out["schedule_d"]["part2"]["8"], D("13790000.00"))

    def test_ratio_rounded_to_three_places(self):
        out = form709([gift(2, "H", "319000", gst_allocated="100000")])
        d = out["schedule_d"]["part3"][0]
        # 100,000 / 300,000 = .333; inclusion .667; rate .2668; tax 80,040.
        self.assertEqual((d["d"], d["e"], d["g"]), (D("0.333"), D("0.667"), D("80040.00")))

    def test_automatic_allocation_limited_by_prior_use(self):
        out = form709([gift(2, "H", "519000")], prior_gst_used="13900000")
        d = out["schedule_d"]["part3"][0]
        # 90,000 left: .180, inclusion .820, rate .328, tax 164,000.
        self.assertEqual((d["c"], d["d"], d["g"]), (D("90000.00"), D("0.180"), D("164000.00")))
        with self.assertRaises(ValueError):
            form709([gift(2, "H", "519000", gst_allocated="200000")], prior_gst_used="13900000")

    def test_trust_without_gst_exclusion(self):
        out = form709([gift(2, "T", "100000", gst_exclusion_allowed=False, gst_allocated="0")])
        d = out["schedule_d"]
        self.assertEqual(d["part1"][0]["d"], D("0.00"))
        self.assertEqual(d["gst_tax"], D("40000.00"))
        # Gift tax still takes the 19,000 annual exclusion: line 9 81,000 + line 10 40,000.
        self.assertEqual(out["schedule_a"]["part4"]["11"], D("121000.00"))


if __name__ == "__main__":
    unittest.main()
