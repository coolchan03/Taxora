"""Schedule K-1 reporting of section 743(b) adjustments (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora import section743b_k1, section743b_recovery


def item(aid, group, income, left, what="depreciation_or_amortization"):
    return {"asset_id": aid, "asset_grouping": group, "partnership_item": what,
            "income_adjustment": income, "unrecovered_at_year_end": left}


def request(partners):
    return {"tax_year": 2025, "partners": partners, "source_id": "ws-743b-k1", "reviewed": True}


def run(q):
    return section743b_k1.calculate(q, digest(q))


class K1Tests(unittest.TestCase):
    def test_faq_q4_3_nets_into_box_13_code_v(self):
        # IRS clarification Example Q4-3: $1,000 extra depreciation, $600 income: $400 in box 13 code V.
        out = run(request([{"partner_id": "A", "items": [
            item("asset_x", "intangible_assets", "-1000.00", "13000.00"),
            item("asset_y", "buildings_and_other_depreciable", "600.00", "-1800.00")]}]))
        row = out["partners"][0]
        self.assertIsNone(row["box_11_code_F"])
        self.assertEqual(row["box_13_code_V"], "400.00")
        self.assertEqual(row["box_20_code_U"], "11200.00")
        self.assertEqual(row["statement"]["unrecovered_by_asset_grouping"],
                         {"buildings_and_other_depreciable": "-1800.00", "intangible_assets": "13000.00"})

    def test_faq_q4_2_negative_adjustments_go_to_box_11_code_f(self):
        out = run(request([{"partner_id": "A", "items": [
            item("asset_x", "intangible_assets", "1000.00", "-13000.00"),
            item("asset_y", "buildings_and_other_depreciable", "600.00", "-1800.00")]}]))
        self.assertEqual(out["partners"][0]["box_11_code_F"], "1600.00")
        self.assertIsNone(out["partners"][0]["box_13_code_V"])

    def test_from_recovery_result(self):
        rq = {"tax_year": 2025, "transferee": "T", "transfer_date": "2025-03-01",
              "other_property_depreciation_share": None, "source_id": "ws", "reviewed": True,
              "properties": [
                  {"asset_id": "equip", "adjustment": "10000.00", "sale": None,
                   "recovery": {"method": "macrs_gds", "recovery_years": 5, "convention": "half_year"}},
                  {"asset_id": "bldg", "adjustment": "-30000.00", "sale": None,
                   "recovery": {"method": "section168_remaining_life", "partnership_basis_at_transfer": "60000.00",
                                "partnership_basis_recovered_in_year": "20000.00",
                                "transferee_share_of_depreciation": "15000.00"}},
                  {"asset_id": "land", "adjustment": "7000.00", "recovery": None,
                   "sale": {"transferee_share_of_partnership_gain_loss": "7000.00"}}]}
        rec = section743b_recovery.calculate(rq, digest(rq))
        partner = section743b_k1.items_from_recovery(
            rec, {"equip": "depreciable", "bldg": "buildings", "land": "land"})
        out = run(request([partner]))["partners"][0]
        # -2,000 recovery + 10,000 recovered decrease - 7,000 land on sale = +1,000.
        self.assertEqual(out["box_11_code_F"], "1000.00")
        # 8,000 left on equip, -20,000 left on the building, none on the land after the sale.
        self.assertEqual(out["box_20_code_U"], "-12000.00")
        self.assertEqual(out["statement"]["income_adjustment_by_partnership_item"],
                         {"depreciation_or_amortization": "8000.00", "gain_or_loss_on_sale": "-7000.00"})

    def test_prints_on_k1(self):
        from taxora.form1065_schedules import build_k1_print
        out = run(request([{"partner_id": "A", "items": [
            item("asset_x", "intangible_assets", "-1000.00", "13000.00"),
            item("asset_y", "buildings_and_other_depreciable", "600.00", "-1800.00")]}]))
        amounts = section743b_k1.k1_amounts(out["partners"][0])
        self.assertEqual(amounts, {"13V": "400.00", "20U": "11200.00"})
        rows = build_k1_print(amounts).rows
        self.assertEqual([r.box for r in rows], ["13V", "20U"])

    def test_refusals(self):
        bad = [request([{"partner_id": "A", "items": []}]),
               request([{"partner_id": "A", "items": [item("a", "g", "1.00", "0.00", what="other")]}]),
               request([{"partner_id": "A", "items": [item("a", "g", "1.00", "0.00"), item("a", "g", "1.00", "0.00")]}]),
               request([{"partner_id": "A", "items": [item("a", "g", "1.00", "0.00")]},
                        {"partner_id": "A", "items": [item("b", "g", "1.00", "0.00")]}]),
               dict(request([]), tax_year=2023)]
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)


if __name__ == "__main__":
    unittest.main()
