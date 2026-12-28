"""Practice desk gaps: signature required-vs-missing reports, billing adjustments, all due-date forms."""
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from taxora.practice import PracticeError, PracticeManager, SignatureLog, deadline_for
from taxora.practice_store import PracticeStore
from taxora.return_due_dates import FOURTH_MONTH, THIRD_MONTH, due_dates


class SignatureReportTests(unittest.TestCase):
    def setUp(self):
        self.desk = PracticeManager()
        self.desk.add_case("client-a", 2025, "1040", preparer="alice", reviewer="bob")
        self.desk.add_case("client-a", 2025, "1065", preparer="alice", reviewer="bob")
        self.log = self.desk.signatures
        self.log.record("doc-1", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01",
                        method="e_signature", evidence_sha256="a" * 64)
        self.log.record("doc-2", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-02",
                        method="wet_ink")
        self.log.record("doc-other-year", "client-a", 2024, signer_name="Pat Client",
                        signed_on="2025-04-01", method="e_signature")
        self.log.record("doc-other-client", "client-b", 2025, signer_name="Other Client",
                        signed_on="2026-04-01", method="e_signature")

    def test_required_vs_missing_uses_only_matching_client_and_year_evidence(self):
        report = self.desk.signature_report(
            "client-a", 2025, "1040",
            ["doc-2", "doc-1", "doc-other-year", "doc-other-client", "doc-missing"])
        self.assertEqual(report["schema"], "taxora/practice-signatures/1")
        self.assertEqual(report["client_id"], "client-a")
        self.assertEqual(report["tax_year"], 2025)
        self.assertEqual(report["form"], "1040")
        self.assertEqual(report["required"],
                         ["doc-2", "doc-1", "doc-other-year", "doc-other-client", "doc-missing"])
        self.assertEqual([row["document_id"] for row in report["present"]], ["doc-2", "doc-1"])
        self.assertEqual(report["missing"], ["doc-other-year", "doc-other-client", "doc-missing"])
        self.assertFalse(report["complete"])
        first = report["present"][0]
        self.assertEqual(first["signer_name"], "Pat Client")
        self.assertEqual(first["signed_on"], "2026-04-02")
        self.assertEqual(first["method"], "wet_ink")
        self.assertIsNone(first["evidence_sha256"])
        second = report["present"][1]
        self.assertEqual(second["evidence_sha256"], "a" * 64)

    def test_complete_when_every_required_document_has_matching_evidence(self):
        report = self.desk.signature_report("client-a", 2025, "1065", ["doc-1"])
        self.assertTrue(report["complete"])
        self.assertEqual(report["missing"], [])
        self.assertEqual([row["document_id"] for row in report["present"]], ["doc-1"])
        empty = self.desk.signature_report("client-a", 2025, "1065", [])
        self.assertTrue(empty["complete"])
        self.assertEqual(empty["required"], [])
        self.assertEqual(empty["present"], [])

    def test_bad_case_or_required_list_is_refused(self):
        with self.assertRaises(PracticeError):
            self.desk.signature_report("missing", 2025, "1040", ["doc-1"])
        with self.assertRaises(PracticeError):
            self.desk.signature_report("client-a", 2025, "1120-S", ["doc-1"])
        for bad in ("doc-1", None, 5):
            with self.subTest(bad=bad), self.assertRaises(PracticeError):
                self.desk.signature_report("client-a", 2025, "1040", bad)
        with self.assertRaises(PracticeError):
            self.desk.signature_report("client-a", 2025, "1040", ["doc-1", "doc-1"])
        with self.assertRaises(PracticeError):
            self.desk.signature_report("client-a", 2025, "1040", [" "])

    def test_signature_log_filters_by_client_year_and_sorts(self):
        log = SignatureLog()
        log.record("b", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01", method="e_signature")
        log.record("a", "client-a", 2025, signer_name="Pat Client", signed_on="2026-04-01", method="e_signature")
        log.record("c", "client-b", 2025, signer_name="Other Client", signed_on="2026-04-01", method="e_signature")
        log.record("d", "client-a", 2024, signer_name="Pat Client", signed_on="2025-04-01", method="e_signature")
        self.assertEqual([r.document_id for r in log.for_client_year("client-a", 2025)], ["a", "b"])
        self.assertEqual(log.for_client_year("client-c", 2025), [])


class BillingAdjustmentTests(unittest.TestCase):
    def setUp(self):
        self.ledger = PracticeManager().billing
        self.ledger.add_charge("inv-1", "client-a", 2025, "Preparation", "100.00", "2026-02-01", "2026-02-15")

    def test_tax_discount_payment_and_write_off_reconcile_in_exact_cents(self):
        taxed = self.ledger.add_tax("inv-1", "8.25")
        self.assertEqual(taxed["tax"], "8.25")
        self.assertEqual(taxed["amount"], "108.25")
        self.assertEqual(taxed["balance"], "108.25")
        discounted = self.ledger.apply_discount("inv-1", "8.25")
        self.assertEqual(discounted["discount"], "8.25")
        self.assertEqual(discounted["amount"], "100.00")
        self.assertEqual(discounted["balance"], "100.00")
        paid = self.ledger.record_payment("inv-1", "25.00", "2026-02-05")
        self.assertEqual(paid["balance"], "75.00")
        written = self.ledger.write_off("inv-1", "75.00")
        self.assertEqual(written["write_off"], "75.00")
        self.assertEqual(written["balance"], "0.00")
        self.assertEqual(written["amount"], "25.00")
        self.assertEqual(self.ledger.balance("inv-1"), Decimal("0.00"))
        self.assertEqual(self.ledger.total_outstanding(), Decimal("0.00"))
        self.assertEqual(self.ledger.total_credits(), Decimal("0.00"))

    def test_tax_after_partial_payment_raises_balance(self):
        self.ledger.record_payment("inv-1", "40.00", "2026-02-05")
        taxed = self.ledger.add_tax("inv-1", "6.00")
        self.assertEqual(taxed["balance"], "66.00")
        self.assertEqual(self.ledger.balance("inv-1"), Decimal("66.00"))

    def test_adjustments_refuse_overpaying_balance_bad_amounts_and_unknown_invoice(self):
        for method, label in (("apply_discount", "Discount"), ("write_off", "Write-off")):
            with self.subTest(method=method), self.assertRaisesRegex(PracticeError, "more than the unpaid balance"):
                getattr(self.ledger, method)("inv-1", "100.01")
            for bad in ("0", "-1.00", "1.001", "abc"):
                with self.subTest(method=method, bad=bad), self.assertRaises(PracticeError):
                    getattr(self.ledger, method)("inv-1", bad)
            with self.assertRaises(PracticeError):
                getattr(self.ledger, method)("missing", "1.00")
        for bad in ("0", "-1.00", "1.001", "abc"):
            with self.subTest(method="add_tax", bad=bad), self.assertRaises(PracticeError):
                self.ledger.add_tax("inv-1", bad)
        with self.assertRaises(PracticeError):
            self.ledger.add_tax("missing", "1.00")

    def test_adjustments_refused_when_invoice_is_already_in_credit(self):
        self.ledger.record_payment("inv-1", "110.00", "2026-02-05", allow_credit=True)
        self.assertEqual(self.ledger.balance("inv-1"), Decimal("-10.00"))
        with self.assertRaises(PracticeError):
            self.ledger.apply_discount("inv-1", "1.00")
        with self.assertRaises(PracticeError):
            self.ledger.write_off("inv-1", "1.00")

    def test_billing_adjustments_survive_practice_store_round_trip(self):
        with tempfile.TemporaryDirectory(prefix="taxora-practice-gaps-") as tmp:
            path = Path(tmp) / "desk.taxora-practice"
            desk = PracticeManager()
            desk.add_case("client-a", 2025, "1040", preparer="alice", reviewer="bob")
            desk.billing.add_charge("inv-1", "client-a", 2025, "Preparation", "200.00",
                                    "2026-02-01", "2026-02-15")
            desk.billing.add_tax("inv-1", "16.00")
            desk.billing.apply_discount("inv-1", "16.00")
            desk.billing.record_payment("inv-1", "50.00", "2026-02-10")
            desk.billing.write_off("inv-1", "25.00")
            with PracticeStore.create(path) as store:
                self.assertEqual(store.save(desk, actor="Olivia Owner"), 1)
                loaded = store.load()
                self.assertEqual(loaded.billing.balance("inv-1"), Decimal("125.00"))
                self.assertEqual(loaded.billing.charges()[0]["amount"], Decimal("175.00"))
                self.assertEqual(loaded.billing.total_outstanding(), Decimal("125.00"))


class DueDateFormTests(unittest.TestCase):
    def test_every_form_supported_by_return_due_dates_is_accepted(self):
        for form in THIRD_MONTH + FOURTH_MONTH:
            with self.subTest(form=form):
                item = deadline_for("client-a", 2025, form)
                expected = due_dates(form, date(2025, 12, 31), date(2025, 1, 1))
                self.assertEqual(item.original_due_date.isoformat(), expected["original_due_date"])
                self.assertEqual(item.extended_due_date.isoformat(), expected["extended_due_date"])
                self.assertEqual(item.source, expected["source"])
                self.assertIn("Form 7004", item.source)

    def test_fiduciary_and_withholding_forms_have_expected_calendar_dates(self):
        trust = deadline_for("client-a", 2025, "1041")
        self.assertEqual(trust.original_due_date, date(2026, 4, 15))
        self.assertEqual(trust.extended_due_date, date(2026, 9, 30))
        withholding = deadline_for("client-a", 2025, "8804")
        self.assertEqual(withholding.original_due_date, date(2026, 3, 16))
        self.assertEqual(withholding.extended_due_date, date(2026, 9, 15))
        corporation = deadline_for("client-a", 2025, "1120")
        self.assertEqual(corporation.original_due_date, date(2026, 4, 15))
        self.assertEqual(corporation.extended_due_date, date(2026, 10, 15))
        association = deadline_for("client-a", 2025, "1120-H")
        self.assertEqual(association.original_due_date, date(2026, 4, 15))
        self.assertEqual(association.extended_due_date, date(2026, 10, 15))

    def test_fiscal_year_and_1120s_alias_match_the_shared_helper(self):
        item = deadline_for("client-a", 2025, "1120s", year_end="2025-06-30",
                            tax_year_begins="2024-07-01")
        expected = due_dates("1120-S", date(2025, 6, 30), date(2024, 7, 1))
        self.assertEqual(item.form, "1120-S")
        self.assertEqual(item.original_due_date.isoformat(), expected["original_due_date"])
        self.assertEqual(item.extended_due_date.isoformat(), expected["extended_due_date"])

    def test_forms_without_a_pinned_helper_are_refused_not_guessed(self):
        for form in ("709", "990", "990-T", "1040-NR", "1120-POL", "1041-N", "1065-X", "8805"):
            with self.subTest(form=form), self.assertRaises(PracticeError):
                deadline_for("client-a", 2025, form)


if __name__ == "__main__":
    unittest.main()
