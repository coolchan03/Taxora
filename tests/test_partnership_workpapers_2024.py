"""2024 for the standalone partnership workpapers (opened 2026-12-24).

Sections 731-737, 743 and 755 and Treas. Regs. 1.1446-2, 1.1446-3 and 1.1446-6 apply to 2024 as to
2025; the 2024 Partner's Instructions for Schedule K-1 use the same box 11 code F, box 13 code V and
box 20 code U for section 743(b) adjustments; Form 7217 (December 2024) is the first revision. Each
2025 case here is moved a year back and must give the same amounts. The section 743(b) recovery with
bonus depreciation uses the 2024 rate (60%).
"""
import json
import unittest

from taxora.individual_payroll import WorkpaperError, digest


def back(q):
    t = json.dumps(q).replace('"2025-', '"__Y-').replace('"2026-', '"2025-').replace('"2024-', '"2023-')
    t = t.replace('"__Y-', '"2024-')
    out = json.loads(t)
    out["tax_year"] = 2024
    return out


class Workpapers2024(unittest.TestCase):
    def check(self, fn, q, key):
        a = fn(q, digest(q))
        b = fn(back(q), digest(back(q)))
        self.assertEqual(b["tax_year"], 2024)
        self.assertEqual(b[key], a[key])
        bad = back(q)
        bad["tax_year"] = 2023
        with self.assertRaises(WorkpaperError):
            fn(bad, digest(bad))

    def test_section_743b(self):
        from taxora.section743b import calculate
        from tests.test_section743b import asset, request
        self.check(calculate, request([asset("all", "capital_gain", "55000.00", "76000.00", "7000.00")],
                                      outside="25333.33", cash="22000.00", liabilities="3333.33"), "computation")

    def test_section_734b(self):
        from taxora.section734b import calculate
        from tests.test_section734b import dist, rem, request
        q = request([dist("3", "capital_gain", "50000.00", "25000.00"), dist("5", "ordinary_income", "50000.00", "50000.00")],
                    [rem("1", "capital_gain", "25000.00", "75000.00"), rem("2", "capital_gain", "100000.00", "117500.00"),
                     rem("6", "ordinary_income", "50000.00", "45000.00")])
        self.check(calculate, q, "class_adjustment")

    def test_section_737(self):
        from taxora.section737 import calculate
        from tests.test_section737 import contributed, got, request
        self.check(calculate, request("20000.00", "0.00", [got("B", "30000.00")], [contributed("A", "7000.00")]),
                   "section_737_gain")

    def test_section_743b_k1(self):
        from taxora.section743b_k1 import calculate
        from tests.test_section743b_k1 import item, request
        q = request([{"partner_id": "A", "items": [item("asset_x", "intangible_assets", "-1000.00", "13000.00"),
                                                   item("asset_y", "buildings_and_other_depreciable", "600.00", "-1800.00")]}])
        self.check(calculate, q, "partners")

    def test_section_743b_recovery(self):
        from taxora.section743b_recovery import calculate
        from tests.test_section743b_recovery import request
        q = request([{"asset_id": "equip", "adjustment": "10000.00",
                      "recovery": {"method": "macrs_gds", "recovery_years": 5, "convention": "half_year"}, "sale": None}])
        self.check(calculate, q, "properties")

    def test_section_743b_recovery_bonus_2024(self):
        # 2024: 60% special allowance on a 10,000 increase = 6,000; then 20% of 4,000 = 800 (Table A-1).
        from taxora.section743b_recovery import calculate
        from tests.test_section743b_recovery import request
        ok = {"no_prior_depreciable_interest_in_lookback": True, "transferor_not_related_under_179d2": True,
              "basis_not_carryover_or_1014_and_cost_under_179d3": True, "no_binding_contract_before_transfer": True,
              "long_production_or_aircraft": False, "elect_transitional_40_60": False, "elect_out_for_class": False}
        q = back(request([{"asset_id": "equip", "adjustment": "10000.00",
                           "recovery": {"method": "macrs_gds_with_bonus", "recovery_years": 5, "convention": "half_year",
                                        "bonus": ok}, "sale": None}]))
        row = calculate(q, digest(q))["properties"][0]
        self.assertEqual((row["special_depreciation_rate"], row["special_depreciation_allowance"], row["first_year_recovery"]),
                         ("0.60", "6000.00", "6800.00"))

    def test_partnership_distribution(self):
        from taxora.partnership_distribution import calculate
        from tests.test_partnership_distribution import prop, request
        self.check(calculate, request("100.00", "30.00", [prop("X", "50.00", "80.00")]), "distributed_property")

    def test_form_8804_ecti(self):
        from taxora.form8804_ecti import calculate
        from tests.test_form8804_ecti import partner
        from taxora.form8804_ecti import SCOPE
        q = {"tax_year": 2025, "publicly_traded_partnership": False,
             "partners": [partner("A", ordinary="150.00", ancg="50.00", loss="200.00", ded="50.00")],
             "scope": dict.fromkeys(SCOPE, True), "source_id": "ws-ecti", "reviewed": True}
        self.check(calculate, q, "partners")

    def test_form_8804c(self):
        from taxora.form8804c import consider
        from tests.test_form8804c import partner
        q = {"tax_year": 2025, "filing": "installment_1", "filing_due_date": "2025-04-15", "nol_percentage": 90,
             "partners": [partner()], "source_id": "ws-8804c", "reviewed": True}
        a = consider(q, digest(q))
        b = consider(back(q), digest(back(q)))
        self.assertEqual(b["partners"][0]["allowed"], a["partners"][0]["allowed"])


if __name__ == "__main__":
    unittest.main()
