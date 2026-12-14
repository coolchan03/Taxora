"""Sections 704(c)(1)(B) and 737 (synthetic; regulation examples)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section737 import calculate

SCOPE = {"section_751b_does_not_apply": True, "no_marketable_securities_or_entity_interests": True,
         "basis_includes_distribution_adjustments_per_1_737_1_b_3": True}


def contributed(aid, amount, char="us_ltcg", when="2023-01-01", now=False):
    return {"asset_id": aid, "contribution_date": when, "section_704c_gain_or_loss": amount,
            "character": char, "distributed_to_another_partner_now": now}


def request(basis, money, received, contribs):
    return {"tax_year": 2025, "partner": "A", "distribution_date": "2025-12-31", "basis_in_interest_before": basis,
            "money_received": money, "property_received": received, "contributed_property": contribs,
            "scope": SCOPE, "source_id": "ws-737", "reviewed": True}


def got(aid, fmv, own=False):
    return {"asset_id": aid, "fair_market_value": fmv, "contributed_by_partner": own}


def run(q):
    return calculate(q, digest(q))


class Section737(unittest.TestCase):
    def test_example_1(self):
        # 1.737-1(e) Example 1: basis 20,000, Property B worth 30,000, net precontribution gain 7,000.
        out = run(request("20000.00", "0.00", [got("B", "30000.00")], [contributed("A", "7000.00")]))
        self.assertEqual(out["excess_distribution"], "10000.00")
        self.assertEqual(out["section_737_gain"], "7000.00")
        self.assertEqual(out["basis_for_section_732"], "27000.00")

    def test_example_3_with_704c1b_in_the_same_distribution(self):
        # A1 goes to B (4,000 under 704(c)(1)(B)); Property B (20,000) goes to A; basis 12,000.
        out = run(request("12000.00", "0.00", [got("B", "20000.00")],
                          [contributed("A1", "4000.00", now=True), contributed("A2", "4000.00")]))
        self.assertEqual(out["section_704c_1b"]["net_gain_or_loss"], "4000.00")
        self.assertEqual(out["basis_after_section_704c_1b"], "16000.00")
        self.assertEqual(out["net_precontribution_gain"], "4000.00")
        self.assertEqual(out["section_737_gain"], "4000.00")

    def test_example_4_character(self):
        out = run(request("67000.00", "0.00", [got("B", "70000.00")],
                          [contributed("A1", "10000.00"), contributed("A2", "-8000.00"),
                           contributed("A3", "1000.00", char="foreign_ltcg")]))
        self.assertEqual(out["section_737_gain"], "3000.00")
        self.assertEqual(out["section_737_gain_by_character"], {"foreign_ltcg": "1000.00", "us_ltcg": "2000.00"})

    def test_money_and_own_property_and_period(self):
        # Money reduces basis first; the partner's own property and old contributions are left out.
        out = run(request("10000.00", "4000.00", [got("B", "9000.00"), got("A0", "5000.00", own=True)],
                          [contributed("A0", "3000.00"), contributed("old", "9000.00", when="2018-12-31"),
                           contributed("new", "5000.00", when="2019-01-01")]))
        self.assertEqual(out["excess_distribution"], "3000.00")
        self.assertEqual(out["net_precontribution_gain"], "5000.00")
        self.assertEqual(out["section_737_gain"], "3000.00")
        self.assertEqual(out["contributed_property_in_period"], ["new"])

    def test_refusals(self):
        bad = [dict(request("1.00", "0.00", [], []), scope=dict(SCOPE, section_751b_does_not_apply=False)),
               request("1.00", "0.00", [got("X", "1.00", own=True)], []),
               request("1.00", "0.00", [], [contributed("A", "1.00", when="2026-01-01")]),
               request("1.00", "0.00", [], [contributed("A", "1.00"), contributed("A", "1.00")]),
               request("1.00", "0.00", [got("B", "1.00"), got("B", "1.00")], [])]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
