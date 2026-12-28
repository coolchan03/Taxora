"""Audit BUG-016/BUG-020: saved revision restore and prior-year opening record in the workspace."""
import tempfile
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.workspace import Workspace


def prior_package(client_id="7", tax_year=2024):
    return {
        "schema": "taxora/prior-year-return/1",
        "client_id": client_id,
        "tax_year": tax_year,
        "source": {"return_id": "return-0001", "revision_id": "rev-0001",
                   "source_kind": "taxora-draft", "prepared_by": "synthetic"},
        "carryforwards": [{"kind": "capital_loss", "jurisdiction": "US", "origin_year": 2023,
                           "key": "", "amount": "1500.00"}],
        "dependents": [{"name": "Synthetic Child"}],
        "owners": [],
        "prior_year_amounts": {"1040": {"11": "50000.00"}},
    }


class RevisionRestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.addCleanup(self.ws.close)
        self.path = self.ws.create_client(number="7", code="T", name="Test", entity="1040")
        self.ws.open_client(self.path)

    def test_restore_older_revision_adds_a_new_revision_and_keeps_history(self):
        self.ws.set_value("1040", "1040:p1:1a", "100")
        first = self.ws.save()
        self.ws.set_value("1040", "1040:p1:1a", "200")
        self.ws.save()
        rows = self.ws.revisions()
        self.assertEqual([r["revision"] for r in rows], [first, first + 1])
        done = self.ws.restore_revision(first)
        self.assertEqual((done["restored_from"], done["revision"]), (first, first + 2))
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "100"})
        self.assertEqual([r["revision"] for r in self.ws.revisions()], [first, first + 1, first + 2])
        self.assertEqual(self.ws.revisions()[-1]["action"], "restore_revision")
        self.assertEqual(self.ws.audit()[-1]["action"], "restore_revision")
        self.ws.close()
        self.ws.open_client(self.path)
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "100"})
        self.assertEqual(self.ws._revision, first + 2)

    def test_restore_refuses_unsaved_changes_and_unknown_revision(self):
        self.ws.set_value("1040", "1040:p1:1a", "100")
        first = self.ws.save()
        self.ws.set_value("1040", "1040:p1:1a", "300")
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.restore_revision(first)
        self.assertIn("unsaved changes", str(caught.exception))
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "300"})
        self.ws.save()
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.restore_revision(99)
        self.assertIn("History", str(caught.exception))
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "300"})


class PriorYearOpeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.addCleanup(self.ws.close)
        self.path = self.ws.create_client(number="7", code="T", name="Test", entity="1040")
        self.ws.open_client(self.path)

    def test_opening_record_is_validated_kept_unposted_and_survives_reopen(self):
        made = self.ws.import_prior_year(prior_package())
        self.assertEqual((made["schema"], made["prior_tax_year"], made["tax_year"]),
                         ("taxora/prior-year-opening/1", 2024, 2025))
        self.assertEqual((made["review_required"], made["posted"]), (True, False))
        self.assertEqual(len(made["source"]["input_digest"]), 64)
        self.assertEqual(self.ws.values("1040"), {})
        self.assertEqual(self.ws.audit()[-1]["action"], "prior_year_rollover")
        self.ws.close()
        self.ws.open_client(self.path)
        kept = self.ws.prior_year_opening()
        self.assertEqual(kept["carryforwards"][0]["amount"], "1500.00")
        self.assertEqual(kept["dependents"], [{"name": "Synthetic Child"}])

    def test_replacing_needs_explicit_approval_and_other_client_or_year_is_refused(self):
        self.ws.import_prior_year(prior_package())
        other = prior_package()
        other["carryforwards"][0]["amount"] = "200.00"
        with self.assertRaises(DiagnosticError) as caught:
            self.ws.import_prior_year(other)
        self.assertIn("Confirm replace", str(caught.exception))
        self.assertEqual(self.ws.prior_year_opening()["carryforwards"][0]["amount"], "1500.00")
        self.assertEqual(self.ws.import_prior_year(other, replace=True)["carryforwards"][0]["amount"], "200.00")
        with self.assertRaises(DiagnosticError):
            self.ws.import_prior_year(prior_package(client_id="other-client"), replace=True)
        with self.assertRaises(DiagnosticError):
            self.ws.import_prior_year(prior_package(tax_year=2023), replace=True)
        self.assertEqual(self.ws.prior_year_opening()["carryforwards"][0]["amount"], "200.00")


if __name__ == "__main__":
    unittest.main()
