"""Section 704(c) traditional method wired into the fixed allocation workpaper (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import SECTION_704C_SCOPE, allocate, basis
from tests.test_partnership_workpapers import basis_fixture, fixture


def prop(pid="building", contributor="A", sale=None, gain_box=None, tax_dep="400", book_dep="1000",
         book="10000", tax="4000", method="traditional"):
    return {"property_id": pid, "contributor": contributor, "method": method, "book_value_start": book,
            "tax_basis_start": tax, "book_depreciation": book_dep, "tax_depreciation": tax_dep,
            "sale": sale, "gain_box": gain_box, "source_id": "contribution-" + pid, "reviewed": True}


def c_fixture(props):
    q = fixture()
    q["scope"] = dict.fromkeys(SECTION_704C_SCOPE, True)
    q["section_704c_properties"] = props
    return q


def run(q):
    return allocate(q, digest(q))


class Section704cWorkpaperTests(unittest.TestCase):
    def test_depreciation_goes_to_noncontributor_up_to_book_share(self):
        # Box 1 40,000 already reflects the 400 of tax depreciation. Without it, 40,400
        # is shared 60/40 (A 24,240, B 16,160). B's book share of the 1,000 book
        # depreciation is 400, so all 400 of tax depreciation goes to B.
        r = run(c_fixture([prop()]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["1"], b["1"]), ("24240.00", "15760.00"))
        ev = r["section_704c"][0]
        self.assertEqual(ev["tax_depreciation"], {"A": "0.00", "B": "400.00"})
        self.assertFalse(ev["depreciation_ceiling_rule_applied"])  # 400 covers B's book share exactly
        self.assertIn("704(c)", r["sources"])

    def test_sale_gain_to_contributor(self):
        # Year-of-sale property (no depreciation): book 9,000, tax 3,600, sold for 10,000.
        # Box 10 is -2,000 in total; without the 6,400 gain the rest is -8,400 (A -5,040,
        # B -3,360). The 1,000 book gain is 600/400; tax gain 6,400: B 400, A 6,000.
        p = prop(sale={"amount_realized": "10000"}, gain_box="10", tax_dep="0", book_dep="0",
                 book="9000", tax="3600")
        r = run(c_fixture([p]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["10"], b["10"]), ("960.00", "-2960.00"))
        self.assertEqual((a["1"], b["1"]), ("24000.00", "16000.00"))

    def test_remedial_method(self):
        # Fully depreciated for tax (basis 0), book depreciation 1,000: B's 400 book share
        # has no tax depreciation behind it, so B gets a 400 remedial deduction and A 400
        # of offsetting income. Box 1 (40,000) is shared 60/40 first: A 24,000, B 16,000.
        r = run(c_fixture([prop(tax_dep="0", tax="0", book="5000", method="remedial")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["1"], b["1"]), ("24400.00", "15600.00"))
        self.assertEqual(r["section_704c"][0]["remedial_depreciation"], {"A": "-400.00", "B": "400.00"})

    def test_curative_method(self):
        # Same property as the remedial case; B's 400 shortfall is cured by moving 400 of
        # box 1 income from B to A (B's share of the 40,000 net box 1 income covers it).
        r = run(c_fixture([prop(tax_dep="0", tax="0", book="5000", method="curative")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["1"], b["1"]), ("24400.00", "15600.00"))
        self.assertEqual(r["section_704c"][0]["curative_income_shift"], {"A": "-400.00", "B": "400.00"})

    def test_curative_terms(self):
        # A 100 shortfall left from earlier years is caught up under the contribution-year
        # agreement: 500 of box 1 income moves from B to A this year.
        p = dict(prop(tax_dep="0", tax="0", book="5000", method="curative"),
                 curative_terms={"prior_shortfall": {"B": "100"}, "catch_up_agreement": True,
                                 "curative_cap": None, "sale_gain_cures_depreciation": False})
        r = run(c_fixture([p]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        a, b = r["owners"]["A"]["box_candidates"], r["owners"]["B"]["box_candidates"]
        self.assertEqual((a["1"], b["1"]), ("24500.00", "15500.00"))
        # A reasonable-period cap of 250 limits it.
        p["curative_terms"] = dict(p["curative_terms"], curative_cap="250")
        r = run(c_fixture([p]))
        self.assertEqual(r["section_704c"][0]["curative_shortfall_left"], {"B": "250.00"})
        # On a sale, curative gain is available; box 1 income here covers the 300 first.
        s = dict(prop(sale={"amount_realized": "10000"}, gain_box="10", tax_dep="0", book_dep="0", book="9000",
                      tax="3600", method="curative"),
                 curative_terms={"prior_shortfall": {"B": "300"}, "catch_up_agreement": False,
                                 "curative_cap": None, "sale_gain_cures_depreciation": True})
        ev = run(c_fixture([s]))["section_704c"][0]
        self.assertEqual(ev["curative_income_shift"], {"A": "-300.00", "B": "300.00"})
        self.assertEqual(ev["curative_gain_shift"], {"A": "0.00", "B": "0.00"})
        with self.assertRaisesRegex(WorkpaperError, "curative property only"):
            run(c_fixture([dict(prop(), curative_terms=s["curative_terms"])]))
        with self.assertRaisesRegex(WorkpaperError, "noncontributing"):
            run(c_fixture([dict(s, curative_terms=dict(s["curative_terms"], prior_shortfall={"A": "1"}))]))
        with self.assertRaisesRegex(WorkpaperError, "contribution-year"):
            run(c_fixture([dict(p, curative_terms=dict(p["curative_terms"], catch_up_agreement=False))]))

    def test_only_one_curative_property(self):
        props = [prop(pid=p, tax_dep="0", tax="0", book="5000", method="curative") for p in ("b1", "b2")]
        with self.assertRaisesRegex(WorkpaperError, "More than one curative"):
            run(c_fixture(props))

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "listed partner"):
            run(c_fixture([prop(contributor="Z")]))
        with self.assertRaisesRegex(WorkpaperError, "box 1, 9a or 10"):
            run(c_fixture([prop(sale={"amount_realized": "1"}, gain_box="2")]))
        with self.assertRaisesRegex(WorkpaperError, "needs a sale"):
            run(c_fixture([prop(gain_box="10")]))
        with self.assertRaisesRegex(WorkpaperError, "exceeds page 1"):
            run(c_fixture([prop(tax_dep="12000", book_dep="12000", tax="20000", book="20000")]))
        with self.assertRaisesRegex(WorkpaperError, "Duplicate"):
            run(c_fixture([prop(), prop()]))
        with self.assertRaisesRegex(WorkpaperError, "traditional, remedial or curative"):
            run(c_fixture([prop(method="other")]))
        with self.assertRaisesRegex(WorkpaperError, "at least one"):
            run(c_fixture([]))
        q = fixture()
        q["section_704c_properties"] = [prop()]
        with self.assertRaises(WorkpaperError):
            run(q)  # standard scope still says there is no 704(c) property

    def test_basis_accepts_704c_allocation_source(self):
        q = basis_fixture("B", c_fixture([prop()]))
        self.assertTrue(basis(q, digest(q))["component_reconciled"])


if __name__ == "__main__":
    unittest.main()
