"""Sections 731, 732 and 733 on a partnership distribution (synthetic, hand-computed)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_distribution import SCOPE, calculate


def prop(aid, basis, fmv, kind="other", klass="capital_gain"):
    return {"asset_id": aid, "kind": kind, "property_class": klass, "partnership_basis": basis,
            "fair_market_value": fmv}


def inv(aid, basis, fmv):
    return prop(aid, basis, fmv, kind="inventory", klass="ordinary_income")


def request(outside, money, props, liquidating=False):
    return {"tax_year": 2025, "partner": "A", "liquidating": liquidating, "basis_in_interest_before": outside,
            "money_distributed": money, "marketable_securities_fmv": "0.00", "property": props, "scope": dict.fromkeys(SCOPE, True),
            "source_id": "ws-dist", "reviewed": True}


def run(q):
    return calculate(q, digest(q))


def bases(out):
    return {a["asset_id"]: a["distributee_basis"] for a in out["distributed_property"]}


class DistributionTests(unittest.TestCase):
    def test_current_distribution_keeps_partnership_basis(self):
        out = run(request("100.00", "30.00", [prop("X", "50.00", "80.00")]))
        self.assertEqual((out["gain_recognized_731a1"], bases(out), out["basis_in_interest_after"]),
                         ("0.00", {"X": "50.00"}, "20.00"))

    def test_current_distribution_limited_to_basis_left(self):
        out = run(request("100.00", "30.00", [prop("X", "90.00", "120.00")]))
        self.assertEqual((bases(out), out["basis_in_interest_after"]), ({"X": "70.00"}, "0.00"))

    def test_money_over_basis_is_gain(self):
        out = run(request("100.00", "120.00", [prop("X", "50.00", "60.00")]))
        self.assertEqual((out["gain_recognized_731a1"], bases(out)), ("20.00", {"X": "0.00"}))

    def test_liquidation_increase_to_appreciated_property_first(self):
        out = run(request("100.00", "10.00", [inv("I", "30.00", "40.00"), prop("C1", "20.00", "50.00"),
                                              prop("C2", "10.00", "10.00")], liquidating=True))
        self.assertEqual(bases(out), {"I": "30.00", "C1": "50.00", "C2": "10.00"})
        self.assertEqual((out["loss_recognized_731a2"], out["basis_in_interest_after"]), ("0.00", "0.00"))

    def test_liquidation_with_only_inventory_recognizes_loss(self):
        out = run(request("100.00", "10.00", [inv("I", "30.00", "40.00")], liquidating=True))
        self.assertEqual((bases(out), out["loss_recognized_731a2"]), ({"I": "30.00"}, "60.00"))
        self.assertEqual(out["section_734b_inputs"]["loss_recognized_731a2"], "60.00")
        cash_only = run(request("100.00", "70.00", [], liquidating=True))
        self.assertEqual(cash_only["loss_recognized_731a2"], "30.00")

    def test_inventory_decrease_depreciation_first_then_basis(self):
        out = run(request("50.00", "10.00", [inv("I1", "30.00", "20.00"), inv("I2", "30.00", "40.00"),
                                             prop("C", "5.00", "9.00")], liquidating=True))
        # 40 to place, inventory basis 60: decrease 20 = 10 of I1's depreciation, then 10 by basis 20:30.
        self.assertEqual(bases(out), {"I1": "16.00", "I2": "24.00", "C": "0.00"})

    def test_refusals(self):
        bad = [request("1.00", "0.00", [prop("X", "1.00", "1.00", kind="inventory")]),
               request("1.00", "0.00", [prop("X", "1.00", "1.00"), prop("X", "1.00", "1.00")])]
        q = request("1.00", "0.00", [])
        q["scope"]["no_section_732d_732f_or_731c3_reduction"] = False
        bad.append(q)
        for b in bad:
            with self.assertRaises(WorkpaperError):
                run(b)

    def test_form_7217_lines(self):
        out = run(request("100.00", "10.00", [inv("I", "30.00", "40.00"), prop("C1", "20.00", "50.00"),
                                              prop("C2", "10.00", "10.00")], liquidating=True))
        f = out["form_7217"]
        self.assertEqual((f["3"], f["4"], f["5c"], f["6"], f["7"], f["9"], f["10"]),
                         ("60.00", "100.00", "10.00", "10.00", "0.00", "90.00", "90.00"))
        self.assertEqual(f["part_ii"][1], {"asset_id": "C1", "b": "20.00", "d": "50.00", "e": "50.00"})
        current = run(request("100.00", "30.00", [prop("X", "90.00", "120.00")]))
        self.assertEqual(current["form_7217"]["10"], "70.00")
        self.assertIsNone(run(request("100.00", "30.00", []))["form_7217"])

    def test_marketable_securities_count_for_gain_but_not_basis_reduction(self):
        q = request("100.00", "60.00", [prop("MS", "30.00", "50.00")])
        q["marketable_securities_fmv"] = "50.00"
        out = run(q)
        # Gain: 60 cash + 50 securities - 100 basis = 10. Basis for property: 100 - 60 = 40,
        # so the securities keep the partnership's 30 (731(c)(4) increase not computed).
        self.assertEqual((out["gain_recognized_731a1"], bases(out)), ("10.00", {"MS": "30.00"}))
        self.assertEqual((out["form_7217"]["5c"], out["form_7217"]["7"], out["form_7217"]["9"]),
                         ("110.00", "10.00", "40.00"))


if __name__ == "__main__":
    unittest.main()
