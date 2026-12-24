"""Synthetic checks for the varying-interest (proration method) 1065 allocation."""
import copy
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import DEBT, PERIODS, VARYING_SCHEMA, VARYING_SCOPE, allocate, basis
from tests.test_partnership_workpapers import basis_fixture, fixture, money


def period(start, end, holdings):
    return {"start": start, "end": end, "source_id": "ledger-" + start, "reviewed": True,
            "total_units": sum(holdings.values()), "holdings": holdings}


def varying_fixture():
    q = fixture()
    q["schema"] = VARYING_SCHEMA
    q["scope"] = dict.fromkeys(VARYING_SCOPE, True)
    for o in q["owners"]:
        del o["allocation_units"]
    q["owners"].append({"owner_id": "C", "agreement_source_id": "agreement-C", "reviewed": True,
                        "liabilities": {p: {d: money(0, "debt-C-" + p + "-" + d) for d in DEBT}
                                        for p in PERIODS}})
    # C buys half of A's interest; under the calendar day convention the sale on
    # June 30 is treated as made at the end of that day, so A holds through June 30.
    q["interest_periods"] = [period("2025-01-01", "2025-06-30", {"A": 60, "B": 40}),
                             period("2025-07-01", "2025-12-31", {"A": 40, "B": 40, "C": 20})]
    q["proration_agreement"] = {"source_id": "proration-agreement", "agreement_date": "2026-02-01",
                                "return_due_date": "2026-03-16", "reviewed": True}
    return q


def run(q):
    return allocate(q, digest(q))


class VaryingAllocationTests(unittest.TestCase):
    def test_day_weighted_shares_hand_computed(self):
        r = run(varying_fixture())
        self.assertTrue(r["component_reconciled"])
        a, b, c = (r["owners"][o] for o in ("A", "B", "C"))
        # A: (60 x 181 + 40 x 184) / (100 x 365) = 18220/36500; C: 20 x 184 / 36500.
        self.assertEqual(a["allocation_fraction"], {"numerator": 911, "denominator": 1825})
        self.assertEqual(c["allocation_fraction"], {"numerator": 184, "denominator": 1825})
        # Line 1 of 40,000.00: A 19,967.1232..., B 16,000.00, C 4,032.8767...;
        # the one leftover cent goes to the largest remainder (C).
        self.assertEqual([a["box_candidates"]["1"], b["box_candidates"]["1"], c["box_candidates"]["1"]],
                         ["19967.12", "16000.00", "4032.88"])
        self.assertEqual(r["version"], "2025.US.1065.varying-interest-proration.1")
        self.assertEqual([p["days"] for p in r["interest_periods"]], [181, 184])
        self.assertIn("Treas. Reg. 1.706-4", r["sources"])

    def test_allocations_tie_to_schedule_k(self):
        r = run(varying_fixture())
        for line in ("1", "2", "5", "6a", "6b", "8", "9a", "10", "12", "13A", "18A", "18C"):
            total = sum(float(o["box_candidates"][line]) for o in r["owners"].values())
            self.assertAlmostEqual(total, float(r["schedule_k_candidates"][line]), places=2)
        self.assertFalse([d for d in r["diagnostics"] if d["code"] == "1065.CONTROL_MISMATCH"])

    def test_periods_must_cover_year_without_gaps(self):
        q = varying_fixture()
        q["interest_periods"][1]["start"] = "2025-07-02"
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_single_period_belongs_to_fixed_schema(self):
        q = varying_fixture()
        q["interest_periods"] = [period("2025-01-01", "2025-12-31", {"A": 40, "B": 40, "C": 20})]
        with self.assertRaisesRegex(WorkpaperError, "fixed schema"):
            run(q)

    def test_agreement_after_due_date_refused(self):
        q = varying_fixture()
        q["proration_agreement"]["agreement_date"] = "2026-03-17"
        with self.assertRaisesRegex(WorkpaperError, "due date"):
            run(q)

    def test_scope_attestations_required(self):
        q = varying_fixture()
        q["scope"]["no_extraordinary_items_1_706_4e"] = False
        with self.assertRaises(WorkpaperError):
            run(q)
        q = varying_fixture()
        q["scope"]["unchanged_roster_and_uniform_allocation_rights"] = True
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_partner_with_no_interest_refused(self):
        q = varying_fixture()
        q["interest_periods"][1]["holdings"] = {"A": 60, "B": 40}
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_fixed_schema_unchanged(self):
        r = run(fixture())
        self.assertEqual(r["version"], "2025.US.1065.fixed-allocation.1")
        self.assertNotIn("interest_periods", r)

    def test_linked_basis_accepts_varying_source(self):
        source = varying_fixture()
        q = basis_fixture("B", source)
        r = basis(q, digest(q))
        self.assertTrue(r["component_reconciled"])


if __name__ == "__main__":
    unittest.main()


class VaryingAllocation2024Tests(unittest.TestCase):
    """2024 (a 366-day year): the same proration rules (Treas. Reg. 1.706-4), with the 2024 dates."""

    def fixture_2024(self):
        q = varying_fixture()
        q["tax_year"] = 2024
        q["return_id"] = "1065-2024"
        q["interest_periods"] = [period("2024-01-01", "2024-06-30", {"A": 60, "B": 40}),
                                 period("2024-07-01", "2024-12-31", {"A": 40, "B": 40, "C": 20})]
        q["proration_agreement"].update(agreement_date="2025-02-01", return_due_date="2025-03-17")
        for pay in q["payments"]:
            pay["date"] = pay["date"].replace("2025", "2024")
        return q

    def test_day_weighted_shares_in_a_leap_year(self):
        r = run(self.fixture_2024())
        a, b, c = (r["owners"][o] for o in ("A", "B", "C"))
        # A: (60 x 182 + 40 x 184) / (100 x 366) = 18280/36600 = 457/915; C: 20 x 184 / 36600 = 92/915.
        self.assertEqual(a["allocation_fraction"], {"numerator": 457, "denominator": 915})
        self.assertEqual(c["allocation_fraction"], {"numerator": 92, "denominator": 915})
        # Line 1 of 40,000.00: A 19,978.14, B 16,000.00, C 4,021.86.
        self.assertEqual([a["box_candidates"]["1"], b["box_candidates"]["1"], c["box_candidates"]["1"]],
                         ["19978.14", "16000.00", "4021.86"])
        self.assertEqual([p["days"] for p in r["interest_periods"]], [182, 184])

    def test_2024_dates_checked(self):
        q = self.fixture_2024()
        q["proration_agreement"].update(agreement_date="2027-02-01", return_due_date="2027-03-15")
        with self.assertRaisesRegex(WorkpaperError, "2024 return due date"):
            run(q)
        q = self.fixture_2024()
        q["interest_periods"][1]["end"] = "2025-12-31"
        with self.assertRaises(WorkpaperError):
            run(q)
