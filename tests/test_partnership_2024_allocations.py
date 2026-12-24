"""2024 partnership allocations beyond the fixed schema (opened 2026-12-24).

The interim closing, extraordinary item, special allocation, section 704(c) and property distribution
workpapers follow sections 704 and 706 and Treas. Regs. 1.704-1, 1.704-3 and 1.706-4, which apply
to 2024 as to 2025. Each 2025 fixture here is moved a year back (2025 dates to 2024, 2026 due dates to
2025); amounts that don't depend on the number of days come out the same.
"""
import copy
import json
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import allocate, basis


def back_a_year(q):
    text = json.dumps(q).replace('"2025-', '"__Y24-').replace('"2026-', '"2025-').replace('"__Y24-', '"2024-')
    out = json.loads(text)
    out["tax_year"] = 2024
    if "return_id" in out:
        out["return_id"] = out["return_id"].replace("2025", "2024")
    return out


def run(q):
    return allocate(q, digest(q))


class Allocations2024(unittest.TestCase):
    def test_interim_closing(self):
        from tests.test_partnership_interim_closing import interim_fixture
        r = run(back_a_year(interim_fixture()))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        o = r["owners"]
        # Closed books: line 1 first half 10,000 at 60/40, second half 30,000 at 40/40/20 (as in 2025).
        self.assertEqual([o[p]["box_candidates"]["1"] for p in "ABC"], ["18000.00", "16000.00", "6000.00"])
        self.assertEqual([s["days"] for s in r["segments"]], [182, 184])    # 2024 is a leap year

    def test_special_allocations_section_704c_and_extraordinary_items(self):
        from tests.test_partnership_special_allocations import sa_fixture, special
        from tests.test_partnership_section704c import c_fixture, prop
        from tests.test_partnership_extraordinary_items import ei_fixture, item
        for name, q in (("special", sa_fixture([special("sa-1", ["13A"], {"A": 1, "B": 3})])),
                        ("704c", c_fixture([prop()])),
                        ("extraordinary", ei_fixture([item("ei-1", "1", "5000", "2025-03-01")]))):
            with self.subTest(name=name):
                r25, r24 = run(q), run(back_a_year(q))
                self.assertTrue(r24["component_reconciled"], r24["diagnostics"])
                if name != "extraordinary":
                    self.assertEqual({p: o["box_candidates"] for p, o in r24["owners"].items()},
                                     {p: o["box_candidates"] for p, o in r25["owners"].items()})

    def test_property_distribution(self):
        from tests.test_partnership_property_distributions import basis_for, prop, with_property
        src = back_a_year(with_property(prop(1, "A", "3000")))
        r = allocate(src, digest(src))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        bad = copy.deepcopy(src)
        bad["property_distributions"][0]["date"] = "2025-01-02"
        with self.assertRaisesRegex(WorkpaperError, "2024 tax year"):
            allocate(bad, digest(bad))


if __name__ == "__main__":
    unittest.main()
