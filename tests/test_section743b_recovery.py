"""Recovery of a positive section 743(b) adjustment (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section743b_recovery import calculate


def request(props, other=None):
    return {"tax_year": 2025, "transferee": "T", "transfer_date": "2025-03-01", "properties": props,
            "other_property_depreciation_share": other, "source_id": "ws-743b-rec", "reviewed": True}


def decrease(adj, basis, recovered, share):
    return {"asset_id": "asset2", "adjustment": adj, "sale": None,
            "recovery": {"method": "section168_remaining_life", "partnership_basis_at_transfer": basis,
                         "partnership_basis_recovered_in_year": recovered,
                         "transferee_share_of_depreciation": share}}


def run(q):
    return calculate(q, digest(q))


class RecoveryTests(unittest.TestCase):
    def test_increase_recovered_as_new_five_year_property(self):
        out = run(request([{"asset_id": "equip", "adjustment": "10000.00",
                            "recovery": {"method": "macrs_gds", "recovery_years": 5, "convention": "half_year"},
                            "sale": None}]))
        row = out["properties"][0]
        # Table A-1, 5-year, half-year convention: 20% in the first year.
        self.assertEqual(row["first_year_recovery"], "2000.00")
        self.assertEqual(row["schedule"], ["2000.00", "3200.00", "1920.00", "1152.00", "1152.00", "576.00"])
        self.assertEqual(out["additional_depreciation_to_transferee"], "2000.00")
        self.assertEqual(row["adjustment_remaining"], "8000.00")

    def test_bonus_depreciation_on_an_increase(self):
        ok = {"no_prior_depreciable_interest_in_lookback": True, "transferor_not_related_under_179d2": True,
              "basis_not_carryover_or_1014_and_cost_under_179d3": True,
              "no_binding_contract_before_transfer": True, "long_production_or_aircraft": False,
              "elect_transitional_40_60": False, "elect_out_for_class": False}

        def one(adj, bonus, when="2025-03-01"):
            q = request([{"asset_id": "outlet", "adjustment": adj, "sale": None,
                          "recovery": {"method": "macrs_gds_with_bonus", "recovery_years": 5,
                                       "convention": "half_year", "bonus": bonus}}])
            q["transfer_date"] = when
            return run(q)["properties"][0]

        # 1.168(k)-2(b)(3)(vii) Example 14's $105 adjustment, transferred after January 19, 2025: 100%.
        row = one("105.00", ok)
        self.assertEqual((row["special_depreciation_allowance"], row["first_year_recovery"],
                          row["adjustment_remaining"]), ("105.00", "105.00", "0.00"))
        # The transitional election: 40% bonus, then 20% of the remaining 6,000.
        row = one("10000.00", dict(ok, elect_transitional_40_60=True))
        self.assertEqual((row["special_depreciation_allowance"], row["first_year_recovery"]), ("4000.00", "5200.00"))
        # Acquired before January 20, 2025: 40%.
        self.assertEqual(one("10000.00", ok, when="2025-01-10")["special_depreciation_allowance"], "4000.00")
        # Electing out leaves plain MACRS.
        self.assertEqual(one("10000.00", dict(ok, elect_out_for_class=True))["first_year_recovery"], "2000.00")
        # Examples 15-17: a related buyer, a section 1014 basis or a prior depreciable interest.
        for k in ("transferor_not_related_under_179d2", "basis_not_carryover_or_1014_and_cost_under_179d3",
                  "no_prior_depreciable_interest_in_lookback"):
            with self.assertRaises(WorkpaperError):
                one("105.00", dict(ok, **{k: False}))

    def test_remedial_method_property(self):
        # 1.743-1(j)(4)(i)(C) Example 2: T's $320,000 adjustment is all built-in gain, which the
        # partnership's excess book basis still carries; it is recovered with that basis.
        # Synthetic year: 40,000 of the 320,000 excess book basis is recovered.
        def one(adj, part, rest):
            return run(request([{"asset_id": "prop", "adjustment": adj, "sale": None,
                                 "recovery": {"method": "remedial_704c", "portion_from_704c_built_in_gain": part,
                                              "excess_book_basis_at_transfer": "320000.00",
                                              "excess_book_basis_recovered_in_year": "40000.00",
                                              "rest": rest}}]))

        out = one("320000.00", "320000.00", None)
        self.assertEqual(out["properties"][0]["first_year_recovery"], "40000.00")
        self.assertEqual(out["properties"][0]["adjustment_remaining"], "280000.00")
        # 10,000 more than the built-in gain is new 5-year property: 20% of it this year.
        macrs = {"method": "macrs_gds", "recovery_years": 5, "convention": "half_year"}
        out = one("330000.00", "320000.00", macrs)
        self.assertEqual(out["properties"][0]["first_year_recovery"], "42000.00")
        self.assertEqual(out["properties"][0]["rest_recovery"]["amount"], "10000.00")
        for bad in (("330000.00", "320000.00", None),  # the rest needs a recovery
                    ("320000.00", "330000.00", None),  # part larger than the adjustment
                    ("320000.00", "320000.00", macrs),  # nothing left for the rest
                    ("330000.00", "320000.00", dict(macrs, method="macrs_gds_with_bonus"))):
            with self.assertRaises(WorkpaperError):
                one(*bad)

    def test_sale_reduces_transferee_gain_by_remaining_adjustment(self):
        out = run(request([{"asset_id": "land", "adjustment": "7000.00", "recovery": None,
                            "sale": {"transferee_share_of_partnership_gain_loss": "7000.00"}}]))
        self.assertEqual(out["properties"][0]["transferee_gain_loss_on_sale"], "0.00")

    def test_refusals(self):
        bad = [request([{"asset_id": "a", "adjustment": "1.00", "recovery": None, "sale": None}], other="1.00"),
               request([decrease("-1000.00", "100.00", "200.00", "0.00")]),
               request([decrease("-1000.00", "0.00", "0.00", "0.00")]),
               request([decrease("-1000.00", "100.00", "100.00", "0.00")]),  # excess, other share missing
               request([dict(decrease("-1.00", "1.00", "1.00", "1.00"),
                             recovery={"method": "macrs_gds", "recovery_years": 5, "convention": "half_year"})]),
               request([{"asset_id": "a", "adjustment": "1.00", "sale": None,
                         "recovery": {"method": "bonus", "recovery_years": 5, "convention": "half_year"}}]),
               request([{"asset_id": "a", "adjustment": "1.00", "sale": None,
                         "recovery": {"method": "macrs_gds", "recovery_years": 4, "convention": "half_year"}}])]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)

    def test_regulation_example_2_decrease(self):
        # 1.743-1(j)(4)(ii) Example 2: $30,000 decrease, $60,000 basis at transfer, $20,000 recovered a
        # year; T's $15,000 traditional-method share nets to $5,000.
        out = run(request([decrease("-30000.00", "60000.00", "20000.00", "15000.00")]))
        row = out["properties"][0]
        self.assertEqual(row["decrease_recovered"], "10000.00")
        self.assertEqual(row["net_depreciation_from_property"], "5000.00")
        self.assertEqual(row["adjustment_remaining"], "-20000.00")
        self.assertEqual(out["ordinary_income_from_decrease"], "0.00")

    def test_regulation_examples_1_and_3_excess(self):
        # Example 1: $500 recovered against a $1,000 share leaves $500.
        row = run(request([decrease("-500.00", "1.00", "1.00", "1000.00")]))["properties"][0]
        self.assertEqual(row["net_depreciation_from_property"], "500.00")
        # Example 3: $1,000 recovered, $500 share, no other depreciation: $500 ordinary income.
        out = run(request([decrease("-1000.00", "1.00", "1.00", "500.00")], other="0.00"))
        self.assertEqual(out["ordinary_income_from_decrease"], "500.00")
        # With $300 of other-property depreciation, $300 is absorbed and $200 is income.
        out = run(request([decrease("-1000.00", "1.00", "1.00", "500.00")], other="300.00"))
        self.assertEqual(out["decrease_applied_to_other_property"], "300.00")
        self.assertEqual(out["ordinary_income_from_decrease"], "200.00")

    def test_sale_after_decrease_increases_gain(self):
        p = dict(decrease("-30000.00", "60000.00", "20000.00", "15000.00"),
                 sale={"transferee_share_of_partnership_gain_loss": "-5000.00"})
        row = run(request([p]))["properties"][0]
        # (j)(3)(i): the share is increased by the $20,000 decrease still unrecovered.
        self.assertEqual(row["transferee_gain_loss_on_sale"], "15000.00")


if __name__ == "__main__":
    unittest.main()
