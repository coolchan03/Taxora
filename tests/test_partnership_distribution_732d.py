"""Section 732(d) special basis for a transferee (Treas. Reg. 1.732-1(d)(1)(vi) example; synthetic)."""
import copy
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_distribution import SCOPE_732D, calculate


def prop(aid, basis, fmv, kind="other", klass="capital_gain"):
    return {"asset_id": aid, "kind": kind, "property_class": klass, "partnership_basis": basis,
            "fair_market_value": fmv}


def example(**d732):
    special = {"basis": "election", "interest_acquired_date": "2024-03-01", "distribution_date": "2025-06-30",
               "no_section_754_election_at_transfer": True,
               "adjustments": [{"asset_id": "INV", "amount": "500.00"}],
               "distributed_property_is_the_adjusted_property": True, "mandatory_conditions": None,
               "computation_source_id": "ws-743b-hypothetical", "reviewed": True}
    special.update(d732)
    return {"tax_year": 2025, "partner": "T", "liquidating": True, "basis_in_interest_before": "17000.00",
            "money_distributed": "1500.00", "marketable_securities_fmv": "0.00",
            "property": [prop("INV", "3500.00", "4000.00", "inventory", "ordinary_income"),
                         prop("X", "2000.00", "4000.00"), prop("Y", "4000.00", "5000.00")],
            "scope": dict.fromkeys(SCOPE_732D, True), "section_732d": special,
            "source_id": "ws-dist-732d", "reviewed": True}


def run(q):
    return calculate(q, digest(q))


class Section732dTests(unittest.TestCase):
    def test_regulation_example(self):
        out = run(example())
        got = {a["asset_id"]: a["distributee_basis"] for a in out["distributed_property"]}
        self.assertEqual(got, {"INV": "4000.00", "X": "5111.11", "Y": "6388.89"})
        inv = out["distributed_property"][0]
        self.assertEqual((inv["partnership_basis"], inv["special_basis_adjustment_732d"],
                          inv["basis_before_section_732"]), ("3500.00", "500.00", "4000.00"))
        f = out["form_7217"]
        self.assertEqual(f["3"], "10000.00")
        self.assertEqual([(r["b"], r["c_i_732d"]) for r in f["part_ii"]],
                         [("4000.00", True), ("2000.00", False), ("4000.00", False)])
        self.assertEqual(f["10"], "15500.00")
        # Regs. 1.734-1(b)(2)(ii) and 1.734-2(a): the partnership's basis includes the 732(d) adjustment,
        # so the liquidation's 734(b)(2)(B) excess is 15,500 - 10,000 = 5,500 (not 6,000).
        rows = {r["asset_id"]: (r["partnership_basis"], r["distributee_basis"])
                for r in out["section_734b_inputs"]["distributed_property"]}
        self.assertEqual(rows, {"INV": ("4000.00", "4000.00"), "X": ("2000.00", "5111.11"),
                                "Y": ("4000.00", "6388.89")})
        self.assertEqual(out["section_732d"]["basis"], "election")
        self.assertEqual(out["gain_recognized_731a1"], "0.00")

    def test_without_section_732d_inventory_keeps_partnership_basis(self):
        q = example()
        del q["section_732d"]
        q["scope"] = {"no_section_751b_737_or_704c1b": True, "no_section_732d_732f_or_731c3_reduction": True,
                      "marketable_securities_listed_as_property": True}
        got = {a["asset_id"]: a["distributee_basis"] for a in run(q)["distributed_property"]}
        self.assertEqual(got["INV"], "3500.00")
        self.assertEqual(sum(float(v) for v in got.values()), 15500.0)

    def test_nonliquidating_basis_limited_by_outside_basis(self):
        q = example()
        q["liquidating"] = False
        q["basis_in_interest_before"] = "5000.00"
        q["property"] = [q["property"][0]]
        out = run(q)
        self.assertEqual(out["distributed_property"][0]["distributee_basis"], "3500.00")
        self.assertEqual(out["basis_in_interest_after"], "0.00")

    def test_two_year_window(self):
        self.assertEqual(run(example(distribution_date="2025-12-31", interest_acquired_date="2023-12-31"))
                         ["distributed_property"][0]["distributee_basis"], "4000.00")
        with self.assertRaisesRegex(WorkpaperError, "within 2 years"):
            run(example(interest_acquired_date="2023-06-29"))

    def test_mandatory_after_two_years(self):
        cond = {"fmv_over_110_percent_of_basis_at_transfer": True,
                "liquidation_would_shift_basis_to_depreciable_property": True,
                "adjustment_would_change_basis_of_distributed_property": True}
        out = run(example(basis="mandatory", interest_acquired_date="2020-01-15", mandatory_conditions=cond))
        self.assertEqual(out["distributed_property"][0]["distributee_basis"], "4000.00")
        bad = dict(cond, fmv_over_110_percent_of_basis_at_transfer=False)
        with self.assertRaisesRegex(WorkpaperError, "three"):
            run(example(basis="mandatory", interest_acquired_date="2020-01-15", mandatory_conditions=bad))

    def test_like_property_carries_the_adjustment(self):
        same = run(example())
        like = run(example(distributed_property_is_the_adjusted_property="like_property_with_relinquished_interest"))
        self.assertEqual([r["distributee_basis"] for r in like["distributed_property"]],
                         [r["distributee_basis"] for r in same["distributed_property"]])
        self.assertTrue(any("1.732-1(d)(1)(v)" in n for n in like["section_732d"]["review"]))

    def test_decrease_and_refusals(self):
        out = run(example(adjustments=[{"asset_id": "Y", "amount": "-1000.00"}]))
        f = out["form_7217"]
        self.assertEqual(f["part_ii"][2]["b"], "3000.00")
        cases = [
            (dict(adjustments=[{"asset_id": "Z", "amount": "1.00"}]), "not distributed"),
            (dict(adjustments=[{"asset_id": "X", "amount": "-2000.01"}]), "below zero"),
            (dict(no_section_754_election_at_transfer=False), "754"),
            (dict(distributed_property_is_the_adjusted_property=False), "like_property"),
            (dict(distribution_date="2024-01-01"), "before the transfer"),
            (dict(adjustments=[]), "at least one"),
            (dict(basis="other"), "election or mandatory"),
        ]
        for change, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(WorkpaperError, message):
                run(example(**change))
        q = example()
        q["scope"] = {"no_section_751b_737_or_704c1b": True, "no_section_732d_732f_or_731c3_reduction": True,
                      "marketable_securities_listed_as_property": True}
        with self.assertRaises(WorkpaperError):
            run(q)
        q = example()
        changed = copy.deepcopy(q)
        changed["section_732d"]["adjustments"][0]["amount"] = "600.00"
        with self.assertRaisesRegex(WorkpaperError, "changed after review"):
            calculate(changed, digest(q))


if __name__ == "__main__":
    unittest.main()
