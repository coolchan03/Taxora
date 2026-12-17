"""Form 3800 Part I lines 1-6 and the general business credit use for Form 1120, 2025.

Sources: f3800--2025.pdf Part I lines 1-6 and Part II line 17; i3800--2025.pdf "Credit Ordering
Rule" (carryforwards earliest first, then the year's credit, then carrybacks) and "Carryback and
Carryforward of Unused Credit" (back 1 year, forward 20; section 196 deduction the year after the
last carryforward year). Synthetic amounts, hand-checked in comments.
"""
import unittest
from decimal import Decimal as D

from taxora.form1120_chain import schedule_j
from taxora.form1120_credits import CorporateCreditError
from taxora.form1120_gbc import credit_use, part_i


def sj(income, credits, **kw):
    return schedule_j(taxable_income=income, form_3800={"credits": credits}, **kw)


class GeneralBusinessCreditTests(unittest.TestCase):
    def test_carryforwards_used_first_then_the_2025_credit(self):
        # Line 2 = 21% x 1,000,000 = 210,000; FTC 10,000 -> line 11 = 200,000; line 13 =
        # 25% x 175,000 = 43,750; line 16 = 156,250. Part I line 1 = 100,000, line 4 = 70,000,
        # line 6 = 170,000; line 17 = 156,250. Use: 2005 20,000, 2010 50,000, 2025 86,250;
        # 13,750 of the 2025 credit is left (carried back to 2024 first).
        credits = {"current": [{"line": "1c", "amount": "100000"}],
                   "carryforwards": [{"origin_year": 2010, "amount": "50000"},
                                     {"origin_year": 2005, "amount": "20000"}]}
        r = sj("1000000.00", credits, credit_lines={"5a": "10000.00"})
        f = r["form_3800"]
        self.assertEqual((f["part_i"]["1"], f["part_i"]["4"], f["6"], f["17"], f["38"]),
                         (D("100000.00"), D("70000.00"), D("170000.00"), D("156250.00"),
                          D("156250.00")))
        use = f["credit_use"]
        self.assertEqual(use["used_by_origin"], {2005: D("20000.00"), 2010: D("50000.00"),
                                                 2025: D("86250.00")})
        self.assertEqual((use["unused_2025_credit"], use["carryforward_to_2026"],
                          use["section_196_deduction_2026"]), (D("13750.00"), {}, D("0.00")))
        self.assertEqual(r["5c"], D("156250.00"))

    def test_2005_credit_left_after_its_20th_year_is_a_2026_deduction(self):
        # Line 2 = 21% x 200,000 = 42,000 = line 11; line 13 = 25% x 17,000 = 4,250; line 16 =
        # 37,750. Line 6 = 5,000 + 40,000 + 20,000 = 65,000; line 17 = 37,750, all from 2005.
        # 2,250 of the 2005 credit is left after its last year -> section 196 deduction in 2026;
        # 2015 20,000 carries to 2026; the 2025 credit of 5,000 is unused.
        credits = {"current": [{"line": "1zz", "amount": "5000"}],
                   "carryforwards": [{"origin_year": 2005, "amount": "40000"},
                                     {"origin_year": 2015, "amount": "20000"}]}
        use = sj("200000.00", credits)["form_3800"]["credit_use"]
        self.assertEqual((use["allowed"], use["carryforward_used"], use["current_used"]),
                         (D("37750.00"), D("37750.00"), D("0.00")))
        self.assertEqual((use["section_196_deduction_2026"], use["carryforward_to_2026"],
                          use["unused_2025_credit"]),
                         (D("2250.00"), {2015: D("20000.00")}, D("5000.00")))

    def test_credits_under_the_limit_are_used_in_full(self):
        r = sj("1000000.00", {"current": [{"line": "1a", "amount": "30000"}]})
        self.assertEqual((r["form_3800"]["17"], r["5c"],
                          r["form_3800"]["credit_use"]["unused_2025_credit"]),
                         (D("30000.00"), D("30000.00"), D("0.00")))
        self.assertEqual(part_i({"current": [{"line": "1a", "amount": "30000"}]})["6"],
                         D("30000.00"))

    def test_refusals(self):
        bad = [
            {"current": [{"line": "4i", "amount": "1"}]},             # specified credit
            {"current": [{"line": "3", "amount": "1"}]},              # eligible small business
            {"current": [{"line": "1a", "amount": "1"}, {"line": "1a", "amount": "2"}]},
            {"current": [{"line": "1a", "amount": "0"}]},
            {"carryforwards": [{"origin_year": 2004, "amount": "1"}]},  # past 20 years
            {"carryforwards": [{"origin_year": 2025, "amount": "1"}]},
            {"current": [], "passive": []},
        ]
        for credits in bad:
            with self.subTest(credits=credits), self.assertRaises(CorporateCreditError):
                sj("100000.00", credits)
        with self.assertRaises(CorporateCreditError):
            schedule_j(taxable_income="100000.00",
                       form_3800={"credits": {"current": []}, "part1_line6": "0"})
        with self.assertRaises(ValueError):
            credit_use({"current": [{"line": "1a", "amount": "10"}]}, D("20.00"))


if __name__ == "__main__":
    unittest.main()
