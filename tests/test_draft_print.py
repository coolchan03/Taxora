"""DRAFT print of Form 1040 and attached Form 5329 (2025). Synthetic values only."""
import unittest

from taxora.draft_print import render_draft, DraftPrintError
from taxora.diagnostics import DiagnosticError


class DraftPrint(unittest.TestCase):
    def test_banner_and_lines_in_printed_order(self):
        text = render_draft({"9": "58260.89", "1z": "48736.23", "11a": "57985.65", "24": "114.18"})
        self.assertIn("DRAFT - NOT FOR FILING", text)
        order = [ln.split()[0] for ln in text.splitlines() if ln[:4].strip() and ln[:4].strip() in ("1z", "9", "11a", "24")]
        self.assertEqual(order, ["1z", "9", "11a", "24"])
        self.assertIn("58260.89", text)

    def test_form5329_attached_with_its_captions(self):
        text = render_draft({"23": "854.00", "24": "854.00"},
                            attachments={"Form 5329": {"4": "800.00", "17": "54.00"}})
        self.assertIn("Form 5329 (2025) - attached", text)
        self.assertIn("Attachment Sequence No. 29", text)
        self.assertIn("Additional tax. Enter 10% (0.10) of line 3", text)
        self.assertIn("800.00", text)

    def test_attachment_without_captions_refused(self):
        with self.assertRaises(DraftPrintError):
            render_draft({"1z": "1.00"}, attachments={"Schedule 8812": {"5": "1.00"}})

    def test_attachment_refusal_has_print_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render_draft({}, attachments={"Schedule 8812": {}})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "attachments")

    def test_schedule_attachment_listed_from_printed_references(self):
        text = render_draft({"8": "10.00"})
        self.assertIn("Attachments listed on Form 1040", text)

    def test_form8949_rows_can_be_attached(self):
        text = render_draft({"7a": "60.00"}, attachments={"Form 8949": [{
            "box": "A", "description": "Stock", "proceeds": "100.00", "cost": "40.00",
            "adjustment": "0.00", "code": "", "reviewed": True,
        }]})
        self.assertIn("Form 8949 (2025) - attached", text)
        self.assertIn("Schedule D line 1b", text)

    def test_estate_and_gift_summaries_can_be_attached(self):
        estate = {"tax_year": 2025, "gross_estate_total": "100.00", "deductions_total": "0.00",
                  "adjusted_taxable_gifts": "0.00", "taxable_estate": "100.00",
                  "taxable_base_before_credits": "100.00"}
        gift = {"tax_year": 2025, "annual_exclusion": "19000.00", "donees": [],
                "total_gifts": "0.00", "total_taxable_gifts_after_exclusion": "0.00"}
        text = render_draft({"1z": "1.00"}, attachments={"Form 706": estate, "Form 709": gift})
        self.assertIn("Form 706 (2025) - attached", text)
        self.assertIn("Form 709 (2025) - attached", text)

    def test_form990ez_summary_can_be_attached(self):
        exempt = {"tax_year": 2025, "total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "0.00",
                  "ending_net_assets": "70.00"}
        text = render_draft({"1z": "1.00"}, attachments={"Form 990-EZ": exempt})
        self.assertIn("Form 990-EZ (2025) - attached", text)

    def test_form990n_summary_can_be_attached(self):
        eligibility = {"tax_year": 2025, "organization_type": "other_exempt_organization",
                       "gross_receipts": "50000.00", "threshold": "50000.00",
                       "eligible": True, "filing_form": "990-N"}
        text = render_draft({"1z": "1.00"}, attachments={"Form 990-N": eligibility})
        self.assertIn("Form 990-N (2025) - attached", text)
        self.assertIn("DRAFT - NOT FOR FILING", text)

    def test_form1120h_summary_can_be_attached(self):
        hoa = {"8": "100.00", "22": "0.00", "23g": "0.00", "24": "0.00", "25": "0.00"}
        text = render_draft({"1z": "1.00"}, attachments={"Form 1120-H": hoa})
        self.assertIn("Form 1120-H (2025) - attached", text)
        self.assertIn("Review worksheet", text)

    def test_form1041_summary_can_be_attached(self):
        fiduciary = {"entity_type": "estate", "9": "100.00", "16": "20.00",
                     "17": "80.00", "18": "0.00", "19": "0.00", "20": "0.00",
                     "21": "100.00", "22": "100.00", "23": "0.00", "24": "0.00"}
        text = render_draft({"1z": "1.00"}, attachments={"Form 1041": fiduciary})
        self.assertIn("Form 1041 (2025) - attached", text)
        self.assertIn("Total income", text)

    def test_form1120s_summary_can_be_attached(self):
        from taxora.form1120s_print_page1 import CAPTIONS
        scorp = {line: "0.00" for line in CAPTIONS}
        text = render_draft({"1z": "1.00"}, attachments={"Form 1120-S": scorp})
        self.assertIn("Form 1120-S (2025) - attached", text)
        self.assertIn("Ordinary business income", text)

    def test_form1120_summary_can_be_attached(self):
        from decimal import Decimal
        corp = {"1c": Decimal("990000.00"), "3": Decimal("590000.00"),
                "11": Decimal("598000.00"), "27": Decimal("200000.00"),
                "28": Decimal("398000.00"), "29c": Decimal("0.00"),
                "30": Decimal("398000.00"), "31": Decimal("83580.00"),
                "35": Decimal("0.00"), "36": Decimal("0.00")}
        text = render_draft({"1z": "1.00"}, attachments={"Form 1120": corp})
        self.assertIn("Form 1120 (2025) - attached", text)
        self.assertIn("Taxable income", text)

    def test_form1065_summary_can_be_attached(self):
        from decimal import Decimal
        partnership = {"1c": Decimal("495000.00"), "2": Decimal("200000.00"),
                       "3": Decimal("295000.00"), "4": Decimal("1000.00"),
                       "5": Decimal("0.00"), "6": Decimal("2000.00"),
                       "7": Decimal("3000.00"), "8": Decimal("301000.00"),
                       "9": Decimal("60000.00"), "10": Decimal("0.00"),
                       "11": Decimal("1500.00"), "12": Decimal("0.00"),
                       "13": Decimal("12000.00"), "14": Decimal("4000.00"),
                       "15": Decimal("2500.00"), "16c": Decimal("8000.00"),
                       "17": Decimal("0.00"), "18": Decimal("0.00"),
                       "19": Decimal("0.00"), "20": Decimal("0.00"),
                       "21": Decimal("5000.00"), "22": Decimal("93000.00"),
                       "23": Decimal("208000.00")}
        text = render_draft({"1z": "1.00"}, attachments={"Form 1065": partnership})
        self.assertIn("Form 1065 (2025) - attached", text)
        self.assertIn("Ordinary business income", text)

    def test_form1120_schedule_j_can_be_attached(self):
        from decimal import Decimal
        schedule_j = {"1a": Decimal("21000.00"), "2": Decimal("21000.00"),
                      "4": Decimal("21000.00"), "5a": Decimal("100.00"),
                      "5b": Decimal("0.00"), "5c": Decimal("0.00"),
                      "5d": Decimal("0.00"), "5e": Decimal("0.00"),
                      "5f": Decimal("0.00"), "6": Decimal("100.00"),
                      "7": Decimal("20900.00"), "9": Decimal("25.00"),
                      "10": Decimal("25.00"), "11a": Decimal("20925.00"),
                      "12": Decimal("20925.00")}
        text = render_draft({"1z": "1.00"},
                            attachments={"Form 1120 Schedule J": schedule_j})
        self.assertIn("Form 1120 Schedule J (2025) - attached", text)
        self.assertIn("Total tax", text)

    def test_form1065_k1_can_be_attached(self):
        text = render_draft({"1z": "1.00"}, attachments={
            "Form 1065 Schedule K-1": {
                "partner_name": "Synthetic Partner",
                "amounts": {"1": "100.00", "4a": "25.00"},
            }
        })
        self.assertIn("Form 1065 Schedule K-1 (2025) - attached", text)
        self.assertIn("Schedule K-1 (Form 1065)", text)

    def test_form1120s_k1_can_be_attached(self):
        text = render_draft({"1z": "1.00"}, attachments={
            "Form 1120-S Schedule K-1": {
                "shareholder": "Synthetic Shareholder",
                "lines": {"1": "100.00"},
            }
        })
        self.assertIn("Form 1120-S Schedule K-1 (2025) - attached", text)
        self.assertIn("Schedule K-1 (Form 1120-S)", text)

    def test_individual_schedule_can_be_attached_with_verified_captions(self):
        text = render_draft({"1z": "1.00"}, attachments={
            "Schedule 2 (Form 1040)": {
                "values": {"8": "100.00", "21": "100.00"},
                "captions": {"8": "Other taxes", "21": "Total other taxes"},
                "line_order": ("8", "21"),
                "entity_name": "Synthetic Taxpayer",
            }
        })
        self.assertIn("Schedule 2 (Form 1040) (2025) - attached", text)
        self.assertIn("Total other taxes", text)

    def test_malformed_individual_schedule_has_structured_diagnostic(self):
        with self.assertRaises(DraftPrintError) as ctx:
            render_draft({"1z": "1.00"}, attachments={
                "Schedule 2 (Form 1040)": {
                    "values": {"99": "1.00"},
                    "captions": {"8": "Other taxes"},
                    "line_order": ("8",),
                }
            })
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "attachments")

    def test_form1040nr_summary_can_be_attached(self):
        from taxora.form1040nr_print import LINE_CAPTIONS
        nr = {line: "0.00" for line, _ in LINE_CAPTIONS}
        nr["non_effectively_connected"] = "0.00"
        text = render_draft({"1z": "1.00"}, attachments={"Form 1040-NR": nr})
        self.assertIn("Form 1040-NR (2025) - attached", text)
        self.assertIn("Effectively connected income", text)

    def test_malformed_form1041_attachment_has_structured_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render_draft({"1z": "1.00"}, attachments={"Form 1041": []})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1041")
        self.assertEqual(ctx.exception.diagnostic.line, "result")


if __name__ == "__main__":
    unittest.main()
