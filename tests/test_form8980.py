"""Form 8980 reviewed workpaper and labeled review-copy tests (synthetic).

Official sources: f8980.pdf (Rev. 12-2024, XFA) and Publication 5346 (Rev. 12-2024).
"""
import datetime
import hashlib
import io
import json
import unittest
from pathlib import Path

from pypdf import PdfReader

from taxora import form8980
from taxora.form8980 import PARTS, SOURCES, calculate
from taxora.individual_payroll import WorkpaperError, digest
from taxora.review_copy_pdf import NOT_OFFICIAL, form8980_review_pdf

ROOT = Path(__file__).resolve().parents[1]


def partner(pid, name, tin, kind, entity, direct=True, tier=1, profit="60", loss="60", capital="60"):
    return {"partner_id": pid, "name": name, "tin": tin, "kind": kind, "entity_type": entity,
            "direct": direct, "tier": tier, "profit_pct": profit, "loss_pct": loss, "capital_pct": capital}


def base_request(types, parts, *, relevant=("A",), **overrides):
    all_parts = {p: [] for p in PARTS}
    for k, v in parts.items():
        all_parts[k] = v
    allocations = []
    for pid, share in (("A", "600.00"), ("B", "400.00")):
        allocations.append({
            "partner_id": pid,
            "direct_share": share,
            "indirect_share": None,
            "special_allocation": False,
            "relevant_share": share if pid in relevant else None,
        })
    q = {
        "reviewed_year_end": "2022-12-31",
        "partnership": {
            "name": "SYNTHETIC PARTNERSHIP LP", "tin": "123456789", "address_type": "domestic",
            "address_line1": "1 Main St", "city": "Harrisburg", "state": "PA", "zip": "17101",
            "country": None, "province": None, "foreign_postal": None,
        },
        "partnership_representative": {
            "type": "individual", "name": None, "tin": "123-45-6789", "first_name": "Pat",
            "middle_name": None, "last_name": "Representative", "address_line1": "1 Main St",
            "city": "Harrisburg", "state": "PA", "zip": "17101",
        },
        "designated_individual": None,
        "highest_rate_percent": "37",
        "audit_control_number": "1234567890",
        "submission_type": "original",
        "modification_types": list(types),
        "submission_date": "2025-09-20",
        "noppa_mail_date": "2025-01-01",
        "extension_approved": False,
        "original_submitted": False,
        "original_accepted": False,
        "item_c": {
            "declared_partner_count": 2,
            "partners": [
                partner("A", "A Company, Inc.", "12-3456789", "entity", "Corporation", profit="60", loss="60", capital="60"),
                partner("B", "B. Brown", "123-45-6789", "individual", "Individual", profit="40", loss="40", capital="40"),
            ],
            "adjustments": [{
                "adjustment_id": "ADJ1", "description": "Ordinary business income",
                "imputed_underpayment": "General", "grouping": "Residual", "subgrouping": "Ordinary",
                "total_adjustment": "1000.00", "allocations": allocations,
            }],
        },
        "part_iii_method": "alternative_option" if "highest_tax_rate" in types else None,
        "part_iii_statement_attached": False,
        "part_v_explanation": "Adjustments allocated to Partner A" if "number_composition" in types else None,
        "part_v_total_adjustments": 1 if "number_composition" in types else None,
        "part_v_total_specific_ius": 1 if "number_composition" in types else None,
        "item_d_preapproval_text": None,
        "parts": all_parts,
        "electronic_signature": True,
        "signature": {"name": "Pat Representative", "title": "PR", "date": "2025-09-20",
                      "phone": "555-0100", "pin": "54321", "manual_signature": False},
        "source_id": "ws-8980",
        "reviewed": True,
    }
    q.update(overrides)
    return q


def run(q):
    return calculate(q, digest(q))


def part_i_row(**kw):
    row = {
        "partner_id": "A", "method": "alternative_procedure", "form_8982_attached": True,
        "indirect_partner": False, "pass_through_treatment": "not_subject_chapter_1",
        "preapproved_modifications_applied": False,
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "0.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "0.00", "specific_credit": "0.00", "net_negative": "0.00",
        "payment_amount": "185.00",
    }
    row.update(kw)
    return row


