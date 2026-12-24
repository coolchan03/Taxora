"""2025 Form 1065 self-employment worksheet (i1065--2025.pdf pages 44-45)."""
import copy
import unittest
from decimal import Decimal

from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_self_employment import worksheet
from tests.test_form1065_return import k1_parts, m, return_input

D = Decimal


def partner(general=True, individual=True, box1="40000", box4a="0", box4b="0"):
    return {"individual": individual, "general": general, "box1": box1, "box4a": box4a, "box4b": box4b}


def k(**over):
    values = {"1": "80000", "2": "0", "3c": "0", "4c": "0"}
    values.update(over)
    return values


class Worksheet(unittest.TestCase):
    def test_general_and_limited_partners(self):
        # 3a = 80000; A general gets 40000 (half of line 23); B limited gets none.
        # 4a = 20000: A's 15000 (services) and B's 5000 for services count; 4b = 0.
        out = worksheet(k_values=k(**{"4c": "20000"}), page1_line6="0",
                        partners={"A": partner(box4a="15000"), "B": partner(general=False, box4a="5000")},
                        line1b="0", gp_from_trade_or_business=True,
                        codes_b_c={"A": {"B": "0", "C": "150000"}, "B": {"B": "0", "C": "0"}})
        lines = out["lines"]
        self.assertEqual((lines["3a"], lines["3b"], lines["3c"]), (D("80000.00"), D("40000.00"), D("40000.00")))
        self.assertEqual((lines["4a"], lines["4b"], lines["4c"], lines["5"]),
                         (D("20000.00"), D("0.00"), D("20000.00"), D("60000.00")))
        self.assertEqual(out["partners"]["A"]["A"], D("55000.00"))
        self.assertEqual(out["partners"]["B"]["A"], D("5000.00"))
        self.assertEqual(out["partners"]["A"]["C"], D("150000.00"))

    def test_limited_partner_capital_payment_and_entities_are_line_4b(self):
        out = worksheet(k_values=k(**{"4c": "9000"}), page1_line6="0",
                        partners={"A": partner(general=False, box4b="3000"),
                                  "B": partner(individual=False, box4a="6000")},
                        line1b="0", gp_from_trade_or_business=True, codes_b_c={"A": {"B": "0", "C": "0"}})
        self.assertEqual((out["lines"]["3c"], out["lines"]["4b"], out["lines"]["5"]),
                         (D("0.00"), D("9000.00"), D("0.00")))
        self.assertEqual(set(out["partners"]), {"A"})  # no box 14 for the entity partner

    def test_upper_tier_partnership_partner_counts_when_chosen(self):
        # KNOWN_ISSUES 29: a general partner that is a partnership, marked upper_tier_partnership, is counted
        # like an individual on lines 3c and 4c and gets box 14 codes A, B and C for its own partners.
        upper = dict(partner(individual=False, box4a="6000"), upper_tier_partnership=True)
        out = worksheet(k_values=k(**{"4c": "6000"}), page1_line6="0",
                        partners={"A": partner(), "P": dict(upper, box1="40000")},
                        line1b="0", gp_from_trade_or_business=True,
                        codes_b_c={"A": {"B": "0", "C": "0"}, "P": {"B": "0", "C": "0"}})
        self.assertEqual((out["lines"]["3c"], out["lines"]["4c"]), (D("80000.00"), D("6000.00")))
        self.assertEqual(out["partners"]["P"]["A"], D("46000.00"))
        with self.assertRaises(WorkpaperError):
            worksheet(k_values=k(), page1_line6="0", partners={"A": dict(partner(), upper_tier_partnership=True)},
                      line1b="0", gp_from_trade_or_business=False, codes_b_c={"A": {"B": "0", "C": "0"}})

    def test_form_4797_part_ii_and_rentals(self):
        # Line 1d adds back a page 1 line 6 loss; line 2 takes out a gain.
        args = dict(partners={"A": partner(box1="80000")}, gp_from_trade_or_business=True,
                    codes_b_c={"A": {"B": "0", "C": "0"}})
        self.assertEqual(worksheet(k_values=k(), page1_line6="-500", line1b="0", **args)["lines"]["3a"],
                         D("80500.00"))
        self.assertEqual(worksheet(k_values=k(), page1_line6="700", line1b="0", **args)["lines"]["3a"],
                         D("79300.00"))
        out = worksheet(k_values=k(**{"2": "5000", "3c": "1000"}), page1_line6="0", line1b="2000", **args)
        self.assertEqual(out["lines"]["1e"], D("83000.00"))
        with self.assertRaisesRegex(WorkpaperError, "line 1b"):
            worksheet(k_values=k(), page1_line6="0", line1b="1", **args)

    def test_guaranteed_payments_not_from_trade_or_business(self):
        out = worksheet(k_values=k(**{"4c": "1000"}), page1_line6="0", partners={"A": partner(box1="80000", box4a="1000")},
                        line1b="0", gp_from_trade_or_business=False, codes_b_c={"A": {"B": "0", "C": "0"}})
        self.assertEqual(out["lines"]["4a"], D("0.00"))
        self.assertEqual(out["partners"]["A"]["A"], D("80000.00"))

    def test_checks(self):
        base = dict(k_values=k(**{"4c": "1000"}), page1_line6="0", partners={"A": partner(box1="80000")},
                    line1b="0", gp_from_trade_or_business=True, codes_b_c={"A": {"B": "0", "C": "0"}})
        for change in (dict(gp_from_trade_or_business="yes"), dict(codes_b_c={}),
                       dict(codes_b_c={"A": {"B": "-1", "C": "0"}})):
            with self.subTest(change=change), self.assertRaises(WorkpaperError):
                worksheet(**dict(base, **change))
        with self.assertRaisesRegex(WorkpaperError, "line 4c"):
            worksheet(**base)  # payments add to 0, not 1000


