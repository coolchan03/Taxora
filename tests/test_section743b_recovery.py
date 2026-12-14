"""Recovery of a positive section 743(b) adjustment (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section743b_recovery import calculate


def request(props):
    return {"tax_year": 2025, "transferee": "T", "transfer_date": "2025-03-01", "properties": props,
            "source_id": "ws-743b-rec", "reviewed": True}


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

    def test_sale_reduces_transferee_gain_by_remaining_adjustment(self):
        out = run(request([{"asset_id": "land", "adjustment": "7000.00", "recovery": None,
                            "sale": {"transferee_share_of_partnership_gain_loss": "7000.00"}}]))
        self.assertEqual(out["properties"][0]["transferee_gain_loss_on_sale"], "0.00")

    def test_refusals(self):
        bad = [request([{"asset_id": "a", "adjustment": "-1.00", "recovery": None, "sale": None}]),
               request([{"asset_id": "a", "adjustment": "1.00", "sale": None,
                         "recovery": {"method": "bonus", "recovery_years": 5, "convention": "half_year"}}]),
               request([{"asset_id": "a", "adjustment": "1.00", "sale": None,
                         "recovery": {"method": "macrs_gds", "recovery_years": 4, "convention": "half_year"}}])]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
