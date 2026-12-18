"""Special allocations under the proration method with varying interests (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import VARYING_SPECIAL_SCOPE, allocate
from tests.test_partnership_varying_allocation import varying_fixture


def sa(aid, boxes, first, second):
    return {"allocation_id": aid, "boxes": boxes,
            "period_units": [{"start": "2025-01-01", "units": first}, {"start": "2025-07-01", "units": second}],
            "agreement_source_id": "agreement-" + aid, "reviewed": True}


def vs_fixture(allocs):
    q = varying_fixture()
    q["scope"] = dict.fromkeys(VARYING_SPECIAL_SCOPE, True)
    q["special_allocations"] = allocs
    return q


def run(q):
    return allocate(q, digest(q))


class VaryingSpecialAllocationTests(unittest.TestCase):
    def test_box_follows_each_periods_agreed_ratio(self):
        # Box 12 (6,000): all to B for Jan 1-Jun 30 (181 days), B and C equally for
        # Jul 1-Dec 31 (184 days). B = 6,000 x (181 + 92) / 365 = 4,487.67; C = 6,000 x 92 / 365 = 1,512.33.
        r = run(vs_fixture([sa("s179", ["12"], {"B": 1}, {"B": 1, "C": 1})]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        got = {o: r["owners"][o]["box_candidates"]["12"] for o in "ABC"}
        self.assertEqual(got, {"A": "0.00", "B": "4487.67", "C": "1512.33"})
        self.assertEqual(r["special_allocations"][0]["period_units"][1]["units"], {"B": 1, "C": 1})
        self.assertIn("proration", r["allocation_method"])

    def test_no_allocation_to_a_partner_before_it_held_an_interest(self):
        with self.assertRaisesRegex(WorkpaperError, "holding no interest"):
            run(vs_fixture([sa("s179", ["12"], {"C": 1}, {"C": 1})]))

    def test_refusals(self):
        bad = sa("s179", ["12"], {"B": 1}, {"B": 1})
        bad["period_units"] = bad["period_units"][:1]
        with self.assertRaisesRegex(WorkpaperError, "each interest period"):
            run(vs_fixture([bad]))
        with self.assertRaisesRegex(WorkpaperError, "6a and 6b"):
            run(vs_fixture([sa("d", ["6a"], {"A": 1}, {"A": 1})]))
        q = varying_fixture()
        q["special_allocations"] = [sa("s179", ["12"], {"B": 1}, {"B": 1})]
        with self.assertRaises(WorkpaperError):
            run(q)  # standard varying scope still says there are no special allocations


if __name__ == "__main__":
    unittest.main()
