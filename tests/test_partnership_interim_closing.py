"""Synthetic checks for the interim closing method (Treas. Reg. 1.706-4) 1065 allocation."""
import copy
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import (INTERIM_SCHEMA, INTERIM_SCOPE, PRO_RATA, allocate, basis)
from tests.test_partnership_varying_allocation import varying_fixture
from tests.test_partnership_workpapers import basis_fixture, money


def segment(start, end, holdings, items):
    return {"start": start, "end": end, "source_id": "closing-" + end, "reviewed": True,
            "total_units": sum(holdings.values()), "holdings": holdings,
            "items": {n: money(items.get(n, 0), "books-" + end + "-" + n) for n in PRO_RATA}}


def interim_fixture():
    q = varying_fixture()
    del q["interest_periods"], q["proration_agreement"]
    q["schema"] = INTERIM_SCHEMA
    q["scope"] = dict.fromkeys(INTERIM_SCOPE, True)
    k = {n: int(q["schedule_k"][n]["amount"]) for n in PRO_RATA}
    first = {"1": 10000, "6a": 1000, "6b": 1000}
    second = {n: k[n] - first.get(n, 0) for n in PRO_RATA}
    q["segments"] = [segment("2025-01-01", "2025-06-30", {"A": 60, "B": 40}, first),
                     segment("2025-07-01", "2025-12-31", {"A": 40, "B": 40, "C": 20}, second)]
    q["closing_agreement"] = None
    return q


def run(q):
    return allocate(q, digest(q))


class InterimClosingTests(unittest.TestCase):
    def test_items_follow_each_segments_books(self):
        r = run(interim_fixture())
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        o = r["owners"]
        # Line 1: first half 10,000 at 60/40; second half 30,000 at 40/40/20.
        self.assertEqual([o[p]["box_candidates"]["1"] for p in "ABC"], ["18000.00", "16000.00", "6000.00"])
        # Dividends: 6a 1,000 / 6b 1,000 then 6a 1,000 / 6b 500.
        self.assertEqual([o[p]["box_candidates"]["6a"] for p in "ABC"], ["1000.00", "800.00", "200.00"])
        self.assertEqual([o[p]["box_candidates"]["6b"] for p in "ABC"], ["800.00", "600.00", "100.00"])
        # Box 13A sits wholly in the second segment, so A gets 40%.
        self.assertEqual(o["A"]["box_candidates"]["13A"], "400.00")
        self.assertEqual(r["version"], "2025.US.1065.varying-interest-interim-closing.1")
        self.assertEqual(r["allocation_method"], "interim closing, calendar day convention")
        self.assertEqual([s["days"] for s in r["segments"]], [181, 184])
        self.assertFalse([d for d in r["diagnostics"] if d["code"] == "1065.CONTROL_MISMATCH"])

    def test_segments_must_add_up_to_schedule_k(self):
        q = interim_fixture()
        q["segments"][0]["items"]["1"]["amount"] = "10001"
        with self.assertRaisesRegex(WorkpaperError, "box 1 do not add up"):
            run(q)

    def test_closing_only_at_variations_without_agreement(self):
        q = interim_fixture()
        q["segments"][1]["holdings"] = {"A": 60, "B": 40}
        q["segments"][1]["total_units"] = 100
        with self.assertRaisesRegex(WorkpaperError, "only when an interest varies"):
            run(q)

    def test_monthly_convention_needs_month_end_segments_and_agreement(self):
        q = interim_fixture()
        q["closing_agreement"] = {"source_id": "agreement", "agreement_date": "2026-01-15",
                                  "return_due_date": "2026-03-16", "reviewed": True,
                                  "convention": "monthly", "regular_closings": False}
        r = run(q)
        self.assertEqual(r["allocation_method"], "interim closing, monthly convention")
        q2 = copy.deepcopy(q)
        q2["segments"][0]["end"] = "2025-06-20"
        q2["segments"][1]["start"] = "2025-06-21"
        with self.assertRaisesRegex(WorkpaperError, "last day of a month"):
            run(q2)
        q3 = copy.deepcopy(q2)
        q3["closing_agreement"]["convention"] = "semi_monthly"
        with self.assertRaisesRegex(WorkpaperError, "15th or the last day"):
            run(q3)
        q4 = copy.deepcopy(q)
        q4["closing_agreement"]["agreement_date"] = "2026-04-01"
        with self.assertRaisesRegex(WorkpaperError, "dated by the 2025 return due date"):
            run(q4)

    def test_calendar_day_agreement_is_unneeded_and_regular_closings_need_monthly(self):
        q = interim_fixture()
        q["closing_agreement"] = {"source_id": "agreement", "agreement_date": "2026-01-15",
                                  "return_due_date": "2026-03-16", "reviewed": True,
                                  "convention": "calendar_day", "regular_closings": False}
        with self.assertRaisesRegex(WorkpaperError, "needs no agreement"):
            run(q)
        q["closing_agreement"]["regular_closings"] = True
        with self.assertRaisesRegex(WorkpaperError, "monthly or semi-monthly"):
            run(q)

    def test_regular_monthly_closings_allow_unchanged_holdings(self):
        q = interim_fixture()
        q["closing_agreement"] = {"source_id": "agreement", "agreement_date": "2026-01-15",
                                  "return_due_date": "2026-03-16", "reviewed": True,
                                  "convention": "monthly", "regular_closings": True}
        first = q["segments"][0]
        early = segment("2025-01-01", "2025-03-31", {"A": 60, "B": 40}, {"1": 4000})
        late = segment("2025-04-01", "2025-06-30", {"A": 60, "B": 40}, {"1": 6000, "6a": 1000, "6b": 1000})
        assert first["items"]["1"]["amount"] == "10000"
        q["segments"] = [early, late, q["segments"][1]]
        r = run(q)
        self.assertEqual(r["owners"]["A"]["box_candidates"]["1"], "18000.00")
        self.assertEqual(len(r["segments"]), 3)

    def test_single_segment_refused_and_scope_required(self):
        q = interim_fixture()
        q["segments"] = q["segments"][:1]
        with self.assertRaisesRegex(WorkpaperError, "at least two segments"):
            run(q)
        q = interim_fixture()
        del q["scope"]["segment_items_from_closed_books_1_706_4d"]
        with self.assertRaises(WorkpaperError):
            run(q)

    def test_basis_accepts_interim_allocation(self):
        q = basis_fixture("B", interim_fixture())
        r = basis(q, digest(q))
        self.assertTrue(r["component_reconciled"])



