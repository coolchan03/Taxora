"""Section 743(b) adjustment and section 755 allocation, checked against the regulation examples."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section743b import calculate


def asset(aid, klass, basis, fmv, gain, **over):
    a = {"asset_id": aid, "property_class": klass, "adjusted_basis": basis, "fair_market_value": fmv,
         "transferee_gain_loss": gain, "remedial_method": False, "transferee_has_interest": True,
         "source_id": "fa-2025", "reviewed": True}
    a.update(over)
    return a


def request(assets, outside, cash, liabilities="0.00", **over):
    q = {"tax_year": 2025, "trigger": "section_754_election",
         "transfer": {"transferee": "T", "transferor": "A", "kind": "sale_or_exchange",
                      "transfer_date": "2025-03-01", "notice_date": "2025-03-20"},
         "transferee_basis_in_interest": outside, "transferee_liability_share": liabilities,
         "liquidation_cash_to_transferee": cash, "assets": assets, "source_id": "ws-743b", "reviewed": True}
    q.update(over)
    return q


def run(q):
    return calculate(q, digest(q))


def by_asset(out):
    return {a["asset_id"]: a["adjustment"] for a in out["asset_allocation"]}


EXAMPLE_755 = [asset("1", "capital_gain", "25000.00", "75000.00", "37500.00"),
               asset("2", "capital_gain", "100000.00", "117500.00", "8750.00"),
               asset("3", "ordinary_income", "40000.00", "45000.00", "2500.00"),
               asset("4", "ordinary_income", "10000.00", "2500.00", "-3750.00")]


class Section743bTests(unittest.TestCase):
    def test_1_743_1_d_3_example_1(self):
        # One-third interest bought for $22,000; assets basis $55,000, FMV $76,000; liabilities $10,000.
        out = run(request([asset("all", "capital_gain", "55000.00", "76000.00", "7000.00")],
                          outside="25333.33", cash="22000.00", liabilities="3333.33"))
        c = out["computation"]
        self.assertEqual(c["previously_taxed_capital"], "15000.00")
        self.assertEqual(c["share_of_adjusted_basis"], "18333.33")
        self.assertEqual(c["section_743b_adjustment"], "7000.00")

    def test_1_743_1_d_3_example_2(self):
        out = run(request([asset("land", "capital_gain", "400.00", "1300.00", "700.00"),
                           asset("cash", "capital_gain", "2000.00", "2000.00", "0.00")],
                          outside="1100.00", cash="1100.00"))
        self.assertEqual(out["computation"]["previously_taxed_capital"], "400.00")
        self.assertEqual(out["computation"]["section_743b_adjustment"], "700.00")
        self.assertEqual(by_asset(out), {"land": "700.00", "cash": "0.00"})

    def test_1_755_1_examples_1(self):
        out = run(request(EXAMPLE_755, outside="120000.00", cash="120000.00"))
        self.assertEqual(out["computation"]["previously_taxed_capital"], "75000.00")
        self.assertEqual(out["computation"]["section_743b_adjustment"], "45000.00")
        self.assertEqual(out["class_allocation"]["ordinary_income"], "-1250.00")
        self.assertEqual(out["class_allocation"]["capital_gain"], "46250.00")
        self.assertEqual(by_asset(out), {"1": "37500.00", "2": "8750.00", "3": "2500.00", "4": "-3750.00"})

    def test_1_755_1_b_3_iv_example_2(self):
        # Sale for $110,000; the regulation rounds to $33,604 and $2,646.
        out = run(request(EXAMPLE_755, outside="110000.00", cash="120000.00"))
        self.assertEqual(out["computation"]["section_743b_adjustment"], "35000.00")
        self.assertEqual(out["class_allocation"]["capital_gain"], "36250.00")
        self.assertEqual(by_asset(out), {"1": "33603.90", "2": "2646.10", "3": "2500.00", "4": "-3750.00"})

    def test_capital_item_decrease_limited_to_its_basis(self):
        assets = [asset("C1", "capital_gain", "1000.00", "500.00", "-250.00"),
                  asset("C2", "capital_gain", "100.00", "900.00", "400.00"),
                  asset("O1", "ordinary_income", "1000.00", "1000.00", "0.00")]
        out = run(request(assets, outside="300.00", cash="1200.00"))
        self.assertEqual(out["computation"]["section_743b_adjustment"], "-750.00")
        self.assertEqual(by_asset(out), {"C1": "-650.00", "C2": "-100.00", "O1": "0.00"})
        self.assertTrue([a for a in out["asset_allocation"] if a["asset_id"] == "C2"][0]["limited_to_basis"])

    def test_class_decrease_beyond_capital_basis_moves_to_ordinary_by_fmv(self):
        assets = [asset("C1", "capital_gain", "100.00", "100.00", "0.00"),
                  asset("O1", "ordinary_income", "1000.00", "1000.00", "0.00"),
                  asset("O2", "ordinary_income", "3000.00", "3000.00", "0.00")]
        out = run(request(assets, outside="1550.00", cash="2050.00"))
        self.assertEqual(out["class_allocation"]["decrease_shifted_to_ordinary_income"], "400.00")
        self.assertEqual(by_asset(out), {"C1": "-100.00", "O1": "-100.00", "O2": "-300.00"})

    def test_notice_deadlines(self):
        late = request(EXAMPLE_755, outside="120000.00", cash="120000.00")
        late["transfer"]["notice_date"] = "2025-04-05"
        n = run(late)["notice"]
        self.assertEqual((n["due"], n["timely"]), ("2025-03-31", False))
        death = request(EXAMPLE_755, outside="120000.00", cash="120000.00")
        death["transfer"].update(kind="death", transfer_date="2025-06-01", notice_date=None)
        n = run(death)["notice"]
        self.assertEqual((n["due"], n["timely"]), ("2026-06-01", None))

    def test_refusals(self):
        good = request(EXAMPLE_755, outside="120000.00", cash="120000.00")
        with self.assertRaises(WorkpaperError):
            calculate(good, "0" * 64)
        bad = [request([asset("1", "capital_gain", "1.00", "1.00", "0.00", remedial_method=True)], "1.00", "1.00"),
               request(EXAMPLE_755, "1.00", "1.00", trigger="none"),
               request([], "1.00", "1.00"),
               request([asset("1", "inventory", "1.00", "1.00", "0.00")], "1.00", "1.00")]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
