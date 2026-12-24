"""Form 706 (2025) return assembly (taxora/form706_return.py). Synthetic values, hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form706_return import build_form706
from taxora.form706_schedule_r import schedule_r as make_schedule_r

W0 = {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"}


def gross(**kw):
    items = {s: {"dod": []} for s in "ABCDEFGHI"}
    items.update(kw)
    return {"elected": False, "items": items, "schedule_w": W0, "joint_spouse": []}


def build(**kw):
    base = dict(
        gross_estate=gross(A={"dod": ["20000000.00"]}),
        deductions={
            "j": {"funeral_items": ["300000.00"], "admin_items": [], "misc_items": []},
            "k": {"debt_items": ["150000.00"], "mortgage_items": ["50000.00"]},
            "l": {"loss_items": [], "admin_not_claims_items": []},
            "o": {"gift_items": []},
        },
        part5_items={"item10": "0", "item18": "500000.00", "item23": "0"},
        part2={"state_death_tax_deduction": "0", "adjusted_taxable_gifts": "0",
               "gift_tax_payable": "0", "adjustment_to_credit": "0",
               "line13_foreign_credit": "0", "line15": "0", "line16": "0", "line21": "500000.00"},
        reviewed=True,
    )
    base.update(kw)
    return build_form706(**base)


class Form706ReturnTests(unittest.TestCase):
    def test_hand_case_tax_due(self):
        # Gross estate 20,000,000; deductions 300,000 + 150,000 + 50,000 = 500,000 (item 18 =
        # 500,000); taxable estate 19,500,000; tentative tax = 345,800 + 40% x 18,500,000 =
        # 7,745,800; credit 5,541,800 -> line 12 = 2,204,000; prior payments 500,000 -> due 1,704,000.
        r = build()
        p5 = r["part5"]
        self.assertEqual((p5["11"], p5["13"], p5["17"], p5["24"]),
                         (D("20000000.00"), D("20000000.00"), D("500000.00"), D("500000.00")))
        p2 = r["part2"]
        self.assertEqual((p2["1"], p2["2"], p2["3c"], p2["5"], p2["6"], p2["8"], p2["9e"],
                          p2["11"], p2["12"], p2["22"]),
                         (D("20000000.00"), D("500000.00"), D("19500000.00"), D("19500000.00"),
                          D("7745800.00"), D("7745800.00"), D("5541800.00"), D("5541800.00"),
                          D("2204000.00"), D("1704000.00")))
        self.assertEqual((r["tax_due"], r["overpayment"]), (D("1704000.00"), D("0.00")))

    def test_schedule_u_easement_reduces_line_1(self):
        # Schedule U line 20 = 500,000; item 13 = 20,000,000 - 500,000 = 19,500,000;
        # taxable estate = 19,000,000; tax = 345,800 + 40% x 18,000,000 = 7,545,800;
        # less 5,541,800 = 2,004,000; less 500,000 = 1,504,000.
        u = {"line2_family_owned_3_years": True, "line4": "2000000.00", "line5": "0",
             "line7": "0", "line10": "700000.00", "line15": "0", "line16": "0"}
        r = build(schedule_u=u)
        self.assertEqual((r["schedules"]["u"]["part5_item_12"], r["part2"]["1"],
                          r["part2"]["12"], r["part2"]["22"]),
                         (D("500000.00"), D("19500000.00"), D("2004000.00"), D("1504000.00")))

    def test_schedule_r_gst_tax_flows_to_line_19_and_line_20(self):
        r = build(schedule_r={
            "line1": "13990000.00", "line2": "0", "line3": "0", "line6": "0",
            "part2": {"items": [], "line3": "0", "line4": "0", "line7": "0"},
            "part3": {"items": ["1000000.00"], "line3": "0", "line4": "0",
                      "line7": "200000.00"},
            "trust_allocations": [],
        })
        self.assertEqual((r["part2"]["18"], r["part2"]["19"], r["part2"]["20"],
                          r["part2"]["22"]),
                         (D("2204000.00"), D("320000.00"), D("2524000.00"), D("2024000.00")))

    def test_alternate_valuation_uses_alternate_column(self):
        g = {"elected": True,
             "items": {"A": {"dod": ["20000000.00"], "alt": ["15000000.00"]},
                       **{s: {"dod": [], "alt": []} for s in "BCDEFGHI"}},
             "schedule_w": {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"},
             "joint_spouse": [], "joint_spouse_alt": []}
        r = build(gross_estate=g)
        self.assertEqual(r["part2"]["1"], D("15000000.00"))
        # Taxable estate 14,500,000; tentative tax 5,745,800 less credit 5,541,800 = 204,000.
        self.assertEqual(r["part2"]["12"], D("204000.00"))
        # Section 2032(c): at date of death line 20 would be 2,204,000 (test_hand_case_tax_due).
        t = r["alternate_valuation_test"]
        self.assertEqual((t["gross_estate_date_of_death"], t["gross_estate_alternate"], t["taxes_date_of_death"],
                          t["taxes_alternate"]),
                         (D("20000000.00"), D("15000000.00"), D("2204000.00"), D("204000.00")))

    def test_alternate_valuation_needs_both_decreases(self):
        # A 10,000,000 estate owes no tax either way, so electing a lower value is refused; so is a higher one.
        for dod, alt in (("10000000.00", "9000000.00"), ("20000000.00", "21000000.00")):
            g = {"elected": True,
                 "items": {"A": {"dod": [dod], "alt": [alt]}, **{s: {"dod": [], "alt": []} for s in "BCDEFGHI"}},
                 "schedule_w": {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"},
                 "joint_spouse": [], "joint_spouse_alt": []}
            with self.subTest(alt=alt), self.assertRaisesRegex(ValueError, "2032"):
                build(gross_estate=g)
        with self.assertRaises(ValueError):  # comparison inputs without the election
            build(date_of_death_comparison={})

    def test_credit_lines_reduce_line_12(self):
        # Line 13 foreign credit 4,000; line 15 1,000; line 16 500 -> total credits 5,500.
        p2 = {"state_death_tax_deduction": "0", "adjusted_taxable_gifts": "0",
              "gift_tax_payable": "0", "adjustment_to_credit": "0",
              "line13_foreign_credit": "4000.00", "line15": "1000.00", "line16": "500.00",
              "line21": "0"}
        r = build(part2=p2)
        self.assertEqual((r["part2"]["13"], r["part2"]["15"], r["part2"]["16"],
                          r["part2"]["17"], r["part2"]["18"], r["part2"]["22"]),
                         (D("4000.00"), D("1000.00"), D("500.00"), D("5500.00"),
                          D("2198500.00"), D("2198500.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "2025"):
            build(tax_year=2024)
        with self.assertRaises(ValueError):
            build(reviewed=False)
        with self.assertRaisesRegex(ValueError, "Part II entries"):
            p2 = {"state_death_tax_deduction": "0"}
            build(part2=p2)
        with self.assertRaisesRegex(ValueError, "deductions"):
            build(deductions={"j": {"funeral_items": [], "admin_items": [], "misc_items": []}})
        with self.assertRaises(ValueError):
            build(part5_items={"item10": "0", "item18": "-1", "item23": "0"})
        with self.assertRaisesRegex(ValueError, "missing Schedule"):
            build(gross_estate={"elected": False, "items": {}})



def spouse(died, received, applied, portability=True):
    return {"date_of_death": died, "portability": portability, "received": received,
            "applied_to_gifts": applied}


class Form706Part6Tests(unittest.TestCase):
    def test_section_d_gives_line_9b(self):
        # Last deceased spouse: DSUE 3,000,000 (1,000,000 used on gifts, 2,000,000 left); another
        # predeceased spouse's DSUE used on gifts 500,000. Line 3 = 500,000; line 4 = 3,500,000 = line 9b.
        # 9d = 13,990,000 + 3,500,000 = 17,490,000; 9e = 345,800 + 40% x 16,490,000 = 6,941,800;
        # line 12 = 7,745,800 - 6,941,800 = 804,000; due 804,000 - 500,000 = 304,000.
        r = build(part6={"surviving_spouse": False, "opt_out": False, "lifetime_gifts": "0",
                         "decedent_date_of_death": "2025-03-01", "section_d": {"last": spouse("2020-05-01", "3000000", "1000000"),
                                       "others": [spouse("2015-01-01", "2000000", "500000")]}})
        d = r["part6"]["section_d"]
        self.assertEqual((d["1"]["G"], d["3"], d["4"]), (D("2000000.00"), D("500000.00"), D("3500000.00")))
        self.assertEqual((r["part2"]["9b"], r["part2"]["9d"], r["part2"]["9e"], r["part2"]["12"],
                          r["part2"]["22"]),
                         (D("3500000.00"), D("17490000.00"), D("6941800.00"), D("804000.00"),
                          D("304000.00")))
        self.assertIsNone(r["part6"]["section_c"])

    def test_section_c_portable_dsue(self):
        # Gross estate 5,000,000 less 500,000 of deductions: line 5 = 4,500,000. Lifetime gifts on which
        # tax was paid or payable 1,000,000. Line 3 = 13,990,000 + 1,000,000; line 5 = 0 / 0.40;
        # line 8 = 14,990,000 - 4,500,000 = 10,490,000, under line 9 (13,990,000).
        r = build(gross_estate=gross(A={"dod": ["5000000.00"]}),
                  part2={"state_death_tax_deduction": "0", "adjusted_taxable_gifts": "0",
                         "gift_tax_payable": "0", "adjustment_to_credit": "0", "line13_foreign_credit": "0",
                         "line15": "0", "line16": "0", "line21": "0"},
                  part6={"surviving_spouse": True, "opt_out": False, "lifetime_gifts": "1000000",
                         "section_d": None})
        c = r["part6"]["section_c"]
        self.assertEqual((c["3"], c["6"], c["8"], c["10"], c["preliminary"]),
                         (D("14990000.00"), D("14990000.00"), D("10490000.00"), D("10490000.00"), False))

    def test_part6_refusals(self):
        base6 = {"surviving_spouse": False, "opt_out": False, "lifetime_gifts": "0", "section_d": None,
                 "decedent_date_of_death": "2025-03-01"}
        for kw in ({"exclusions": {"dsue": "1"}},
                   {"part6": dict(base6, section_d={"last": spouse("2009-06-01", "1", "0"), "others": []})},
                   {"part6": dict(base6, section_d={"last": spouse("2020-06-01", "1", "2"), "others": []})},
                   {"part6": dict(base6, section_d={"last": spouse("2020-06-01", "1", "0", False),
                                                    "others": []})},
                   {"part6": dict(base6, section_d={"last": spouse("2016-06-01", "1", "0"),
                                                    "others": [spouse("2020-06-01", "1", "0")]})},
                   {"part6": dict(base6, section_d={"last": spouse("2025-06-01", "1", "0"), "others": []})},
                   {"part6": dict(base6, section_d={"last": spouse("2017-06-01", "5490001", "0"),
                                                    "others": []})},
                   {"part6": dict(base6, decedent_date_of_death=None,
                                  section_d={"last": spouse("2017-06-01", "1", "0"), "others": []})},
                   {"part6": dict(base6, opt_out=True)},
                   {"part6": dict(base6, lifetime_gifts="5")}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                build(**kw)
        # A zero written another way is still no gifts.
        self.assertIsNone(build(part6=dict(base6, lifetime_gifts="0.0"))["part6"]["section_c"])


    def test_prior_gifts_give_lines_4_and_7(self):
        # Gifts of 6,000,000 in 2015 and 7,000,000 in 2020 (tests/test_form706_prior_gifts.py): line 4
        # 13,000,000, line 7 568,000. Line 5 = 19,500,000 + 13,000,000; line 6 = 345,800 + 40% x
        # 31,500,000 = 12,945,800; line 8 = 12,377,800; line 12 = 12,377,800 - 5,541,800 = 6,836,000;
        # due 6,336,000. Section C line 2 = 1,420,000 (line 3 = 15,410,000).
        def period(p, b):
            return {"period": p, "b": b, "c": "0", "d": "0", "e": "0", "f": "0", "h": "0"}
        part2 = {"state_death_tax_deduction": "0", "adjusted_taxable_gifts": None, "gift_tax_payable": None,
                 "adjustment_to_credit": "0", "line13_foreign_credit": "0", "line15": "0", "line16": "0",
                 "line21": "500000.00"}
        r = build(part2=part2, prior_gifts={"pre_1977": "0", "periods": [period("2015", "6000000"),
                                                                        period("2020", "7000000")]},
                  part6={"surviving_spouse": True, "opt_out": False, "lifetime_gifts": None, "section_d": None})
        self.assertEqual((r["part2"]["4"], r["part2"]["7"], r["part2"]["6"], r["part2"]["12"], r["part2"]["22"]),
                         (D("13000000.00"), D("568000.00"), D("12945800.00"), D("6836000.00"),
                          D("6336000.00")))
        self.assertEqual(r["part6"]["section_c"]["3"], D("15410000.00"))
        with self.assertRaises(ValueError):
            build(prior_gifts={"pre_1977": "0", "periods": []})  # part2 lines 4 and 7 entered too
        with self.assertRaisesRegex(ValueError, "prior_gifts takes"):
            build(part2=part2, prior_gifts={"pre1977": "0", "periods": []})
        # Alternate valuation with prior gifts: the date-of-death run reuses the caller's Part II entries.
        g = {"elected": True,
             "items": {"A": {"dod": ["20000000.00"], "alt": ["15000000.00"]},
                       **{s: {"dod": [], "alt": []} for s in "BCDEFGHI"}},
             "schedule_w": {s: {"dod": "0", "alt": "0"} for s in "ABCDEFGHI"},
             "joint_spouse": [], "joint_spouse_alt": []}
        r = build(gross_estate=g, part2=part2,
                  prior_gifts={"pre_1977": "0", "periods": [period("2015", "6000000")]})
        self.assertLess(r["alternate_valuation_test"]["taxes_alternate"],
                        r["alternate_valuation_test"]["taxes_date_of_death"])


if __name__ == "__main__":
    unittest.main()
