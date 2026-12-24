import unittest
from datetime import date
from decimal import Decimal

from taxora.practice import (
    BillingLedger, Deadline, DeadlineTracker, DocumentCenter, PracticeCase, PracticeError,
    PracticeManager, SignatureLog, deadline_for,
)


class WorkflowTests(unittest.TestCase):
    def test_case_moves_through_review_to_delivery_and_keeps_history(self):
        case = PracticeCase("client-a", 2025, "1040", preparer="alice", reviewer="bob")
        case.transition("in_progress", actor="alice", at="2026-02-01T10:00:00Z")
        case.transition("in_review", actor="alice", at="2026-02-02T10:00:00Z")
        with self.assertRaises(PracticeError):
            case.transition("delivered", actor="bob")
        case.transition("ready", actor="bob", at="2026-02-03T10:00:00Z")
        case.transition("delivered", actor="bob", at="2026-02-04T10:00:00Z")
        self.assertEqual(case.status, "delivered")
        self.assertEqual(case.label, "Delivered")
        self.assertEqual(case.marker, "[DONE]")
        self.assertEqual([h["to"] for h in case.history if h["action"] == "transition"],
                         ["in_progress", "in_review", "ready", "delivered"])

    def test_ready_needs_assigned_preparer_and_distinct_reviewer(self):
        case = PracticeCase("client-a", 2025, "1040", preparer="alice")
        case.transition("in_progress", actor="alice")
        case.transition("in_review", actor="alice")
        with self.assertRaises(PracticeError):
            case.transition("ready", actor="alice")
        with self.assertRaises(PracticeError):
            case.assign(reviewer="alice", actor="alice")
        case.assign(reviewer="bob", actor="alice")
        case.transition("ready", actor="bob")
        self.assertEqual(case.status, "ready")

    def test_review_can_return_to_preparer_and_new_case_cannot_skip_work(self):
        case = PracticeCase("client-a", 2025, "1065", preparer="alice", reviewer="bob")
        with self.assertRaises(PracticeError):
            case.transition("in_review", actor="alice")
        case.transition("in_progress", actor="alice")
        case.transition("in_review", actor="alice")
        case.transition("in_progress", actor="bob")
        self.assertEqual(case.status, "in_progress")
        self.assertEqual(case.history[-1]["from"], "in_review")

    def test_case_refuses_bad_identity_and_same_preparer_reviewer(self):
        for args in ((("", 2025, "1040"), {}), (("a", 2025, "1040"), {"preparer": "x", "reviewer": "x"}),
                     (("a", 2009, "1040"), {}), (("a", 2025, ""), {})):
            with self.subTest(args=args), self.assertRaises(PracticeError):
                PracticeCase(*args[0], **args[1])


class DeadlineTests(unittest.TestCase):
    def test_1040_and_business_due_dates_come_from_pinned_helpers(self):
        individual = deadline_for("client-a", 2025, "1040")
        self.assertEqual(individual.original_due_date, date(2026, 4, 15))
        self.assertEqual(individual.extended_due_date, date(2026, 10, 15))
        self.assertIn("Form 4868", individual.source)
        partnership = deadline_for("client-a", 2025, "1065")
        # March 15, 2026 is a Sunday, so the next business day is March 16.
        self.assertEqual(partnership.original_due_date, date(2026, 3, 16))
        self.assertEqual(partnership.extended_due_date, date(2026, 9, 15))
        self.assertIn("Form 7004", partnership.source)
        with self.assertRaises(PracticeError):
            deadline_for("client-a", 2025, "709")

    def test_extension_uses_extended_date_and_overdue_skips_closed_or_extended(self):
        tracker = DeadlineTracker()
        base = deadline_for("client-a", 2025, "1040")
        tracker.add(base)
        tracker.add(deadline_for("client-b", 2025, "1040", extension_filed=True))
        self.assertEqual(tracker.get(base.key).effective_due_date, date(2026, 4, 15))
        self.assertEqual(tracker.overdue(date(2026, 4, 16), open_keys=[base.key]),
                         [tracker.get(base.key)])
        tracker.set_extension_filed(base.key, True)
        self.assertEqual(tracker.overdue(date(2026, 4, 16)), [])
        with self.assertRaises(PracticeError):
            tracker.add(base)

    def test_reviewed_explicit_dates_and_validation(self):
        with self.assertRaises(PracticeError):
            deadline_for("client-a", 2025, "1040", original_due_date="2026-04-15",
                         extended_due_date="2026-10-15")
        item = deadline_for("client-a", 2025, "1040", original_due_date="2026-04-15",
                            extended_due_date="2026-10-15", reviewed=True, extension_filed=True)
        self.assertEqual(item.effective_due_date, date(2026, 10, 15))
        self.assertEqual(item.source, "Reviewed explicit due dates")
        with self.assertRaises(PracticeError):
            Deadline("a", 2025, "1040", date(2026, 10, 15), date(2026, 4, 15))
        with self.assertRaises(PracticeError):
            deadline_for("a", 2025, "1040", original_due_date="2026-04-15", reviewed=True)


