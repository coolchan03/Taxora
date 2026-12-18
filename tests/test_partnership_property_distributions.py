"""Current property distributions on the partner basis worksheet, lines 8c-11b (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import (BASIS_PROPERTY_SCOPE, PROPERTY_SCOPE_KEY, SCOPE, allocate, basis)
from test_partnership_workpapers import basis_fixture, fixture


def prop(i, owner, basis_amount, fmv="9000"):
    return {"distribution_id": "pd-" + str(i), "owner_id": owner, "date": "2025-12-31",
            "property_id": "land-" + str(i), "partnership_basis": basis_amount, "fair_market_value": fmv,
            "source_id": "deed-" + str(i), "reviewed": True}


def with_property(*rows):
    src = fixture()
    src["scope"] = {(PROPERTY_SCOPE_KEY if k == "cash_only_nonliquidating_transactions" else k): True for k in SCOPE}
    src["property_distributions"] = list(rows)
    return src


def basis_for(src, partner="A"):
    q = basis_fixture(partner, source=src)
    q["scope"] = dict.fromkeys(BASIS_PROPERTY_SCOPE, True)
    return q


def run(q):
    return basis(q, digest(q))


class PropertyDistributionTests(unittest.TestCase):
    def test_property_at_partnership_basis_within_remaining_basis(self):
        # Partner A: line 7 is 31,100; money 20,000 and a 6,000 liability decrease leave 5,100.
        r = run(basis_for(with_property(prop(1, "A", "3000"))))
        p = r["part_i"]
        self.assertEqual((p["8a"], p["8c"], p["8d"], p["10"], p["11a"], p["11b"]),
                         ("-20000.00", "-3000.00", "-23000.00", "-29000.00", "2100.00", "0.00"))
        d = r["outputs"]["distributed_property"][0]
        self.assertEqual((d["partner_basis_section_732a"], d["basis_limited_by_732a2"]), ("3000.00", False))
        self.assertEqual(r["part_ii"]["14"], "1400.00")  # 700 of nondeductible expenses come first

    def test_section_732a2_limit_creates_no_gain(self):
        r = run(basis_for(with_property(prop(1, "A", "8000"))))
        p = r["part_i"]
        self.assertEqual((p["8c"], p["11a"], p["11b"]), ("-5100.00", "0.00", "0.00"))
        d = r["outputs"]["distributed_property"][0]
        self.assertEqual((d["partnership_basis"], d["partner_basis_section_732a"], d["basis_limited_by_732a2"]),
                         ("8000.00", "5100.00", True))
        self.assertEqual(r["outputs"]["basis_allowed_losses"], "0.00")

    def test_money_in_excess_of_basis_leaves_property_at_zero(self):
        src = with_property(prop(1, "A", "500"))
        src["payments"][2]["amount"] = "26000"
        src["schedule_k"]["19A"]["amount"] = "27000"
        q = basis_for(src)
        q["opening_basis"]["amount"] = "0"
        r = run(q)
        self.assertEqual((r["part_i"]["8c"], r["part_i"]["11b"]), ("0.00", "1900.00"))
        self.assertEqual(r["outputs"]["distributed_property"][0]["partner_basis_section_732a"], "0.00")

    def test_several_properties_over_the_limit_go_to_section_732c(self):
        with self.assertRaisesRegex(WorkpaperError, "732\\(c\\)"):
            run(basis_for(with_property(prop(1, "A", "4000"), prop(2, "A", "4000"))))
        r = run(basis_for(with_property(prop(1, "A", "2000"), prop(2, "A", "3000"))))
        self.assertEqual((r["part_i"]["8c"], r["part_i"]["11a"]), ("-5000.00", "100.00"))

    def test_scope_and_rows_are_checked(self):
        src = with_property(prop(1, "A", "3000"))
        src_cash_scope = dict(src, scope=dict.fromkeys(SCOPE, True))
        with self.assertRaises(WorkpaperError):
            allocate(src_cash_scope, digest(src_cash_scope))
        q = basis_for(src)
        q["scope"] = {k: True for k in BASIS_PROPERTY_SCOPE if k != "money_and_deemed_liability_distributions_applied_before_property"}
        with self.assertRaises(WorkpaperError):
            run(q)
        for bad in (prop(1, "C", "3000"), dict(prop(1, "A", "3000"), date="2024-12-31"),
                    dict(prop(1, "A", "3000"), partnership_basis="-1")):
            s = with_property(bad)
            with self.assertRaises(WorkpaperError):
                allocate(s, digest(s))
        s = with_property(prop(1, "A", "1"), prop(1, "A", "2"))
        with self.assertRaisesRegex(WorkpaperError, "Duplicate"):
            allocate(s, digest(s))
        s = with_property()
        with self.assertRaises(WorkpaperError):
            allocate(s, digest(s))

    def test_partner_without_property_keeps_the_ordinary_scope(self):
        r = allocate(with_property(prop(1, "A", "3000")), digest(with_property(prop(1, "A", "3000"))))
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["owners"]["B"]["property_distributions"], [])
        self.assertTrue(any(d["code"] == "1065.PROPERTY_DISTRIBUTIONS_K19B" for d in r["diagnostics"]))
        out = run(basis_fixture("B", source=with_property(prop(1, "A", "3000"))))
        self.assertNotIn("distributed_property", out["outputs"])


if __name__ == "__main__":
    unittest.main()