def part_ii_row(**kw):
    row = {
        "partner_id": "A", "form_8983_attached": True,
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "50.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "-25.00", "specific_credit": "0.00",
        "general_tax_exempt": "100.00", "specific_tax_exempt": "0.00",
    }
    row.update(kw)
    return row


def part_iii_row(**kw):
    row = {
        "partner_id": "A", "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_rate_reduction": "100.00", "specific_rate_reduction": "0.00", "special_allocation": False,
        "general_income_code": "CG-GEN", "specific_income_code": None,
        "general_reduced_rate": "20", "specific_reduced_rate": None,
    }
    row.update(kw)
    return row


def part_iv_row(**kw):
    row = {
        "partner_id": "A", "form_15028_attached": True,
        "general_reallocation_residual": "100.00", "specific_reallocation_residual": "50.00",
        "affected_year_loss": "-1000.00", "utilization_year_1": "2024", "utilization_amount_1": "100.00",
        "utilization_year_2": None, "utilization_amount_2": "0.00",
        "utilization_year_3": None, "utilization_amount_3": "0.00",
        "recent_year_balance": "-800.00",
    }
    row.update(kw)
    return row


def part_v_row(**kw):
    row = {
        "adjustments_description": "Adjustments allocable to A", "general_amount": "1000.00",
        "specific_amount": "0.00", "negative_amount": "0.00",
        "reallocation_text": "None", "residual_text": "Ordinary 1,000",
        "creditable_expenditure_text": "None", "credits_text": "None",
        "requested_reallocation_text": "None", "requested_residual_text": "Ordinary 1,000",
        "requested_creditable_expenditure_text": "None", "requested_credits_text": "None",
    }
    row.update(kw)
    return row


def part_vi_row(**kw):
    row = {
        "partner_id": "A", "qie_type": "REIT", "substantiating_form": "form_976",
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "0.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "0.00", "specific_credit": "0.00",
        "tax_deficiency": "200.00", "tax_deficiency_paid": "200.00",
        "deficiency_dividend_cash": "100.00", "deficiency_dividend_property_fmv": "50.00",
        "deficiency_dividend_deduction": "150.00",
    }
    row.update(kw)
    return row


def part_vii_row(**kw):
    row = {
        "partner_id": "A", "closing_agreement_attached": True,
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "0.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "0.00", "specific_credit": "0.00", "net_negative": "-100.00",
        "tax_paid": "50.00", "penalty_paid": "5.00", "date_paid": "2025-08-01",
        "other_years": "2024", "other_tax_paid": "10.00",
    }
    row.update(kw)
    return row


def part_viii_treaty_row(**kw):
    row = {
        "partner_id": "A", "claim_type": "treaty",
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "50.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "0.00", "specific_credit": "0.00",
        "country": "UK", "treaty_rate": "15", "treaty_article": "10(2)", "income_type": "Dividends",
        "treaty_general_amount": "100.00", "treaty_specific_amount": "0.00",
        "irc_section": None, "statutory_general_amount": "0.00", "statutory_specific_amount": "0.00",
        "supporting_forms_retained": True,
    }
    row.update(kw)
    return row


def part_ix_row(**kw):
    row = {
        "partner_id": "A", "statement_attached": True,
        "general_reallocation_residual": "600.00", "specific_reallocation_residual": "0.00",
        "general_creditable_expenditure": "0.00", "specific_creditable_expenditure": "0.00",
        "general_credit": "0.00", "specific_credit": "0.00", "net_negative": "-100.00",
        "tax_paid": "0.00", "penalty_paid": "0.00", "date_paid": None,
    }
    row.update(kw)
    return row


