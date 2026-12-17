"""Form 7203 Parts I-III from a Schedule K-1 (Form 1120-S), several loans (taxora/form7203.py).

Hand-checked against Form 7203 (Rev. December 2022) line arithmetic and the Instructions for
Form 7203 (Rev. December 2022): line 3/Part III sign split, line 6 = box 16D, line 8a = box 16C,
line 23 net increase applied to repaid debt first then by reduction (Regs. 1.1367-2(c)(2)),
line 28 and line 30 prorated by loan basis (Regs. 1.1367-2(b)(3)), Part III columns (c)-(e).
Box 16 code F to line 46 per the 2025 Shareholder's Instructions for Schedule K-1 (Form 1120-S).
"""
import unittest
from decimal import Decimal as D

from taxora.form7203 import form7203, k1_lines


def loan(loan_id, kind="formal", l16="0", l17="0", l19="0", l21="0"):
    return {"loan_id": loan_id, "kind": kind, "16": l16, "17": l17, "19": l19, "21": l21}


class PartI(unittest.TestCase):
    def test_income_distributions_nondeductibles(self):
        # 10,000 + 5,000 + 200 + 100 = 15,300; less 4,000 = 11,300; less 300 = 11,000.
        r = form7203(k1={"1": "5000", "4": "200", "16": {"A": "100", "C": "300", "D": "4000"}},
                     beginning_stock_basis="10000")
        p = r["part1"]
        self.assertEqual((p["3a"], p["3d"], p["3k"], p["4"], p["5"], p["6"], p["7"], p["8a"], p["9"],
                          p["10"], p["11"], p["15"]),
                         (D("5000"), D("200"), D("100"), D("5300"), D("15300"), D("4000"), D("11300"),
                          D("300"), D("300"), D("11000"), D("0"), D("11000")))
        self.assertEqual(r["distribution_gain"], D("0"))

    def test_distribution_above_basis(self):
        # Line 5 1,500 < 2,000 distributed: 500 capital gain, lines 8-14 skipped, line 15 0.
        # Box 16C 200 then reduces the loan: line 28 = min(200 - 0, 1,000) = 200, line 31 800.
        r = form7203(k1={"1": "500", "16": {"C": "200", "D": "2000"}}, beginning_stock_basis="1000",
                     loans=[loan("L1", l16="1000", l21="1000")])
        self.assertEqual((r["part1"]["7"], r["part1"]["9"], r["part1"]["15"], r["distribution_gain"]),
                         (D("0"), D("0"), D("0"), D("500")))
        l1 = r["part2"]["loans"][0]
        self.assertEqual((l1["28"], l1["29"], l1["31"]), (D("200"), D("800"), D("800")))

    def test_k1_mapping(self):
        inc, loss, _ = k1_lines({"2": "-300", "3": "25", "5a": "60", "6": "7", "7": "-100", "8a": "400",
                                  "9": "-40", "10": {"A": "50", "ZZ": "-20"}, "11": "70",
                                  "12": {"A": "11", "D": "4", "H": "30", "J": "10", "Z": "5"},
                                  "16": {"B": "9", "F": "15"}})
        self.assertEqual({k: v for k, v in inc.items() if v},
                         {"3c": D("25"), "3e": D("60"), "3f": D("7"), "3g": D("400"), "3i": D("50"),
                          "3k": D("9")})
        self.assertEqual({k: v for k, v in loss.items() if v},
                         {"36": D("300"), "38": D("100"), "39": D("40"), "40": D("20"), "41": D("70"),
                          "42": D("15"), "43": D("30"), "44": D("10"), "45": D("5"), "46": D("15")})