class DocumentTests(unittest.TestCase):
    def test_document_request_links_and_outstanding_filter(self):
        center = DocumentCenter()
        first = center.add_request("docs-1", "client-a", 2025, "W-2 and 1099-INT")
        center.add_request("docs-2", "client-b", 2025, "K-1")
        self.assertEqual([r.request_id for r in center.outstanding()], ["docs-1", "docs-2"])
        center.link_document("docs-1", "doc-w2")
        self.assertEqual([r.request_id for r in center.outstanding()], ["docs-2"])
        self.assertEqual([r.request_id for r in center.outstanding(client_id="client-a")], [])
        with self.assertRaises(PracticeError):
            center.link_document("docs-1", "doc-w2")
        with self.assertRaises(PracticeError):
            center.get("missing")
        with self.assertRaises(PracticeError):
            center.add_request("docs-1", "client-c", 2025, "Duplicate id")


class BillingTests(unittest.TestCase):
    def test_charges_payments_balance_and_credit(self):
        ledger = BillingLedger()
        ledger.add_charge("inv-1", "client-a", 2025, "Preparation", "1200.00", "2026-02-01", "2026-02-15")
        receipt = ledger.record_payment("inv-1", "500.00", "2026-02-10")
        self.assertEqual(receipt["balance"], "700.00")
        self.assertFalse(receipt["credit"])
        self.assertEqual(ledger.balance("inv-1"), Decimal("700.00"))
        with self.assertRaises(PracticeError):
            ledger.record_payment("inv-1", "700.01", "2026-02-11")
        credit = ledger.record_payment("inv-1", "700.01", "2026-02-11", allow_credit=True)
        self.assertTrue(credit["credit"])
        self.assertEqual(credit["balance"], "-0.01")
        self.assertEqual(ledger.total_outstanding(), Decimal("0.00"))
        self.assertEqual(ledger.total_credits(), Decimal("0.01"))

    def test_ar_aging_buckets_and_refusals(self):
        ledger = BillingLedger()
        ledger.add_charge("current", "a", 2025, "Current", "100.00", "2026-04-01", "2026-04-20")
        ledger.add_charge("d30", "a", 2025, "1-30", "200.00", "2026-03-01", "2026-03-20")
        ledger.add_charge("d60", "a", 2025, "31-60", "300.00", "2026-02-01", "2026-02-20")
        ledger.add_charge("d90", "a", 2025, "61-90", "400.00", "2026-01-01", "2026-01-20")
        ledger.add_charge("old", "a", 2025, "90+", "500.00", "2025-01-01", "2025-01-20")
        ledger.add_charge("paid", "a", 2025, "Paid", "999.00", "2025-01-01", "2025-01-20")
        ledger.record_payment("paid", "999.00", "2025-02-01")
        aging = ledger.aging("2026-04-10")
        self.assertEqual(aging, {"current": Decimal("100.00"), "1-30": Decimal("200.00"),
                                 "31-60": Decimal("300.00"), "61-90": Decimal("400.00"),
                                 "over_90": Decimal("500.00")})
        for kwargs in (dict(amount_value="-1.00"), dict(amount_value="0"),
                       dict(due_on="2026-01-01", issued_on="2026-02-01")):
            values = dict(invoice_id="bad", client_id="a", tax_year=2025, description="Bad",
                          amount_value="100.00", issued_on="2026-01-01", due_on="2026-01-15")
            values.update(kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises(PracticeError):
                ledger.add_charge(**values)

    def test_billing_refuses_duplicate_and_unknown_invoice(self):
        ledger = BillingLedger()
        ledger.add_charge("inv-1", "a", 2025, "Preparation", "100.00", "2026-01-01", "2026-01-15")
        with self.assertRaises(PracticeError):
            ledger.add_charge("inv-1", "a", 2025, "Again", "100.00", "2026-01-01", "2026-01-15")
        with self.assertRaises(PracticeError):
            ledger.record_payment("missing", "10.00", "2026-01-02")
        with self.assertRaises(PracticeError):
            ledger.record_payment("inv-1", "0", "2026-01-02")


class SignatureTests(unittest.TestCase):
    def test_client_signature_evidence_and_taxora_is_refused(self):
        log = SignatureLog()
        record = log.record("doc-1", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01",
                            method="e_signature", evidence_sha256="a" * 64)
        self.assertEqual(log.get("doc-1").signer_name, "Pat Client")
        self.assertEqual(record.signer_role, "client")
        with self.assertRaises(PracticeError):
            log.record("doc-2", "client-a", 2025, signer_name="Taxora", signed_on="2026-04-01",
                       method="e_signature")
        with self.assertRaises(PracticeError):
            log.record("doc-3", "client-a", 2025, signer_name="Pat Client", signer_role="preparer",
                       signed_on="2026-04-01", method="e_signature")
        with self.assertRaises(PracticeError):
            log.record("doc-4", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01",
                       method="wet_ink", evidence_sha256="not-a-hash")
        with self.assertRaises(PracticeError):
            log.record("doc-1", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-02",
                       method="wet_ink")


class ManagerAndViewModelTests(unittest.TestCase):
    def build_desk(self):
        desk = PracticeManager()
        desk.add_case("client-a", 2025, "1040", preparer="alice", reviewer="bob")
        desk.add_case("client-b", 2025, "1065", preparer="carol", reviewer="dave")
        desk.add_case("client-c", 2025, "1120-S", preparer="alice", reviewer="bob")
        desk.transition("client-a", 2025, "1040", "in_progress", actor="alice")
        desk.transition("client-b", 2025, "1065", "in_progress", actor="carol")
        desk.transition("client-b", 2025, "1065", "in_review", actor="carol")
        desk.transition("client-b", 2025, "1065", "ready", actor="dave")
        desk.transition("client-b", 2025, "1065", "delivered", actor="dave")
        desk.deadlines.set_extension_filed(("client-c", 2025, "1120-S"), True)
        desk.documents.add_request("docs-1", "client-a", 2025, "W-2")
        desk.documents.add_request("docs-2", "client-c", 2025, "Fixed assets")
        desk.documents.link_document("docs-2", "doc-assets")
        desk.billing.add_charge("inv-1", "client-a", 2025, "Preparation", "800.00", "2026-04-01", "2026-04-15")
        desk.billing.record_payment("inv-1", "300.00", "2026-04-05")
        desk.signatures.record("doc-1", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01",
                               method="e_signature")
        return desk

    def test_summary_counts_overdue_docs_and_ar(self):
        desk = self.build_desk()
        summary = desk.summary("2026-04-16")
        self.assertEqual(summary["case_counts"],
                         {"not_started": 1, "in_progress": 1, "in_review": 0, "ready": 0, "delivered": 1})
        self.assertEqual(summary["total_cases"], 3)
        # client-a's 1040 is overdue; delivered client-b is not counted; client-c is extended to Oct 15.
        self.assertEqual([r["client_id"] for r in summary["overdue_deadlines"]], ["client-a"])
        self.assertEqual(summary["overdue_deadlines"][0]["days_overdue"], 1)
        self.assertEqual(summary["outstanding_documents"], 1)
        self.assertEqual(summary["outstanding_document_ids"], ["docs-1"])
        self.assertEqual(summary["billing"]["outstanding"], "500.00")
        self.assertEqual(summary["billing"]["aging"]["current"], "0.00")
        self.assertEqual(summary["billing"]["aging"]["1-30"], "500.00")
        self.assertEqual(summary["signature_count"], 1)

    def test_manager_duplicate_case_and_bad_transition_refused(self):
        desk = self.build_desk()
        with self.assertRaises(PracticeError):
            desk.add_case("client-a", 2025, "1040")
        with self.assertRaises(PracticeError):
            desk.transition("client-a", 2025, "1040", "delivered", actor="bob")
        with self.assertRaises(PracticeError):
            desk.get_case("missing", 2025, "1040")

    def test_view_model_is_dense_text_status_and_keyboard_friendly(self):
        desk = self.build_desk()
        view = desk.view_model("2026-04-16", selected="client-a|2025|1040")
        self.assertEqual(view["density"], "dense")
        self.assertEqual(view["notice"], "Synthetic development data only.")
        self.assertEqual(view["shortcuts"][0]["keys"], "F6")
        self.assertEqual(view["selected"], "client-a|2025|1040")
        statuses = {row["id"]: row["status_text"] for row in view["rows"]}
        self.assertEqual(statuses["client-a|2025|1040"], "[WIP] In progress")
        self.assertEqual(statuses["client-b|2025|1065"], "[DONE] Delivered")
        self.assertEqual(statuses["client-c|2025|1120-S"], "[NEW] Not started")
        row_a = next(row for row in view["rows"] if row["id"] == "client-a|2025|1040")
        self.assertEqual(row_a["due_text"], "Overdue by 1 day(s)")
        self.assertEqual(row_a["outstanding_documents"], 1)
        self.assertEqual(row_a["balance"], "500.00")
        self.assertEqual(row_a["preparer"], "alice")
        self.assertEqual(view["status_legend"][0]["text"], "[NEW] Not started")
        self.assertEqual(view["initial_focus"], "grid")
        self.assertTrue(all("label" in column for column in view["columns"]))

    def test_empty_desk_view_and_bad_as_of(self):
        desk = PracticeManager()
        view = desk.view_model("2026-01-01")
        self.assertEqual(view["rows"], [])
        self.assertEqual(view["initial_focus"], "empty")
        self.assertIsNone(view["selected"])
        with self.assertRaises(PracticeError):
            desk.summary("not-a-date")


if __name__ == "__main__":
    unittest.main()