class Form8980PartTests(unittest.TestCase):
    def test_part_i_totals_and_aar_refusals(self):
        out = run(base_request(("amended_returns",), {"part_i": [part_i_row()]}))
        self.assertEqual(out["item_e"]["part_i"]["totals"]["payment_amount"], "185.00")
        self.assertEqual(out["item_e"]["part_i"]["rows"][0]["partner_name"], "A Company, Inc.")
        self.assertIn("Forms 8982", " ".join(out["review"] + out["limits"]))
        # Amended return has no column 8 payment.
        amended = run(base_request(("amended_returns",), {"part_i": [part_i_row(method="amended_return", payment_amount="0.00")]}))
        self.assertEqual(amended["item_e"]["part_i"]["totals"]["payment_amount"], "0.00")
        with self.assertRaisesRegex(WorkpaperError, "only when the alternative procedure"):
            run(base_request(("amended_returns",), {"part_i": [part_i_row(method="amended_return")]}))
        with self.assertRaisesRegex(WorkpaperError, "(?i)amount paid"):
            run(base_request(("amended_returns",), {"part_i": [part_i_row(payment_amount=None)]}))
        with self.assertRaisesRegex(WorkpaperError, "Form 8982 is required"):
            run(base_request(("amended_returns",), {"part_i": [part_i_row(form_8982_attached=False)]}))
        with self.assertRaisesRegex(WorkpaperError, "indirect-partner flag"):
            run(base_request(("amended_returns",), {"part_i": [part_i_row(indirect_partner=True)]}))
        q = base_request(("amended_returns",), {"part_i": [part_i_row()]})
        q["submission_type"] = "aar"
        q["audit_control_number"] = None
        q["noppa_mail_date"] = None
        q["electronic_signature"] = False
        q["signature"].update({"pin": None, "manual_signature": True})
        with self.assertRaisesRegex(WorkpaperError, "not permitted in an AAR"):
            run(q)

    def test_part_ii_totals_and_tax_exempt_cap(self):
        out = run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}))
        totals = out["item_e"]["part_ii"]["totals"]
        self.assertEqual(totals["general_reallocation_residual"], "600.00")
        self.assertEqual(totals["general_credit"], "-25.00")
        self.assertEqual(totals["general_tax_exempt"], "100.00")
        with self.assertRaisesRegex(WorkpaperError, "Form 8983 is required"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row(form_8983_attached=False)]}))
        with self.assertRaisesRegex(WorkpaperError, "cannot exceed"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row(general_tax_exempt="600.01")]}))

    def test_part_iii_rate_rules_and_special_allocation_statement(self):
        out = run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row()]}))
        totals = out["item_e"]["part_iii"]["totals"]
        self.assertEqual(totals["general_rate_reduction"], "100.00")
        self.assertEqual(totals["partner_count"], 1)
        with self.assertRaisesRegex(WorkpaperError, "lower than the reviewed-year highest rate"):
            run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row(general_reduced_rate="37")]}))
        with self.assertRaisesRegex(WorkpaperError, "cannot exceed"):
            run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row(general_rate_reduction="600.01")]}))
        with self.assertRaisesRegex(WorkpaperError, "income code"):
            run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row(general_income_code=None)]}))
        with self.assertRaisesRegex(WorkpaperError, "statement attached"):
            run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row(special_allocation=True)]}))
        ok = run(base_request(("highest_tax_rate",), {"part_iii": [part_iii_row(special_allocation=True)]},
                              part_iii_statement_attached=True))
        self.assertTrue(any("Special-allocation" in x for x in ok["review"]))
        q = base_request(("highest_tax_rate",), {"part_iii": [part_iii_row()]})
        q["part_iii_method"] = None
        with self.assertRaisesRegex(WorkpaperError, "alternative-option"):
            run(q)

    def test_part_iv_formulas(self):
        out = run(base_request(("ptp_passive_losses",), {"part_iv": [part_iv_row()]}))
        row = out["item_e"]["part_iv"]["rows"][0]
        self.assertEqual(row["balance_5d"], "-900.00")
        self.assertEqual(row["specified_pal"], "-1000.00")
        self.assertEqual(row["reduction_carryover"], "150.00")
        # Pub. 5346 p23: column 8 = column 6 - column 7 (column 7 is positive).
        self.assertEqual(row["adjusted_balance"], "-1150.00")
        self.assertTrue(any("Part IV column 8" in x for x in out["review"]))
        totals = out["item_e"]["part_iv"]["totals"]
        self.assertEqual(totals["reduction_carryover"], "150.00")
        with self.assertRaisesRegex(WorkpaperError, "Form 15028"):
            run(base_request(("ptp_passive_losses",), {"part_iv": [part_iv_row(form_15028_attached=False)]}))
        with self.assertRaisesRegex(WorkpaperError, "cannot exceed the affected year loss"):
            run(base_request(("ptp_passive_losses",), {"part_iv": [part_iv_row(utilization_amount_1="1000.01")]}))
        with self.assertRaisesRegex(WorkpaperError, "needs its year"):
            run(base_request(("ptp_passive_losses",), {"part_iv": [part_iv_row(utilization_year_1=None)]}))

    def test_part_v_counts_and_totals(self):
        out = run(base_request(("number_composition",), {"part_v": [part_v_row()]}, relevant=()))
        self.assertEqual(out["item_e"]["part_v"]["totals"]["general_amount"], "1000.00")
        self.assertEqual(out["part_v"]["total_specific_ius"], 1)
        q = base_request(("number_composition",), {"part_v": [part_v_row()]}, relevant=())
        q["part_v_total_specific_ius"] = 2
        with self.assertRaisesRegex(WorkpaperError, "1 rows but column C requests 2"):
            run(q)
        with self.assertRaisesRegex(WorkpaperError, "zero or less"):
            run(base_request(("number_composition",), {"part_v": [part_v_row(negative_amount="1.00")]}, relevant=()))

    def test_part_vi_totals_and_substantiation(self):
        out = run(base_request(("qie_partners",), {"part_vi": [part_vi_row()]}))
        totals = out["item_e"]["part_vi"]["totals"]
        self.assertEqual(totals["tax_deficiency"], "200.00")
        self.assertEqual(totals["deficiency_dividend_deduction"], "150.00")
        with self.assertRaisesRegex(WorkpaperError, "substantiating Form 976"):
            run(base_request(("qie_partners",), {"part_vi": [part_vi_row(substantiating_form="other")]}))
        with self.assertRaisesRegex(WorkpaperError, "RIC or REIT"):
            run(base_request(("qie_partners",), {"part_vi": [part_vi_row(qie_type="Other")]}))

    def test_part_vii_totals_and_aar_refusal(self):
        out = run(base_request(("partner_closing_agreements",), {"part_vii": [part_vii_row()]}))
        totals = out["item_e"]["part_vii"]["totals"]
        self.assertEqual(totals["tax_paid"], "50.00")
        self.assertEqual(totals["penalty_paid"], "5.00")
        self.assertEqual(totals["other_tax_paid"], "10.00")
        with self.assertRaisesRegex(WorkpaperError, "closing agreement is required"):
            run(base_request(("partner_closing_agreements",), {"part_vii": [part_vii_row(closing_agreement_attached=False)]}))
        with self.assertRaisesRegex(WorkpaperError, "payment date"):
            run(base_request(("partner_closing_agreements",), {"part_vii": [part_vii_row(date_paid=None)]}))
        q = base_request(("partner_closing_agreements",), {"part_vii": [part_vii_row()]})
        q["submission_type"] = "aar"
        q["audit_control_number"] = None
        q["noppa_mail_date"] = None
        q["electronic_signature"] = False
        q["signature"].update({"pin": None, "manual_signature": True})
        with self.assertRaisesRegex(WorkpaperError, "not permitted in an AAR"):
            run(q)

    def test_part_viii_treaty_and_statutory(self):
        out = run(base_request(("foreign_partner_treaty_or_statutory",), {"part_viii": [part_viii_treaty_row()]}))
        self.assertEqual(out["item_e"]["part_viii"]["totals"]["treaty_general_amount"], "100.00")
        stat = part_viii_treaty_row(
            claim_type="statutory", country=None, treaty_rate=None, treaty_article=None, income_type=None,
            treaty_general_amount="0.00", treaty_specific_amount="0.00", irc_section="892",
            statutory_general_amount="100.00", statutory_specific_amount="0.00")
        out2 = run(base_request(("foreign_partner_treaty_or_statutory",), {"part_viii": [stat]}))
        self.assertEqual(out2["item_e"]["part_viii"]["totals"]["statutory_general_amount"], "100.00")
        with self.assertRaisesRegex(WorkpaperError, "not both"):
            run(base_request(("foreign_partner_treaty_or_statutory",), {"part_viii": [part_viii_treaty_row(irc_section="892")]}))
        with self.assertRaisesRegex(WorkpaperError, "cannot exceed"):
            run(base_request(("foreign_partner_treaty_or_statutory",), {"part_viii": [part_viii_treaty_row(treaty_general_amount="650.01")]}))
        with self.assertRaisesRegex(WorkpaperError, "Retain the Form W-8"):
            run(base_request(("foreign_partner_treaty_or_statutory",), {"part_viii": [part_viii_treaty_row(supporting_forms_retained=False)]}))

    def test_part_ix_totals_and_statement(self):
        out = run(base_request(("other",), {"part_ix": [part_ix_row()]}))
        self.assertEqual(out["item_e"]["part_ix"]["totals"]["net_negative"], "-100.00")
        with self.assertRaisesRegex(WorkpaperError, "statement describing"):
            run(base_request(("other",), {"part_ix": [part_ix_row(statement_attached=False)]}))