class LossesAndDebt(unittest.TestCase):
    def test_pro_rata_on_stock_then_two_loans(self):
        # Stock: 2,000 - 500 = 1,500 for losses. Column (a)+(b): line 35 9,000 + 1,000, line 42 1,000.
        # Column (c): 1,500 x 10/11 = 1,363.64 and 136.36. Rest 8,636.36 and 863.64.
        # Debt 5,000 + 3,000 = 8,000: 8,000 x 8,636.36/9,500 = 7,272.72 and 727.28.
        # Column (e): 1,363.64 and 136.36. Line 30: 5,000 and 3,000 by loan basis.
        r = form7203(k1={"1": "-9000", "12": {"A": "1000"}, "16": {"C": "500"}},
                     beginning_stock_basis="2000", carryover={"35": "1000"},
                     loans=[loan("L1", l16="5000", l21="5000"), loan("L2", "open", l16="3000", l21="3000")])
        p3 = r["part3"]
        self.assertEqual((p3["35"]["c"], p3["42"]["c"], p3["35"]["d"], p3["42"]["d"],
                          p3["35"]["e"], p3["42"]["e"]),
                         (D("1363.64"), D("136.36"), D("7272.72"), D("727.28"), D("1363.64"), D("136.36")))
        self.assertEqual((p3["47"]["c"], p3["47"]["d"], p3["47"]["e"]), (D("1500"), D("8000"), D("1500")))
        self.assertEqual((r["part1"]["10"], r["part1"]["11"], r["part1"]["15"]), (D("1500"), D("1500"), D("0")))
        self.assertEqual([(x["30"], x["31"]) for x in r["part2"]["loans"]],
                         [(D("5000"), D("0")), (D("3000"), D("0"))])
        self.assertEqual(r["suspended_losses"], {"35": D("1363.64"), "42": D("136.36")})

    def test_restoration_repaid_loan_first(self):
        # Net increase 10,000. Repaid L1 restored by its whole 4,000 reduction, then L2 by 4,000.
        # Line 12 8,000; line 15 10,000 - 8,000 = 2,000. L1: 24 = 6,000, ratio 1, no gain.
        r = form7203(k1={"1": "10000"}, beginning_stock_basis="0",
                     loans=[loan("L1", l16="6000", l19="3000", l21="2000"), loan("L2", l16="5000", l21="1000")])
        l1, l2 = r["part2"]["loans"]
        self.assertEqual((l1["23"], l1["24"], l1["26"], l1["27"], l1["20"], l1["31"], l1["34"]),
                         (D("4000"), D("6000"), D("3000"), D("3000"), D("3000"), D("3000"), D("0")))
        self.assertEqual((l2["23"], l2["31"]), (D("4000"), D("5000")))
        self.assertEqual((r["part1"]["12"], r["part1"]["15"]), (D("8000"), D("2000")))

    def test_restoration_short(self):
        # Net increase 5,000: L1 4,000, L2 1,000; stock ends at 0. Net increase 3,000: L1 only,
        # 24 = 5,000, 25 = 5/6, 26 = 2,500, capital gain 500.
        r = form7203(k1={"1": "5000"}, beginning_stock_basis="0",
                     loans=[loan("L1", l16="6000", l19="3000", l21="2000"), loan("L2", l16="5000", l21="1000")])
        self.assertEqual([x["23"] for x in r["part2"]["loans"]], [D("4000"), D("1000")])
        self.assertEqual(r["part1"]["15"], D("0"))
        r = form7203(k1={"1": "3000"}, beginning_stock_basis="0",
                     loans=[loan("L1", l16="6000", l19="3000", l21="2000"), loan("L2", l16="5000", l21="1000")])
        l1 = r["part2"]["loans"][0]
        self.assertEqual((l1["23"], l1["24"], l1["26"], l1["34"]), (D("3000"), D("5000"), D("2500"), D("500")))
        self.assertEqual(r["repayment_gain"], {"capital": D("500"), "ordinary": D("0")})

    def test_two_repaid_loans_share_by_reduction(self):
        # Reductions 4,000 and 2,000, net increase 3,000: 2,000 and 1,000.
        r = form7203(k1={"1": "3000"}, beginning_stock_basis="0",
                     loans=[loan("L1", l16="6000", l19="1000", l21="2000"),
                            loan("L2", "open", l16="3000", l19="500", l21="1000")])
        l1, l2 = r["part2"]["loans"]
        self.assertEqual((l1["23"], l2["23"]), (D("2000"), D("1000")))
        # L2: 24 = 2,000, 18 = 3,000, 26 = 500 x 2/3 = 333.33, ordinary gain 166.67.
        self.assertEqual((l2["26"], l2["34"]), (D("333.33"), D("166.67")))
        self.assertEqual(r["repayment_gain"]["ordinary"], D("166.67"))

    def test_refusals(self):
        bad = [dict(k1={"13": "1"}), dict(k1={"12": {"K": "1"}}), dict(k1={"4": "-1"}),
               dict(k1={}, election_1367_1g=True), dict(k1={}, carryover={"47": "1"}),
               dict(k1={"16": {"E": "100"}}, loans=[loan("L1", l16="500", l19="50", l21="500")]),
               dict(k1={}, loans=[loan("L1", l16="100", l21="200")]),
               dict(k1={}, loans=[loan("L1", l16="100", l19="200", l21="100")]),
               dict(k1={}, loans=[loan("L1", "open", l16="100", l17="10", l19="5", l21="100")]),
               dict(k1={}, loans=[loan("L1", "note", l16="100", l21="100")]),
               dict(k1={}, loans=[loan("L1"), loan("L1")])]
        for kw in bad:
            with self.assertRaises(ValueError):
                form7203(beginning_stock_basis="0", **kw)



class OpenAccountOver25000(unittest.TestCase):
    """Instructions for Form 7203 (Rev. 12-2022), lines 17 and 34: an open account debt whose year-end
    balance is more than $25,000 becomes a formal note at the start of the next tax year."""

    def run_loans(self, *loans):
        return form7203(k1={"1": "1000"}, beginning_stock_basis="5000", loans=list(loans))

    def test_year_end_balance_over_25000(self):
        # 20,000 at the start plus a 6,000 net advance = 26,000 at year end; the formal note isn't flagged.
        r = self.run_loans(loan("OA", "open", l16="20000", l17="6000", l21="20000"),
                           loan("N1", l16="30000", l21="30000"))
        self.assertEqual(r["part2"]["loans"][0]["20"], D("26000"))
        self.assertEqual((r["formal_note_next_year"], r["review"]), (["OA"], []))

    def test_exactly_25000_stays_open(self):
        r = self.run_loans(loan("OA", "open", l16="20000", l17="5000", l21="20000"))
        self.assertEqual(r["formal_note_next_year"], [])

    def test_began_the_year_above_25000(self):
        # 30,000 at the start, 10,000 net repayment: year end 20,000; started over the limit.
        r = self.run_loans(loan("OA", "open", l16="30000", l19="10000", l21="30000"))
        self.assertEqual(r["formal_note_next_year"], [])
        self.assertIn("began the year above $25,000", r["review"][0])


if __name__ == "__main__":
    unittest.main()
