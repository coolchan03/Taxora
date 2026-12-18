"""Schedule K-1 (Form 1065) Parts I and II (synthetic)."""
import copy
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k1_parts_1_2 import parts_1_2, render_text

FIRM = {"ein": "00-0000009", "name_address": "Example Partners LLC, 1 Main St, Anytown, ST 00000",
        "irs_center": "e-file", "ptp": False}


def pct(p, l, c):
    return {"profit": p, "loss": l, "capital": c}


def partner(pid, begin, end, tin="000-00-0001", **kw):
    row = {"partner_id": pid, "tin": tin, "tin_kind": "SSN", "name_address": f"{pid}, 2 Main St, Anytown, ST 00000",
           "general_partner": False, "foreign": False, "disregarded_entity": None, "entity_type": "Individual",
           "retirement_plan": False, "joined_during_year": False, "left_during_year": False,
           "percentages": {"beginning": begin, "ending": end}, "decrease_due_to": None,
           "liabilities": {"beginning": {"nonrecourse": "0", "qualified_nonrecourse_financing": "1000.00",
                                         "recourse": "0"},
                           "ending": {"nonrecourse": "0", "qualified_nonrecourse_financing": "900.00",
                                      "recourse": "50.00"}},
           "lower_tier_liabilities": False, "guaranteed_liabilities": False, "item_l_ending_capital": "100.00"}
    row.update(kw)
    return row


def three_way():
    third = "33.333333"
    return [partner(f"P{i}", pct(third, third, third), pct(third, third, third), tin=f"000-00-000{i}")
            for i in (1, 2, 3)]


class K1Parts12(unittest.TestCase):
    def test_three_partners_and_render(self):
        m = parts_1_2(partnership=FIRM, partners=three_way())
        self.assertEqual(m["k1_liabilities_total"], {"beginning": "3000.00", "ending": "2850.00"})
        text = render_text(m, "P2")
        self.assertIn("[ ] General partner or LLC member-manager  [X] Limited partner or other LLC member", text)
        self.assertIn("Qualified nonrecourse financing  $1000.00 | $900.00", text)
        self.assertIn("Profit   33.333333% | 33.333333%", text)

    def test_sale_during_year_and_new_partner(self):
        rows = [partner("P1", pct("60", "60", "60"), pct("40", "40", "40"), decrease_due_to="sale"),
                partner("P2", pct("40", "40", "40"), pct("40", "40", "40"), tin="000-00-0002"),
                partner("P3", pct("20", "20", "20"), pct("20", "20", "20"), tin="000-00-0003",
                        joined_during_year=True)]
        m = parts_1_2(partnership=FIRM, partners=rows)
        self.assertEqual(m["part_ii"][0]["J_decrease"], "sale")
        bad = copy.deepcopy(rows)
        bad[1]["decrease_due_to"] = "exchange"  # no decrease for P2
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=FIRM, partners=bad)
        bad = copy.deepcopy(rows)
        bad[2]["joined_during_year"] = False  # beginning would add up to 120%
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=FIRM, partners=bad)

    def test_capital_percentage_zero_with_negative_capital(self):
        rows = [partner("P1", pct("50", "50", "50"), pct("50", "50", "100")),
                partner("P2", pct("50", "50", "50"), pct("50", "50", "0"), tin="000-00-0002",
                        item_l_ending_capital="-10.00")]
        parts_1_2(partnership=FIRM, partners=rows)
        rows[1]["percentages"]["ending"]["capital"] = "10"
        rows[0]["percentages"]["ending"]["capital"] = "90"
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=FIRM, partners=rows)

    def test_disregarded_entity_and_identifiers(self):
        rows = three_way()
        rows[0]["disregarded_entity"] = {"tin": "00-0000077", "name": "Owner SMLLC"}
        m = parts_1_2(partnership=FIRM, partners=rows)
        self.assertIn("TIN 00-0000077  Name Owner SMLLC", render_text(m, "P1"))
        bad = copy.deepcopy(rows)
        bad[0]["tin"], bad[0]["tin_kind"] = "00-0000077", "EIN"
        with self.assertRaises(WorkpaperError):  # E carries the owner's TIN, not the DE's
            parts_1_2(partnership=FIRM, partners=bad)
        bad = three_way()
        bad[0]["tin_kind"] = "ITIN"
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=FIRM, partners=bad)
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=dict(FIRM, ein="123"), partners=three_way())
        with self.assertRaises(WorkpaperError):
            parts_1_2(partnership=FIRM, partners=three_way()[:1])


if __name__ == "__main__":
    unittest.main()
