"""Special allocations under the interim closing method (synthetic)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import INTERIM_SPECIAL_SCOPE, allocate
from tests.test_partnership_interim_closing import interim_fixture


def sa(aid, boxes, first, second):
    return {"allocation_id": aid, "boxes": boxes,
            "segment_units": [{"start": "2025-01-01", "units": first}, {"start": "2025-07-01", "units": second}],
            "agreement_source_id": "agreement-" + aid, "reviewed": True}


def fixture(allocs):
    q = interim_fixture()
    q["scope"] = dict.fromkeys(INTERIM_SPECIAL_SCOPE, True)
    q["special_allocations"] = allocs
    return q


def run(q):
    return allocate(q, digest(q))


class InterimSpecialAllocationTests(unittest.TestCase):
    def test_each_segment_uses_its_own_agreed_ratio(self):
        # Box 1: the first segment's 10,000 all to B; the second segment's 30,000 to A and C equally.
        r = run(fixture([sa("ord", ["1"], {"B": 1}, {"A": 1, "C": 1})]))
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        got = [r["owners"][p]["box_candidates"]["1"] for p in "ABC"]
        self.assertEqual(got, ["15000.00", "10000.00", "15000.00"])
        # Other boxes still follow each segment's units.
        self.assertEqual([r["owners"][p]["box_candidates"]["13A"] for p in "AB"], ["400.00", "400.00"])
        self.assertEqual(r["special_allocations"][0]["segment_units"][1]["units"], {"A": 1, "C": 1})

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "holding no interest"):
            run(fixture([sa("ord", ["1"], {"C": 1}, {"C": 1})]))
        bad = sa("ord", ["1"], {"B": 1}, {"B": 1})
        bad["segment_units"] = bad["segment_units"][:1]
        with self.assertRaisesRegex(WorkpaperError, "each segment"):
            run(fixture([bad]))
        with self.assertRaisesRegex(WorkpaperError, "6a and 6b"):
            run(fixture([sa("d", ["6a"], {"A": 1}, {"A": 1})]))
        q = interim_fixture()
        q["special_allocations"] = [sa("ord", ["1"], {"B": 1}, {"B": 1})]
        with self.assertRaises(WorkpaperError):
            run(q)


if __name__ == "__main__":
    unittest.main()
