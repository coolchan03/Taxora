"""Form 1120-S (2025) page 1 item I and Schedule K-1 Parts I-II items D, F2, F3, G, H and I.

Sources: 2025 Form 1120-S page 1 item I; Instructions for Form 1120-S (2025), Schedule K-1
Part I item D and Part II items F2, F3, G, H and I (references/federal/irs/2025/i1120s--2025.pdf).
The item G and H example is the instructions' own: A and B each hold 50 of 100 shares for half the
year, then C buys 10 shares from each, so A, B and C hold 40, 40 and 20; item G is 45%, 45% and 10%.
IRS ATS 1120-S scenario 5 prints page 1 item I as 2 and K-1 item G as 50% for each shareholder.
"""

import copy
import unittest
from decimal import Decimal as D
from fractions import Fraction

from taxora.form1120s_k1_parts import build as parts
from taxora.form1120s_return import build
from taxora.individual_payroll import WorkpaperError

from test_form1120s_return import ats5, balances


def schedule_l(line19_begin="0", line19_end="0"):
    return {"beginning": {"19": D(line19_begin), "15": D("0")}, "ending": {"19": D(line19_end), "15": D("1000")}}


def instructions_example(holders=None, sl=None):
    holders = holders or {o: {"name": o, "tin": "000-00-000" + str(i)} for i, o in enumerate("ABC", 1)}
    return parts(owners=["A", "B", "C"],
                 weights={"A": Fraction(9, 20), "B": Fraction(9, 20), "C": Fraction(1, 10)},
                 periods=[{"outstanding_shares": 100, "holdings": {"A": 50, "B": 50}},
                          {"outstanding_shares": 100, "holdings": {"A": 40, "B": 40, "C": 20}}],
                 holders=holders, schedule_l=sl or schedule_l())


class InstructionsExample(unittest.TestCase):
    def test_items_d_g_h(self):
        head, k1, open_items = instructions_example()
        self.assertEqual(head, {"I": 3, "F": D("1000")})
        self.assertEqual([k1[o]["G"] for o in "ABC"], [D("45.0000"), D("45.0000"), D("10.0000")])
        self.assertEqual(k1["A"]["H"], {"beginning": 50, "ending": 40})
        self.assertEqual(k1["C"]["H"], {"beginning": 0, "ending": 20})
        self.assertEqual(k1["B"]["D"], {"beginning": 100, "ending": 100})
        self.assertEqual((k1["A"]["F3"], k1["A"]["F2"]), ("individual", None))
        self.assertEqual(open_items, [])

    def test_day_weighted_percent_rounds_to_four_places(self):
        # 2025 has 365 days: 50 of 100 shares for 183 days then 40 for 182 days is 16,430/36,500.
        head, k1, _ = parts(owners=["A", "B"], weights={"A": Fraction(16430, 36500), "B": Fraction(20070, 36500)},
                            periods=[{"outstanding_shares": 100, "holdings": {"A": 50, "B": 50}},
                                     {"outstanding_shares": 100, "holdings": {"A": 40, "B": 60}}],
                            holders={"A": {"name": "A", "tin": "1"}, "B": {"name": "B", "tin": "2"}},
                            schedule_l=schedule_l())
        self.assertEqual((k1["A"]["G"], k1["B"]["G"]), (D("45.0137"), D("54.9863")))
        self.assertEqual(k1["A"]["G_exact"], {"numerator": 1643, "denominator": 3650})


class ItemsF2F3(unittest.TestCase):
    def holders(self, **a):
        h = {o: {"name": o, "tin": "000-00-000" + str(i)} for i, o in enumerate("ABC", 1)}
        h["A"].update(a)
        return h

    def test_grantor_trust_needs_its_owner(self):
        with self.assertRaisesRegex(WorkpaperError, "item F2 needs beneficial_owner"):
            instructions_example(self.holders(kind="grantor_trust"))
        _, k1, _ = instructions_example(self.holders(kind="grantor_trust",
                                                     beneficial_owner={"name": "Grantor", "tin": "000-00-0009"}))
        self.assertEqual(k1["A"]["F2"], {"name": "Grantor", "tin": "000-00-0009"})

    def test_esbt_and_estate_repeat_items_e_and_f1(self):
        for kind in ("esbt", "estate"):
            _, k1, _ = instructions_example(self.holders(kind=kind))
            self.assertEqual(k1["A"]["F2"], {"name": "A", "tin": "000-00-0001"})
            with self.assertRaisesRegex(WorkpaperError, "takes no separate beneficial owner"):
                instructions_example(self.holders(kind=kind, beneficial_owner={"name": "X", "tin": "9"}))

    def test_unknown_kind_refused(self):
        with self.assertRaisesRegex(WorkpaperError, "kind must be one of"):
            instructions_example(self.holders(kind="partnership"))


class ItemI(unittest.TestCase):
    def test_loans_reconcile_to_schedule_l_line_19(self):
        h = {o: {"name": o, "tin": "1"} for o in "ABC"}
        h["A"]["loans"] = {"ending": "5000"}
        _, k1, open_items = instructions_example(h, schedule_l(line19_end="5000"))
        self.assertEqual(k1["A"]["I"], {"beginning": D("0"), "ending": D("5000")})
        self.assertEqual(open_items, [])
        _, _, open_items = instructions_example(h, schedule_l(line19_end="4000"))
        self.assertEqual(len(open_items), 1)
        self.assertIn("line 19 at ending of year (4,000.00)", open_items[0])

    def test_negative_or_unknown_loan_refused(self):
        h = {o: {"name": o, "tin": "1"} for o in "ABC"}
        h["A"]["loans"] = {"ending": "-1"}
        with self.assertRaisesRegex(WorkpaperError, "can't be negative"):
            instructions_example(h)
        h["A"]["loans"] = {"middle": "1"}
        with self.assertRaisesRegex(WorkpaperError, "only beginning and ending"):
            instructions_example(h)


class InTheReturn(unittest.TestCase):
    def test_ats5_items(self):
        r = build(ats5())
        self.assertEqual(r["header_items"], {"I": 2, "F": D("498010")})
        for pid in ("SH1", "SH5"):
            p = r["k1_parts"][pid]
            self.assertEqual(p["G"], D("50.0000"))
            self.assertEqual((p["D"], p["H"]), ({"beginning": 100, "ending": 100}, {"beginning": 50, "ending": 50}))

    def test_shareholder_loan_in_the_return(self):
        q = copy.deepcopy(ats5())
        q["shareholders"]["SH1"]["loans"] = {"beginning": "0", "ending": "5000"}
        r = build(q)
        self.assertTrue(any("line 19 at ending" in item for item in r["open_items"]))
        end = {k: v for k, v in q["schedule_l"]["ending"].items()}
        end["19"], end["20"] = "5000", "31947"   # move 5,000 from line 20 so line 27 is unchanged
        q["schedule_l"]["ending"] = end
        r = build(q)
        self.assertFalse(any("line 19" in item for item in r["open_items"]))
        self.assertEqual(r["k1_parts"]["SH1"]["I"]["ending"], D("5000"))

    def test_unknown_shareholder_field_refused(self):
        q = copy.deepcopy(ats5())
        q["shareholders"]["SH1"]["percent"] = "50"
        with self.assertRaisesRegex(WorkpaperError, "needs a name and TIN"):
            build(q)


if __name__ == "__main__":
    unittest.main()
