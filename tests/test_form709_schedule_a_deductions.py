"""Form 709 Schedule A Part 4 marital and charitable deductions
(taxora/form709_schedule_a_deductions.py). Synthetic values, hand-checked.
Source: f709--2025.pdf Schedule A Part 4; i709--2025.pdf Lines 4, 5 and 7."""
import unittest
from decimal import Decimal as D

from taxora.form709_schedule_a_deductions import schedule_a_part4_deductions as run
from taxora.form709_tax import gift_tax


def g(donee, amount, kind="other", interest="present", **kw):
    return {"donee": donee, "amount": amount, "interest": interest, "kind": kind, **kw}


SP = dict(spouse_us_citizen=True, treatment="nonterminable")


class DeductionTests(unittest.TestCase):
    def test_hand_case(self):
        # Child 30,000 present: excl 19,000. Spouse 500,000 present, nonterminable: excl 19,000.
        # Charity 10,000 present: excl 10,000. Total 540,000; exclusions 48,000; 3 = 492,000;
        # 4 = 500,000; 5 = 19,000; 6 = 481,000; 7 = 0; 8 = 481,000; 9 = 11,000; 11 = 11,000.
        r = run(gifts=[g("Child", "30000.00"), g("Spouse", "500000.00", "marital", **SP),
                       g("Charity", "10000.00", "charitable")], reviewed=True)
        self.assertEqual((r["1"], r["2"], r["3"], r["4"], r["5"], r["6"], r["7"], r["8"],
                          r["9"], r["11"]),
                         (D("540000.00"), D("48000.00"), D("492000.00"), D("500000.00"),
                          D("19000.00"), D("481000.00"), D("0.00"), D("481000.00"),
                          D("11000.00"), D("11000.00")))

    def test_charitable_line_7_is_gift_less_exclusion(self):
        # Charity 50,000 present: excl 19,000; line 7 = 31,000; 3 = 31,000 so 9 = 0.
        r = run(gifts=[g("Charity", "50000.00", "charitable")], reviewed=True)
        self.assertEqual((r["3"], r["7"], r["9"]), (D("31000.00"), D("31000.00"), D("0.00")))

    def test_qtip_future_interest_gets_no_exclusion(self):
        r = run(gifts=[g("Spouse", "400000.00", "marital", "future", spouse_us_citizen=True,
                         treatment="qtip")], reviewed=True)
        self.assertEqual((r["2"], r["5"], r["6"], r["9"]), (D("0.00"), D("0.00"), D("400000.00"),
                                                            D("0.00")))

    def test_feeds_gift_tax_line_1(self):
        r = run(gifts=[g("Child", "519000.00")], reviewed=True)  # 500,000 taxable
        t = gift_tax(sched_a_line11_current_taxable=str(r["11"]))
        # tentative tax on 500,000 = 155,800 (table); credit 5,541,800 covers it so line 19 = 0.
        self.assertEqual(t["4"], D("155800"))
        self.assertEqual(t["19"], D("0.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "citizen"):
            run(gifts=[g("Spouse", "1.00", "marital", spouse_us_citizen=False,
                         treatment="nonterminable")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "terminable"):
            run(gifts=[g("Spouse", "1.00", "marital", spouse_us_citizen=True)], reviewed=True)
        with self.assertRaisesRegex(ValueError, "different kinds"):
            run(gifts=[g("Spouse", "1.00", "marital", **SP), g("Spouse", "1.00")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "split"):
            run(gifts=[g("A", "1.00", split=True)], reviewed=True)
        with self.assertRaisesRegex(ValueError, "Schedule D"):
            run(gifts=[g("A", "1.00")], gst_tax_payable="1.00", reviewed=True)
        with self.assertRaises(ValueError):
            run(gifts=[g("A", "1.00", kind="gift")], reviewed=True)
        with self.assertRaises(ValueError):
            run(gifts=[g("A", "1.00")], reviewed=False)


if __name__ == "__main__":
    unittest.main()


class MaritalShareTests(unittest.TestCase):
    def test_fractional_qtip_and_annuity_election_out(self):
        # QTIP trust 600,000 (future interest), 40% elected: line 4 = 240,000; line 9 = 360,000.
        r = run(gifts=[g("Spouse", "600000.00", "marital", "future", spouse_us_citizen=True, treatment="qtip",
                         deductible_fraction="0.4")], reviewed=True)
        self.assertEqual((r["4"], r["6"], r["9"]), (D("240000.00"), D("240000.00"), D("360000.00")))
        # A joint and survivor annuity is deducted unless elected out on line 12.
        jsa = dict(spouse_us_citizen=True, treatment="joint_survivor_annuity")
        r = run(gifts=[g("Spouse", "100000.00", "marital", "future", **jsa)], reviewed=True)
        self.assertEqual(r["9"], D("0.00"))
        r = run(gifts=[g("Spouse", "100000.00", "marital", "future", elect_out=True, item="Part 1, 2", **jsa)],
                reviewed=True)
        self.assertEqual((r["4"], r["9"], r["line12_elect_out"]), (D("0.00"), D("100000.00"), ["Part 1, 2"]))
        for bad in ({"item": None}, {"item": "Part 1, 2", "special_qtip": True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(gifts=[g("Spouse", "1.00", "marital", "future", elect_out=True, **{**jsa, **bad})], reviewed=True)

    def test_share_refusals(self):
        with self.assertRaises(ValueError):  # partial share with an exclusion
            run(gifts=[g("Spouse", "100000.00", "marital", spouse_us_citizen=True, treatment="life_estate_power",
                         deductible_fraction="0.5")], reviewed=True)
        for bad in ({"deductible_fraction": "1"}, {"elect_out": True}, {"special_qtip": True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(gifts=[g("Spouse", "1.00", "marital", "future", **{**SP, **bad})], reviewed=True)
