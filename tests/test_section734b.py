"""Section 734(b) adjustment and 1.755-1(c) allocation (synthetic, plus the (c)(6) example)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section734b import calculate


def dist(asset_id, klass, pship, partner):
    return {"asset_id": asset_id, "property_class": klass, "partnership_basis": pship, "distributee_basis": partner}


def rem(asset_id, klass, basis, fmv):
    return {"asset_id": asset_id, "property_class": klass, "adjusted_basis": basis, "fair_market_value": fmv}


def request(distributed, remaining, gain="0.00", loss="0.00", liquidating=True, election=True):
    return {"tax_year": 2025, "section_754_election": election,
            "distribution": {"distributee": "A", "date": "2025-07-01", "liquidating": liquidating,
                             "gain_recognized_731a1": gain, "loss_recognized_731a2": loss,
                             "distributed_property": distributed},
            "remaining_property": remaining, "source_id": "ws-734b", "reviewed": True}


def run(q):
    return calculate(q, digest(q))


def by_asset(out):
    return {a["asset_id"]: a["adjustment"] for a in out["asset_allocation"]}


class Section734bTests(unittest.TestCase):
    def test_1_755_1_c_6_example(self):
        out = run(request([dist("3", "capital_gain", "50000.00", "25000.00"),
                           dist("5", "ordinary_income", "50000.00", "50000.00")],
                          [rem("1", "capital_gain", "25000.00", "75000.00"),
                           rem("2", "capital_gain", "100000.00", "117500.00"),
                           rem("6", "ordinary_income", "50000.00", "45000.00")]))
        self.assertEqual(out["class_adjustment"], {"capital_gain": "25000.00", "ordinary_income": "0.00"})
        self.assertEqual(by_asset(out), {"1": "18518.52", "2": "6481.48"})

    def test_increase_beyond_appreciation_goes_by_fmv(self):
        out = run(request([], [rem("x", "capital_gain", "100.00", "200.00"),
                               rem("y", "capital_gain", "300.00", "300.00")], gain="300.00", liquidating=False))
        # First 100 to x (its appreciation), then 200 by FMV 200:300 -> 80 and 120.
        self.assertEqual(by_asset(out), {"x": "180.00", "y": "120.00"})

    def test_decrease_depreciation_first_then_basis_and_carryover(self):
        out = run(request([dist("d", "capital_gain", "100.00", "500.00")],
                          [rem("x", "capital_gain", "300.00", "200.00"),
                           rem("y", "capital_gain", "100.00", "400.00")]))
        # Decrease 400: 100 to x's depreciation, then 300 by remaining basis 200:100.
        self.assertEqual(by_asset(out), {"x": "-300.00", "y": "-100.00"})
        self.assertEqual(out["carryover"], {})
        big = run(request([dist("d", "capital_gain", "0.00", "1000.00")],
                          [rem("x", "capital_gain", "300.00", "200.00")]))
        self.assertEqual(by_asset(big), {"x": "-300.00"})
        self.assertEqual(big["carryover"], {"capital_gain": "-700.00"})

    def test_gain_goes_to_capital_gain_property_only_and_waits_without_it(self):
        out = run(request([], [rem("inv", "ordinary_income", "10.00", "50.00")], gain="40.00", liquidating=False))
        self.assertEqual(out["asset_allocation"], [])
        self.assertEqual(out["carryover"], {"capital_gain": "40.00"})

    def test_no_election_needs_a_substantial_basis_reduction(self):
        small = run(request([dist("d", "capital_gain", "0.00", "250000.00")],
                            [rem("x", "capital_gain", "900000.00", "900000.00")], election=False))
        self.assertFalse(small["adjustment_required"])
        self.assertEqual(small["asset_allocation"], [])
        big = run(request([dist("d", "capital_gain", "0.00", "250000.01")],
                          [rem("x", "capital_gain", "900000.00", "900000.00")], election=False))
        self.assertTrue(big["substantial_basis_reduction"])
        self.assertEqual(by_asset(big), {"x": "-250000.01"})

    def test_refusals(self):
        bad = [request([], [], loss="1.00", liquidating=False),
               request([dist("d", "capital_gain", "1.00", "2.00")], [], liquidating=False),
               request([], [], gain="1.00", loss="1.00"),
               request([dist("d", "inventory", "1.00", "1.00")], [])]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)
        with self.assertRaises(WorkpaperError):
            calculate(request([], []), "0" * 64)


if __name__ == "__main__":
    unittest.main()


class DistributionToSection734bTests(unittest.TestCase):
    def test_1_755_1_c_6_from_the_distribution_workpaper(self):
        from taxora.partnership_distribution import SCOPE, calculate as distribute
        d = {"tax_year": 2025, "partner": "A", "liquidating": True, "basis_in_interest_before": "75000.00",
             "money_distributed": "0.00", "marketable_securities_fmv": "0.00", "scope": dict.fromkeys(SCOPE, True), "source_id": "ws", "reviewed": True,
             "property": [{"asset_id": "3", "kind": "other", "property_class": "capital_gain",
                           "partnership_basis": "50000.00", "fair_market_value": "50000.00"},
                          {"asset_id": "5", "kind": "inventory", "property_class": "ordinary_income",
                           "partnership_basis": "50000.00", "fair_market_value": "50000.00"}]}
        out = distribute(d, digest(d))
        self.assertEqual({a["asset_id"]: a["distributee_basis"] for a in out["distributed_property"]},
                         {"3": "25000.00", "5": "50000.00"})
        inputs = out["section_734b_inputs"]
        q = request(inputs["distributed_property"],
                    [rem("1", "capital_gain", "25000.00", "75000.00"),
                     rem("2", "capital_gain", "100000.00", "117500.00")],
                    gain=inputs["gain_recognized_731a1"], loss=inputs["loss_recognized_731a2"])
        self.assertEqual(by_asset(run(q)), {"1": "18518.52", "2": "6481.48"})