class Form8980RequestTests(unittest.TestCase):
    def test_timing_270_days_and_extension(self):
        deadline = datetime.date(2025, 1, 1) + datetime.timedelta(days=270)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, submission_date=deadline.isoformat())
        out = run(q)
        self.assertEqual(out["modification_period_deadline"], deadline.isoformat())
        late = (deadline + datetime.timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(WorkpaperError, "270-day modification period"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, submission_date=late))
        out = run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]},
                               submission_date=late, extension_approved=True))
        self.assertTrue(any("Form 8984" in x for x in out["review"]))

    def test_aar_allows_manual_signature_and_no_noppa(self):
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row(partner_id="A")]},
                         submission_type="aar", audit_control_number=None, noppa_mail_date=None,
                         electronic_signature=False)
        q["signature"].update({"pin": None, "manual_signature": True})
        out = run(q)
        self.assertEqual(out["submission_type"], "aar")
        self.assertIsNone(out["modification_period_deadline"])
        self.assertTrue(out["signature"]["manual"])
        q2 = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]},
                          submission_type="aar", audit_control_number="1234567890", noppa_mail_date=None,
                          electronic_signature=False)
        q2["signature"].update({"pin": None, "manual_signature": True})
        with self.assertRaisesRegex(WorkpaperError, "Leave the audit control number blank"):
            run(q2)

    def test_submission_prior_states(self):
        with self.assertRaisesRegex(WorkpaperError, "previously submitted and electronically accepted"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, submission_type="corrected"))
        with self.assertRaisesRegex(WorkpaperError, "accepted"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]},
                             submission_type="corrected", original_submitted=True, original_accepted=False))
        run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]},
                         submission_type="corrected", original_submitted=True, original_accepted=True))
        with self.assertRaisesRegex(WorkpaperError, "previously submitted original"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, submission_type="supplemental"))
        with self.assertRaisesRegex(WorkpaperError, "previously submitted Form 8980"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, submission_type="supporting_documents_only"))
        with self.assertRaisesRegex(WorkpaperError, "first request"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, original_submitted=True))

    def test_identity_item_c_and_part_checks(self):
        # Entity PR needs a designated individual.
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["partnership_representative"].update({"type": "entity", "name": "PR Entity LLC", "tin": "98-7654321",
                                                "first_name": None, "middle_name": None, "last_name": None})
        with self.assertRaisesRegex(WorkpaperError, "designated individual is required"):
            run(q)
        # Foreign partnership address.
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["partnership"].update({"address_type": "foreign", "state": None, "zip": None, "country": "UK",
                                 "province": "Greater London", "foreign_postal": "SW1A 1AA"})
        out = run(q)
        self.assertEqual(out["partnership"]["country"], "UK")
        # Item B and part mismatch.
        with self.assertRaisesRegex(WorkpaperError, "is not checked in Item B"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()], "part_i": [part_i_row()]}))
        with self.assertRaisesRegex(WorkpaperError, "has no partner rows"):
            run(base_request(("tax_exempt_partners",), {}, relevant=()))
        # Partner count, allocation sum, relevant allocation, and direct partner checks.
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["item_c"]["declared_partner_count"] = 3
        with self.assertRaisesRegex(WorkpaperError, "total number entered is 3"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["item_c"]["adjustments"][0]["allocations"][0]["direct_share"] = "599.99"
        q["item_c"]["adjustments"][0]["allocations"][0]["relevant_share"] = "599.99"
        with self.assertRaisesRegex(WorkpaperError, "add up to 999.99"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["item_c"]["adjustments"][0]["allocations"][0]["relevant_share"] = "500.00"
        with self.assertRaisesRegex(WorkpaperError, "does not match its share"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["item_c"]["adjustments"][0]["allocations"][0]["relevant_share"] = None
        with self.assertRaisesRegex(WorkpaperError, "needs its column 13 allocation"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["item_c"]["partners"][0]["direct"] = False
        q["item_c"]["partners"][0]["tier"] = 2
        with self.assertRaisesRegex(WorkpaperError, "direct partner"):
            run(q)

    def test_signature_and_digest(self):
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        q["signature"]["pin"] = "1234"
        with self.assertRaisesRegex(WorkpaperError, "five-digit PIN"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, electronic_signature=False)
        with self.assertRaisesRegex(WorkpaperError, "must be e-signed"):
            run(q)
        q = base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]})
        with self.assertRaisesRegex(WorkpaperError, "changed after review"):
            calculate(q, "not-the-digest")
        with self.assertRaisesRegex(WorkpaperError, "review required"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, reviewed=False))
        with self.assertRaisesRegex(WorkpaperError, "reviewed year"):
            run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}, reviewed_year_end="2017-12-31"))


