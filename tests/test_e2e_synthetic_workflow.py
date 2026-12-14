"""Item 12.4: end-to-end synthetic workflow for one synthetic client.

Chain: create store -> prepare import proposal -> validate -> post (store write)
-> Form 8949 -> Schedule D -> Schedule A -> Form 6251 (no-gain path) -> diagnostics.
All data is synthetic. Every expected number below is hand-computed.
"""
import tempfile
import unittest
from pathlib import Path

from taxora.return_store import ReturnStore
from taxora.integration import prepare_import
from taxora.import_validation import validate_import_proposal
from taxora.form8949 import schedule_d_totals
from taxora.individual_schedule_a import calculate as schedule_a_calculate, CONTROL_FIELDS
from taxora.individual_payroll import digest, cents, usd
from taxora.amt_6251 import amt_2025
from taxora.diagnostics import make

CLIENT = "synthetic-client-e2e-001"
TAX_YEAR = 2025
IDENTITY = {"tax_year": TAX_YEAR, "jurisdiction": "US", "primary_form": "1040"}


def import_payload():
    return {
        "schema_version": "aera-taxora/1.0", "export_id": "export-e2e-001",
        "company_id": CLIENT, "tax_year": TAX_YEAR, "currency": "USD",
        "accounting_basis": "cash", "source_revision": "book-revision-e2e-1",
        "trial_balance": [
            {"account_id": "cash", "debit": "5000.00", "credit": "0",
             "source_split_ids": ["split-cash-e2e"], "tax_mapping": None},
            {"account_id": "interest", "debit": "0", "credit": "5000.00",
             "source_split_ids": ["split-interest-e2e"],
             "tax_mapping": {"form": "1040", "field": "2b", "normal_balance": "credit"}},
        ],
        "assets": [], "vehicles": [], "payroll": [], "ownership": [],
    }


def evidence():
    return {"split-interest-e2e": {"document_id": "doc-1099-int-e2e", "taxpayer_id": CLIENT,
                                   "tax_year": TAX_YEAR, "page": 1}}


def form8949_rows():
    # Box A (short-term, basis reported): gain 10000-11000 = -1000.00
    # Box D (long-term, basis reported): loss 4000-6000 = -2000.00
    return [
        {"box": "A", "description": "synthetic ST lot", "proceeds": "10000.00", "cost": "11000.00",
         "adjustment": "0", "code": "", "reviewed": True},
        {"box": "D", "description": "synthetic LT lot", "proceeds": "4000.00", "cost": "6000.00",
         "adjustment": "0", "code": "", "reviewed": True},
    ]


def schedule_a_inputs():
    expenses = [
        {"item_id": "med-1", "source_document_id": "doc:med", "category": "medical",
         "eligible_paid": "15000", "reimbursement": "2000", "deducted_elsewhere": "1000", "reviewed": True},
        {"item_id": "st-1", "source_document_id": "doc:state", "category": "state_income",
         "eligible_paid": "3000", "reimbursement": "0", "deducted_elsewhere": "0", "reviewed": True},
        {"item_id": "re-1", "source_document_id": "doc:realty", "category": "real_estate",
         "eligible_paid": "2000", "reimbursement": "0", "deducted_elsewhere": "0", "reviewed": True},
        {"item_id": "ch-1", "source_document_id": "doc:charity", "category": "cash_charity60",
         "eligible_paid": "1000", "reimbursement": "0", "deducted_elsewhere": "0", "reviewed": True},
    ]
    loan = {"loan_id": "loan-1", "source_document_id": "mort:loan-1", "debt_category": "post2017",
            "average_balance": "300000", "interest_1098": "12000", "interest_other": "0",
            "points_1098": "0", "points_other": "0", "reviewed": True}
    totals = dict.fromkeys(CONTROL_FIELDS, 0)
    for row in expenses:
        totals[row["category"]] += cents(row["eligible_paid"]) - cents(row["reimbursement"]) - cents(row["deducted_elsewhere"])
    totals["average_debt"] = cents(loan["average_balance"])
    totals["interest_1098"] = cents(loan["interest_1098"])
    current = {
        "schema": "taxora/reviewed-schedule-a/1", "tax_year": TAX_YEAR, "client_id": CLIENT,
        "revision_id": "rev-e2e-2", "filing_status": "single", "agi": "100000", "magi": "100000",
        "tax_election": "state_income", "itemize": True, "scope_reviewed": True,
        "expenses": expenses, "mortgages": [loan], "prior_revision_id": "rev-e2e-prior",
        "controls": {"source_document_id": "independent:e2e-totals", "reviewed": True,
                     "totals": {k: usd(v) for k, v in totals.items()}},
    }
    prior = {"schema": "taxora/reviewed-charity-opening/1", "tax_year": 2024, "client_id": CLIENT,
             "revision_id": "rev-e2e-prior", "filing_status": "single", "reviewed": True,
             "cash60_vintages": []}
    return current, prior


