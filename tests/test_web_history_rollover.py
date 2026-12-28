"""Audit BUG-016/BUG-020: web endpoints for saved revisions and the prior-year opening record."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "web" / "api"))
import taxora_web  # noqa: E402,F401  (registers @method on import)
import web_clients  # noqa: E402
import web_parity  # noqa: E402,F401  (registers the prior-year opening methods)


def prior_package(client_id, tax_year=2024):
    return {
        "schema": "taxora/prior-year-return/1",
        "client_id": client_id,
        "tax_year": tax_year,
        "source": {"return_id": "return-0001", "revision_id": "rev-0001",
                   "source_kind": "taxora-draft", "prepared_by": "synthetic"},
        "carryforwards": [{"kind": "capital_loss", "jurisdiction": "US", "origin_year": 2023,
                           "key": "", "amount": "1500.00"}],
        "dependents": [],
        "owners": [],
        "prior_year_amounts": {"1040": {"11": "50000.00"}},
    }


class WebHistoryRolloverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        for name in ("root", "session", "inbox", "outbox", "forms"):
            (base / name).mkdir()
        patcher = mock.patch.multiple(
            web_clients, ROOT=base / "root", SESSION=base / "session", INBOX=base / "inbox",
            OUTBOX=base / "outbox", FORMS=base / "forms")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.reset_engine()
        self.addCleanup(self.reset_engine)

    @staticmethod
    def reset_engine():
        web_clients._ws = None
        web_clients._session_password = None
        web_clients._recovery_key = None
        web_clients._recovery_wrapped = None

    def test_revisions_and_restore_through_the_web_api(self):
        made = web_clients.create_client("C-1", "PRAC", "Synthetic", "1040", "password123", False)
        web_clients.ws().set_value("1040", "1040:p1:1a", "100")
        first = web_clients.ws().save()
        web_clients.ws().set_value("1040", "1040:p1:1a", "200")
        web_clients.ws().save()
        rows = web_clients.revisions()
        self.assertEqual([r["revision"] for r in rows], [first, first + 1])
        done = web_clients.restore_revision(first)
        self.assertEqual((done["restored_from"], done["revision"]), (first, first + 2))
        self.assertEqual(done["summary"]["file"], made["file"])
        self.assertEqual([r["revision"] for r in done["revisions"]], [first, first + 1, first + 2])
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1a": "100"})
        web_clients.ws().set_value("1040", "1040:p1:1a", "300")
        with self.assertRaises(ValueError):
            web_clients.restore_revision(first)
        self.assertEqual(web_clients.ws().values("1040"), {"1040:p1:1a": "300"})

    def test_prior_year_opening_through_the_web_api(self):
        with self.assertRaises(ValueError) as caught:
            web_parity.prior_year_opening()
        self.assertIn("Unlock a client first", str(caught.exception))
        web_clients.create_client("C-1", "PRAC", "Synthetic", "1040", "password123", False)
        self.assertIsNone(web_parity.prior_year_opening())
        made = web_parity.import_prior_year(prior_package("C-1"), False)
        self.assertEqual((made["prior_tax_year"], made["tax_year"], made["posted"]), (2024, 2025, False))
        self.assertEqual(web_parity.prior_year_opening()["carryforwards"][0]["amount"], "1500.00")
        with self.assertRaises(ValueError) as caught:
            web_parity.import_prior_year(prior_package("C-1"), False)
        self.assertIn("Confirm replace", str(caught.exception))
        other = prior_package("C-1")
        other["carryforwards"][0]["amount"] = "200.00"
        self.assertEqual(web_parity.import_prior_year(other, True)["carryforwards"][0]["amount"], "200.00")
        self.assertEqual(web_parity.prior_year_opening()["carryforwards"][0]["amount"], "200.00")
        with self.assertRaises(ValueError):
            web_parity.import_prior_year(prior_package("someone-else"), True)
        self.assertEqual(web_parity.prior_year_opening()["carryforwards"][0]["amount"], "200.00")


if __name__ == "__main__":
    unittest.main()
