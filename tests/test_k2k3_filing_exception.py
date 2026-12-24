"""Schedules K-2 and K-3 domestic filing exception (synthetic facts)."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.k2k3_filing_exception import domestic_filing_exception, one_month_date


def partner(pid, kind="us_citizen", facts=None, notified="2026-03-01", furnished="2026-03-01"):
    return {"partner_id": pid, "kind": kind, "facts": facts or {}, "k1_furnished_date": furnished,
            "notified_date": notified, "source_id": "k1-" + pid, "reviewed": True}


def base(**over):
    q = {"tax_year": 2025, "domestic_partnership": True, "qdd_partnership": False,
         "foreign_activity": {"none": True, "passive_category_only": None,
                              "creditable_foreign_taxes": None, "on_payee_statement": None},
         "partners": [partner("A"), partner("B", "s_corporation")],
         "form1065_filing_date": "2026-03-16", "k3_requests": [],
         "source_id": "dfe-review", "reviewed": True}
    q.update(over)
    return q


class DomesticFilingExceptionTests(unittest.TestCase):
    def test_met_with_no_foreign_activity(self):
        r = domestic_filing_exception(base())
        self.assertTrue(r["exception_met"], r["failures"])
        self.assertEqual(r["one_month_date"], "2026-02-16")
        self.assertIn("need not be filed", r["requirement"])

    def test_instructions_example_one_month_date(self):
        # The instructions give August 17, 2026 for an extended return filed September 15, 2026.
        raw, moved = one_month_date(__import__("datetime").date(2026, 9, 15))
        self.assertEqual((raw.isoformat(), moved.isoformat()), ("2026-08-15", "2026-08-17"))
        r = domestic_filing_exception(base(form1065_filing_date="2026-09-15"))
        self.assertEqual(r["one_month_date"], "2026-08-17")
        self.assertIn("weekend", r["review"][0])

    def test_limited_passive_foreign_activity(self):
        fa = {"none": False, "passive_category_only": True, "creditable_foreign_taxes": "300.00",
              "on_payee_statement": True}
        self.assertTrue(domestic_filing_exception(base(foreign_activity=fa))["exception_met"])
        fa = dict(fa, creditable_foreign_taxes="300.01")
        r = domestic_filing_exception(base(foreign_activity=fa))
        self.assertFalse(r["exception_met"])
        self.assertIn("more than $300", r["failures"][0])

    def test_partner_kinds(self):
        ok = [partner("A", "domestic_grantor_trust", {"grantors_us_individuals_only": True,
                                                       "beneficiaries_us_individuals_only": True}),
              partner("B", "single_member_llc_disregarded", {"sole_member_kind": "s_corporation"}),
              partner("C", "domestic_partnership", {"direct_partner_kinds": ["us_citizen", "domestic_nongrantor_trust"]})]
        self.assertTrue(domestic_filing_exception(base(partners=ok))["exception_met"])
        bad = [partner("A", "c_corporation"),
               partner("B", "single_member_llc_disregarded", {"sole_member_kind": "domestic_partnership"}),
               partner("C", "domestic_partnership", {"direct_partner_kinds": ["domestic_partnership"]}),
               partner("D", "domestic_decedent_estate", {"beneficiaries_us_individuals_only": False})]
        r = domestic_filing_exception(base(partners=bad))
        self.assertEqual(sum(f.startswith("Criterion 2") for f in r["failures"]), 4)
        with self.assertRaisesRegex(WorkpaperError, "needs exactly"):
            domestic_filing_exception(base(partners=[partner("A", "domestic_grantor_trust")]))

    def test_notification_must_come_by_k1(self):
        r = domestic_filing_exception(base(partners=[partner("A", notified="2026-03-02"), partner("B", notified=None)]))
        self.assertEqual(sum(f.startswith("Criterion 3") for f in r["failures"]), 2)

    def test_requests_before_and_after_the_one_month_date(self):
        req = lambda pid, d: {"partner_id": pid, "request_date": d, "source_id": "req-" + pid, "reviewed": True}
        r = domestic_filing_exception(base(k3_requests=[req("A", "2026-02-16")]))
        self.assertFalse(r["exception_met"])
        self.assertIn("Criterion 4", r["failures"][0])
        r = domestic_filing_exception(base(k3_requests=[req("A", "2026-02-17"), req("B", "2026-01-31")]))
        self.assertFalse(r["exception_met"])
        r = domestic_filing_exception(base(k3_requests=[req("A", "2026-03-31")]))
        self.assertTrue(r["exception_met"])
        self.assertEqual(r["schedule_k3_due"], [{"partner_id": "A", "request_date": "2026-03-31",
                                                 "schedule_k3_due": "2026-04-30"}])
        with self.assertRaisesRegex(WorkpaperError, "listed partner"):
            domestic_filing_exception(base(k3_requests=[req("Z", "2026-03-31")]))

    def test_entity_level_refusals(self):
        self.assertFalse(domestic_filing_exception(base(qdd_partnership=True))["exception_met"])
        self.assertFalse(domestic_filing_exception(base(domestic_partnership=False))["exception_met"])
        with self.assertRaisesRegex(WorkpaperError, "Only the 2024 and 2025"):
            domestic_filing_exception(base(tax_year=2023))

    def test_2024_rules(self):
        # i1065s23 (2024): an S corporation partner needs a sole shareholder, a partnership partner isn't
        # allowed, and a late request gets Schedule K-3 by the later of the filing date and 1 month after it.
        with self.assertRaises(WorkpaperError):      # 2024 s_corporation needs the sole_shareholder fact
            domestic_filing_exception(base(tax_year=2024, form1065_filing_date="2025-03-17"))
        q = base(tax_year=2024, form1065_filing_date="2025-09-15",
                 partners=[partner("A", furnished="2025-03-01", notified="2025-03-01"),
                           partner("B", "s_corporation", {"sole_shareholder": True}, "2025-03-01", "2025-03-01")],
                 k3_requests=[{"partner_id": "A", "request_date": "2025-08-20", "source_id": "r", "reviewed": True}])
        r = domestic_filing_exception(q)
        self.assertTrue(r["exception_met"])
        self.assertEqual(r["schedule_k3_due"][0]["schedule_k3_due"], "2025-09-20")
        q["partners"][1]["facts"] = {"sole_shareholder": False}
        self.assertFalse(domestic_filing_exception(q)["exception_met"])
        q["partners"][1] = partner("B", "domestic_partnership", {"direct_partner_kinds": ["us_citizen"]},
                                   "2025-03-01", "2025-03-01")
        self.assertFalse(domestic_filing_exception(q)["exception_met"])
        r2 = domestic_filing_exception(dict(q, partners=q["partners"][:1], form1065_filing_date="2025-10-15",
                                            k3_requests=[{"partner_id": "A", "request_date": "2025-09-20",
                                                          "source_id": "r", "reviewed": True}]))
        self.assertEqual(r2["schedule_k3_due"][0]["schedule_k3_due"], "2025-10-20")



class Form1116ExemptionTests(unittest.TestCase):
    def notice(self, pid, d):
        return {"partner_id": pid, "notice_date": d, "source_id": "n-" + pid, "reviewed": True}

    def test_all_partners_exempt(self):
        from taxora.k2k3_filing_exception import form1116_exemption_exception as f
        r = f(["A", "B"], [self.notice("A", "2026-01-10"), self.notice("B", "2026-02-16")], "2026-03-16")
        self.assertTrue(r["exception_met_for_all"])
        self.assertFalse(r["k2_k3_required"])

    def test_partial_and_late_notices(self):
        from taxora.k2k3_filing_exception import form1116_exemption_exception as f
        r = f(["A", "B", "C"], [self.notice("A", "2026-01-10"), self.notice("B", "2026-02-17")], "2026-03-16")
        self.assertEqual(r["exempt_partners"], ["A"])
        self.assertEqual(r["schedule_k3_partners"], ["B", "C"])
        self.assertTrue(r["k2_k3_required"])
        self.assertIn("after the 1-month date", r["review"][0])
        with self.assertRaisesRegex(WorkpaperError, "listed partner"):
            f(["A"], [self.notice("Z", "2026-01-10")], "2026-03-16")
        with self.assertRaisesRegex(WorkpaperError, "once"):
            f(["A", "A"], [], "2026-03-16")


if __name__ == "__main__":
    unittest.main()