class Form8980ReviewCopyAndPinTests(unittest.TestCase):
    def test_review_copy_is_labeled_and_hides_pin(self):
        out = run(base_request(("tax_exempt_partners",), {"part_ii": [part_ii_row()]}))
        pdf = form8980_review_pdf(out)
        reader = PdfReader(io.BytesIO(pdf))
        text = "\n".join(page.extract_text() for page in reader.pages)
        self.assertIn(NOT_OFFICIAL, text)
        self.assertIn("Form 8980", text)
        self.assertIn("Partnership Request for Modification", text)
        self.assertIn("XFA-only", text)
        self.assertIn("SYNTHETIC PARTNERSHIP LP", text)
        self.assertIn("Total partners: 2", text)
        self.assertIn("Part II - Tax-exempt partners", text)
        self.assertIn("general_reallocation_residual=600.00", text)
        self.assertIn("Totals:", text)
        self.assertIn("pin_supplied: True", text)
        self.assertNotIn("54321", text)
        self.assertIn("no official-form print", text.lower())

    def test_review_copy_paginates_many_rows(self):
        rows = []
        for i in range(60):
            pid = f"P{i}"
            rows.append(part_ii_row(partner_id=pid))
        # Build a large valid structure manually.
        q = base_request(("tax_exempt_partners",), {"part_ii": rows}, relevant=[])
        q["item_c"]["declared_partner_count"] = 60
        q["item_c"]["partners"] = [
            partner(f"P{i}", f"Partner {i}", "UNKNOWN", "entity", "Partnership",
                    profit=str(round(100 / 60, 4)), loss=str(round(100 / 60, 4)), capital=str(round(100 / 60, 4)))
            for i in range(60)
        ]
        allocs = [{"partner_id": f"P{i}", "direct_share": "16.65" if i < 59 else "17.65",
                   "indirect_share": None, "special_allocation": False,
                   "relevant_share": "16.65" if i < 59 else "17.65"}
                  for i in range(60)]
        q["item_c"]["adjustments"][0]["allocations"] = allocs
        out = run(q)
        pdf = form8980_review_pdf(out)
        reader = PdfReader(io.BytesIO(pdf))
        self.assertGreater(len(reader.pages), 1)
        for page in reader.pages:
            self.assertIn(NOT_OFFICIAL, page.extract_text())

    def test_manifest_pins_and_hashes(self):
        manifest = json.loads((ROOT / "data" / "irs-bba-pdf-sha256.json").read_text(encoding="utf-8"))
        by_name = {x["file"]: x for x in manifest["files"]}
        self.assertEqual(by_name["f8980.pdf"]["sha256"], SOURCES["f8980.pdf"])
        self.assertEqual(by_name["p5346.pdf"]["sha256"], SOURCES["p5346.pdf"])
        self.assertEqual(by_name["p5346.pdf"]["bytes"], 1092508)
        self.assertEqual(by_name["f8980.pdf"]["bytes"], 243380)
        for name, expected in SOURCES.items():
            path = ROOT / "references" / "federal" / "irs" / "2025" / name
            if not path.exists():
                self.skipTest(f"{name} not present in this checkout")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)
        self.assertEqual(form8980.FORM, "Form 8980")
        self.assertIn("Publication 5346", form8980.SOURCE)


if __name__ == "__main__":
    unittest.main()
