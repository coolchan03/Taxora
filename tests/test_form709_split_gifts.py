"""Form 709 split gifts (taxora/form709_split_gifts.py), hand-checked against the instructions' rule."""
import unittest
from decimal import Decimal as D

from taxora.form709_split_gifts import FACTS, split_schedule_a_part4

ELIG = {f: True for f in FACTS}


def run(gifts, **kw):
    a = dict(gifts=gifts, eligibility=dict(ELIG), reviewed=True)
    a.update(kw)
    return split_schedule_a_part4(**a)


def g(by, donee, amount, interest="present"):
    return {"by": by, "donee": donee, "amount": amount, "interest": interest}


class SplitTests(unittest.TestCase):
    def test_both_spouses_give_30000_to_same_child(self):
        r = run([g("self", "Child", "30000.00"), g("spouse", "Child", "30000.00")])
        # Halves 15,000 + 15,000 = 30,000 on this return; exclusion 19,000; taxable 11,000.
        self.assertEqual((r["1"], r["2"], r["3"], r["11"]), (D("30000.00"), D("19000.00"), D("11000.00"),
                                                              D("11000.00")))
        self.assertEqual(r["column_g_total"], D("60000.00"))

    def test_only_one_spouse_gives_38000(self):
        # 38,000 gift split: 19,000 each, fully excluded on each return.
        r = run([g("self", "Child", "38000.00")])
        self.assertEqual((r["1"], r["2"], r["11"]), (D("19000.00"), D("19000.00"), D("0.00")))

    def test_future_interest_not_excluded(self):
        r = run([g("self", "Trust", "10000.00", interest="future")])
        self.assertEqual((r["1"], r["2"], r["11"]), (D("5000.00"), D("0.00"), D("5000.00")))

    def test_two_donees(self):
        r = run([g("self", "A", "50000.00"), g("spouse", "B", "10000.00")])
        # A: 25,000 - 19,000 = 6,000; B: 5,000 fully excluded; taxable 6,000.
        self.assertEqual((r["1"], r["2"], r["11"]), (D("30000.00"), D("24000.00"), D("6000.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "whole cent"):
            run([g("self", "A", "100.01")])
        for fact in FACTS:
            bad = dict(ELIG, **{fact: False})
            with self.assertRaisesRegex(ValueError, fact):
                run([g("self", "A", "100.00")], eligibility=bad)
        with self.assertRaises(ValueError):
            run([g("friend", "A", "100.00")])
        with self.assertRaises(ValueError):
            run([])
        with self.assertRaises(ValueError):
            run([g("self", "A", "100.00")], reviewed=False)


if __name__ == "__main__":
    unittest.main()