class SyntheticWorkflowEndToEnd(unittest.TestCase):
    def test_full_chain_with_fixed_numbers(self):
        diagnostics = []
        with tempfile.TemporaryDirectory() as folder:
            # 1. Create store (synthetic only).
            path = Path(folder) / "e2e-client.taxora"
            with ReturnStore.create(path, client_number="SYN-E2E", client_code="E2E",
                                    display_name="Synthetic E2E client", entity_type="individual",
                                    synthetic=True) as store:
                # 2. Import a synthetic document proposal.
                proposal = prepare_import(import_payload(), expected_company_id=CLIENT,
                                          expected_tax_year=TAX_YEAR)
                self.assertFalse(proposal["posted"])
                self.assertRegex(proposal["content_digest"], r"^[0-9a-f]{64}$")
                diagnostics.extend(proposal["diagnostics"])

                # 3. Validate: no evidence gap, approval digest must match.
                approval = {"approved_by": "synthetic-reviewer-001",
                            "content_digest": proposal["content_digest"]}
                report = validate_import_proposal(
                    proposal, expected_company_id=CLIENT, expected_taxpayer_id=CLIENT,
                    expected_tax_year=TAX_YEAR, evidence=evidence(), approval=approval,
                    prior_accepted=None)
                self.assertEqual(report["blockers"], [])
                self.assertTrue(report["postable"])
                self.assertFalse(report["posted"])

                # 4. Post: persist the validated proposal as the first return revision.
                record = store.create_return(
                    IDENTITY, {"import_digest": proposal["content_digest"],
                               "trial_balance": proposal["trial_balance"]},
                    provenance={"source": "synthetic-import", "export_id": "export-e2e-001"})
                self.assertEqual(record["revision"], 1)
                self.assertEqual(len(store.list_returns(tax_year=TAX_YEAR)), 1)

            # Reopen the file: the posted revision must survive a round trip.
            with ReturnStore(path) as reopened:
                listed = reopened.list_returns(tax_year=TAX_YEAR)
                self.assertEqual(len(listed), 1)
                stored = reopened.get_return(record["return_id"])
                self.assertEqual(stored["data"]["import_digest"], proposal["content_digest"])

        # 5. Form 8949 -> Schedule D.
        sd = schedule_d_totals(form8949_rows())
        self.assertEqual(sd["lines"], {"1b": "-1000.00", "8b": "-2000.00"})
        self.assertEqual(sd["schedule_d_7"], "-1000.00")
        self.assertEqual(sd["schedule_d_15"], "-2000.00")
        self.assertEqual(sd["schedule_d_16"], "-3000.00")

        # 6. Schedule A (itemized, reviewed arithmetic).
        current, prior = schedule_a_inputs()
        trusted = dict(current=digest(current), prior=digest(prior))
        sa = schedule_a_calculate(current, prior, trusted)
        lines = sa["line_candidates"]
        self.assertEqual(lines["1"], "12000.00")   # 15000 - 2000 - 1000 gross medical net
        self.assertEqual(lines["3"], "7500.00")    # 7.5% of AGI 100000
        self.assertEqual(lines["4"], "4500.00")
        self.assertEqual(lines["5e"], "5000.00")   # state 3000 + real estate 2000, under cap
        self.assertEqual(lines["8e"], "12000.00")  # 300000 post-2017 debt, all interest allowed
        self.assertEqual(lines["14"], "1000.00")   # cash charity 60%, within AGI limit
        self.assertEqual(lines["17"], "22500.00")
        self.assertEqual(sa["return_line_candidate_if_itemized"], "22500.00")
        self.assertFalse(sa["can_file"])
        diagnostics.extend(sa["diagnostics"])

        # 7. Form 6251 no-gain path: Schedule D net is a loss, so net capital gain is zero.
        net_capital_gain = max(0, cents(sd["schedule_d_16"], True))
        self.assertEqual(net_capital_gain, 0)
        amt = amt_2025(filing_status="single", agi="100000.00", line14=lines["17"],
                       sch1a37="0.00", salt_addback=lines["5e"], refund="0.00", nol="0.00",
                       regular_tax="15000.00", other_adjustments={},
                       net_capital_gain=usd(net_capital_gain), qualified_dividends="0.00")
        self.assertEqual(amt["line4"], "82500.00")  # 100000 - 22500 + 5000
        self.assertEqual(amt["line5"], "88100.00")  # single exemption, below phase-out
        self.assertEqual(amt["line6"], "0.00")
        self.assertEqual(amt["line9"], "0.00")
        self.assertEqual(amt["line11"], "0.00")     # regular tax covers tentative minimum tax

        # 8. Diagnostics list, in chain order.
        diagnostics.append(make("info", "6251", "11",
                                "No-gain path: AMT line 11 is zero; regular tax covers TMT.",
                                "Confirm no AMT capital-gain worksheet is needed."))
        summary = [(d["code"], d["severity"]) if isinstance(d, dict)
                   else (d.form + " " + d.line, d.severity) for d in diagnostics]
        self.assertEqual(summary, [("IMPORT_REVIEW_REQUIRED", "review"),
                                   ("SCHEDULE_A.PARTIAL", "error"),
                                   ("6251 11", "info")])


if __name__ == "__main__":
    unittest.main()