class Interim704cTests(unittest.TestCase):
    """Section 704(c) traditional method under the interim closing method (Regs. 1.704-3(b), 1.706-4(c))."""
    def fixture(self, split=None):
        from taxora.partnership_workpapers import INTERIM_704C_SCOPE
        from tests.test_partnership_section704c import prop
        q = interim_fixture()
        q["scope"] = dict.fromkeys(INTERIM_704C_SCOPE, True)
        p = prop(contributor="B")
        p["segment_depreciation"] = split or [
            {"start": "2025-01-01", "book_depreciation": "500", "tax_depreciation": "200"},
            {"start": "2025-07-01", "book_depreciation": "500", "tax_depreciation": "200"}]
        q["section_704c_properties"] = [p]
        return q

    def test_book_shares_follow_each_segments_units(self):
        # Book shares: A 500 x 60% + 500 x 40% = 500, C 500 x 20% = 100 (B contributed). 600 is more than the
        # 400 of tax depreciation, so the ceiling rule gives A 400 x 5/6 = 333.33 and C 66.67.
        r = run(self.fixture())
        self.assertTrue(r["component_reconciled"], r["diagnostics"])
        self.assertEqual(r["section_704c"][0]["tax_depreciation"], {"A": "333.33", "B": "0.00", "C": "66.67"})
        # Box 1: segment books (A 18,000, B 16,000, C 6,000), the property's tax depreciation put back by
        # each segment's units (A 200, B 160, C 40), then the 704(c) shares taken out.
        self.assertEqual([r["owners"][p]["box_candidates"]["1"] for p in "ABC"], ["17866.67", "16160.00", "5973.33"])

    def test_refusals(self):
        bad = (self.fixture([{"start": "2025-01-01", "book_depreciation": "500", "tax_depreciation": "200"}]),
               self.fixture([{"start": "2025-01-01", "book_depreciation": "400", "tax_depreciation": "200"},
                             {"start": "2025-07-01", "book_depreciation": "500", "tax_depreciation": "200"}]),
               self.fixture([{"start": "2025-07-01", "book_depreciation": "500", "tax_depreciation": "200"},
                             {"start": "2025-01-01", "book_depreciation": "500", "tax_depreciation": "200"}]))
        for q in bad:
            with self.assertRaises(WorkpaperError):
                run(q)
        q = self.fixture()
        del q["section_704c_properties"][0]["segment_depreciation"]
        with self.assertRaisesRegex(WorkpaperError, "split by segment"):
            run(q)
        q = self.fixture()
        q["section_704c_properties"][0]["contributor"] = "C"   # C held no interest in the first segment
        with self.assertRaisesRegex(WorkpaperError, "every segment"):
            run(q)
        q = self.fixture()
        q["section_704c_properties"][0].update(sale={"amount_realized": "12000"}, gain_box="9a")
        with self.assertRaisesRegex(WorkpaperError, "sale"):
            run(q)


if __name__ == "__main__":
    unittest.main()
