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


if __name__ == "__main__":
    unittest.main()