class InTheReturn(unittest.TestCase):
    def general_return(self):
        q = return_input(general=True)
        q["k1_parts"] = k1_parts()
        for p in q["k1_parts"]["partners"]:
            p["general_partner"] = True
        return q

    def test_worksheet_closes_box_14(self):
        q = self.general_return()
        self.assertTrue(any(i.startswith("Self-employment") for i in build(q)["open_items"]))
        q["self_employment_worksheet"] = {"line1b": "0", "gp_from_trade_or_business": True,
                                          "codes_b_c": {p: {"B": "0", "C": "75000"} for p in "AB"}}
        out = build(q)
        self.assertFalse(any(i.startswith("Self-employment") for i in out["open_items"]))
        self.assertRegex(out["text"], r"14a  Net earnings \(loss\) from self-employment\s+80000\.00")
        self.assertRegex(out["text"], r"14A  Box 14, code A: .*\s40000\.00")
        self.assertRegex(out["text"], r"14C  Box 14, code C: .*\s75000\.00")
        self.assertIn("Worksheet for Figuring Net Earnings (Loss) From Self-Employment", out["text"])
        self.assertTrue(any("self-employment worksheet" in n for n in out["review_notes"]))
        # The 2024 i1065 has the same worksheet (compared 2026-12-24).
        out24 = build(q, tax_year=2024)
        self.assertRegex(out24["text"], r"14a  Net earnings \(loss\) from self-employment\s+80000\.00")
        self.assertIn("(2024 Instructions for Form 1065)", out24["text"])
        q["self_employment"] = {"entered_by": "preparer",
                                "partners": {p: {"A": "1", "B": "0", "C": "0"} for p in "AB"}}
        with self.assertRaisesRegex(WorkpaperError, "not both"):
            build(q)

    def test_upper_tier_list_takes_only_partnership_partners(self):
        q = self.general_return()
        q["self_employment_worksheet"] = {"line1b": "0", "gp_from_trade_or_business": True,
                                          "codes_b_c": {p: {"B": "0", "C": "0"} for p in "AB"},
                                          "upper_tier_partnerships": ["A"]}
        with self.assertRaisesRegex(WorkpaperError, "entity type is Partnership"):
            build(q)

    def test_limited_partners_get_no_code_a(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["self_employment_worksheet"] = {"line1b": "0", "gp_from_trade_or_business": True,
                                          "codes_b_c": {p: {"B": "0", "C": "0"} for p in "AB"}}
        out = build(q)
        self.assertRegex(out["text"], r"14a  Net earnings \(loss\) from self-employment\s+0\.00")
        self.assertRegex(out["text"], r"\n  14  Self-employment earnings \(loss\)\s+none")


if __name__ == "__main__":
    unittest.main()
