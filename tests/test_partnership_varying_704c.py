"""Section 704(c) property under the proration method with varying interests (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import VARYING_704C_SCOPE, allocate
from tests.test_partnership_section704c import prop
from tests.test_partnership_varying_allocation import varying_fixture


def fixture(props):
    q = varying_fixture()
    q["scope"] = dict.fromkeys(VARYING_704C_SCOPE, True)
    q["section_704c_properties"] = props
    return q


def run(q):
    return allocate(q, digest(q))


class Varying704cTests(unittest.TestCase):
    def test_book_shares_are_day_weighted(self):
        # B contributed the property and held 40% all year. Day-weighted shares: A 911/1825, B 730/1825,
        # C 184/1825. Noncontributors' book shares of 1,000 book depreciation: A 499.18, C 100.82 (600 in all),
        # more than the 400 of tax depreciation, so the ceiling rule shares 400 between A and C by book share:
        # A 400 x 911/1095 = 332.79, C 67.21.
        r = run(fixture([prop(contributor="B")]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        ev = r["section_704c"][0]
        self.assertEqual(ev["tax_depreciation"], {"A": "332.79", "B": "0.00", "C": "67.21"})
        self.assertTrue(ev["depreciation_ceiling_rule_applied"])

    def test_contributor_must_hold_all_year(self):
        with self.assertRaisesRegex(WorkpaperError, "all year"):
            run(fixture([prop(contributor="C")]))


if __name__ == "__main__":
    unittest.main()
