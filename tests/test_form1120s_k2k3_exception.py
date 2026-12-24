"""Schedules K-2 and K-3 (Form 1120-S) 2025 filing exceptions (taxora/form1120s_k2k3_exception.py).

Source: S Corporation Instructions for Schedules K-2 and K-3 (Form 1120-S) (2025), pages 1-3.
Examples 1-3 are the instructions' own: SC gets a Form 1099 from a RIC showing $100 of creditable
foreign taxes on passive category income; the married couple are notified with their K-1s.
Example 2: A asks on February 1, 2026 and SC files on August 31, 2026 (1-month date July 31,
2026), so the exception fails. Example 3: A asks on August 20, 2026, after the 1-month date, so
the exception holds and A gets Schedule K-3 by September 20, 2026.
"""
import copy
import unittest

from taxora.form1120s_k2k3_exception import compute
from taxora.form1120s_return import build
from taxora.individual_payroll import WorkpaperError

from test_form1120s_return import ats5

RIC = {"none": False, "passive_category_only": True, "creditable_foreign_taxes": "100", "on_payee_statement": True}
NONE = {"none": True, "passive_category_only": None, "creditable_foreign_taxes": None, "on_payee_statement": None}


def q(requests=(), filing="2026-08-31", foreign=RIC, notified=None):
    return {"foreign_activity": dict(foreign), "notified": notified or {"H": True, "W": True, "A": True},
            "filing_date": filing, "k3_requests": [{"shareholder": s, "date": d} for s, d in requests]}


def run(*args, question_11=False, **kw):
    return compute(q(*args, **kw), shareholders=["A", "H", "W"], question_11=question_11)


class InstructionsExamples(unittest.TestCase):
    def test_example_1_met(self):
        r = run()
        self.assertTrue(r["domestic_exception"])
        self.assertFalse(r["file_k2_k3"])
        self.assertEqual(r["k3_due_after_request"], [])

    def test_example_2_request_by_the_1_month_date(self):
        r = run([("A", "2026-02-01")])
        self.assertEqual(r["one_month_date"], "2026-07-31")
        self.assertTrue(r["file_k2_k3"])
        self.assertEqual(r["k3_with_return"], ["A"])
        self.assertIn("Criterion 3", r["failures"][0])

    def test_example_3_request_after_the_1_month_date(self):
        r = run([("A", "2026-08-20")])
        self.assertFalse(r["file_k2_k3"])
        self.assertEqual(r["k3_due_after_request"], [{"shareholder": "A", "request_date": "2026-08-20",
                                                      "due": "2026-09-20"}])

    def test_latest_1_month_date_for_an_extended_return(self):
        # September 15, 2026 less 1 month is Saturday August 15, moved to Monday August 17.
        r = run(filing="2026-09-15")
        self.assertEqual(r["one_month_date"], "2026-08-17")
        self.assertIn("weekend", r["review"][0])


class Criteria(unittest.TestCase):
    def test_foreign_taxes_over_300(self):
        r = run(foreign=dict(RIC, creditable_foreign_taxes="300.01"))
        self.assertTrue(r["file_k2_k3"])
        self.assertIn("more than $300", r["failures"][0])
        self.assertFalse(run(foreign=dict(RIC, creditable_foreign_taxes="300"))["file_k2_k3"])

    def test_not_passive_or_not_on_a_payee_statement(self):
        self.assertTrue(run(foreign=dict(RIC, passive_category_only=False))["file_k2_k3"])
        self.assertTrue(run(foreign=dict(RIC, on_payee_statement=False))["file_k2_k3"])

    def test_unnotified_shareholder(self):
        r = run(notified={"H": True, "W": True, "A": False})
        self.assertTrue(r["file_k2_k3"])
        self.assertIn("Criterion 2", r["failures"][0])

    def test_small_corporation_exception_despite_foreign_activity(self):
        r = run(foreign=dict(RIC, creditable_foreign_taxes="5000"), question_11=True)
        self.assertEqual((r["domestic_exception"], r["small_corporation_exception"], r["file_k2_k3"]),
                         (False, True, False))
        r = run([("A", "2026-02-01")], foreign=dict(RIC, creditable_foreign_taxes="5000"), question_11=True)
        self.assertTrue(r["file_k2_k3"])

    def test_refusals(self):
        with self.assertRaisesRegex(WorkpaperError, "leave the other foreign activity answers null"):
            run(foreign=dict(NONE, creditable_foreign_taxes="0"))
        with self.assertRaisesRegex(WorkpaperError, "every shareholder"):
            run(notified={"H": True})
        with self.assertRaisesRegex(WorkpaperError, "listed shareholder"):
            run([("Z", "2026-02-01")])


class InTheReturn(unittest.TestCase):
    def test_ats5_needs_no_k2_k3(self):
        r = build(ats5())
        self.assertFalse(r["k2k3"]["file_k2_k3"])
        self.assertFalse(any("K-2" in item for item in r["open_items"]))

    def test_required_is_open_and_missing_is_open(self):
        x = copy.deepcopy(ats5())
        x["k2k3"]["k3_requests"] = [{"shareholder": "SH1", "date": "2026-01-15"}]
        r = build(x)
        self.assertTrue(any(item.startswith("Schedules K-2 and K-3 must be filed") for item in r["open_items"]))
        del x["k2k3"]
        self.assertIn("Schedules K-2 and K-3: the filing exceptions aren't checked (k2k3).", build(x)["open_items"])


class TaxYear2024(unittest.TestCase):
    # i1120s23--2024.pdf: same criteria; no small S corporation exception; a late request gets
    # Schedule K-3 by the later of the filing date and 1 month after the request (Example 3).
    def run24(self, *args, question_11=False, **kw):
        return compute(q(*args, **kw), shareholders=["A", "H", "W"], question_11=question_11, tax_year=2024)

    def test_example_3(self):
        r = self.run24([("A", "2025-08-20")], filing="2025-09-15")
        self.assertTrue(r["domestic_exception"])
        self.assertEqual(r["k3_due_after_request"][0]["due"], "2025-09-20")
        self.assertTrue(any("2025 Schedules K-2 and K-3" in n for n in r["review"]))
        r = self.run24([("A", "2025-10-20")], filing="2025-10-15")   # asked after filing: 1 month after asking
        self.assertEqual(r["k3_due_after_request"][0]["due"], "2025-11-20")

    def test_no_small_corporation_exception(self):
        big_tax = dict(RIC, creditable_foreign_taxes="900")
        self.assertTrue(run(foreign=big_tax, question_11=True)["small_corporation_exception"])
        r = self.run24(foreign=big_tax, question_11=True, filing="2025-03-17")
        self.assertFalse(r["small_corporation_exception"])
        self.assertTrue(r["file_k2_k3"])
        with self.assertRaises(WorkpaperError):
            compute(q(), shareholders=["A", "H", "W"], question_11=False, tax_year=2023)


if __name__ == "__main__":
    unittest.main()
