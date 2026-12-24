"""2025 references/federal/irs/2025/f1120h--2025.pdf, items A-E and lines 1-25."""
from io import BytesIO
from decimal import Decimal
import unittest

from pypdf import PdfReader
from taxora.hoa_pdf import review_pdf
from tests.test_form1120h_2025 import inputs


def sample():
    return dict(inputs=inputs(interest="1000", repairs="100", estimated_payments="200"),
                eligibility=dict(type_confirmed="residential", no_private_profit=True, elect_528=True),
                items=[dict(label="Dues", category="assessment_residential", amount="9000"),
                       dict(label="Other", category="nonmember_payment", amount="1000")],
                expenditures="1000", qualifying_expenditures="900", tax_exempt_interest="0",
                identity=dict(name="Synthetic HOA", street="1 Test St", suite="", city="Austin",
                              state="TX", country="US", zip="78701", ein="00-0000000", formed="01/01/2000"))


def equipment():
    first = dict(description="Mower", acquired="2024-05-10", sold="2025-05-10",
                 price="600", depreciation="100", cost="500", selling_expense="50", reported=True)
    return dict(ordinary_only=True, sales=[first, dict(first, description="Pump", price="250", reported=False)])


def credit_sample():
    data = sample()
    data["inputs"].update(tax_credits="30", credit_recapture="15")
    data["credit_rows"] = [dict(form="1118", amount="10", source_id="Foreign tax", reviewed=True),
                           dict(form="3800", amount="20", source_id="GBC", reviewed=True)]
    data["recapture_rows"] = [dict(kind=k, support_form=f, amount="5", source_id=k, reviewed=True)
                              for k, f in (("LIHTC", "8611"), ("QEV", "4255"), ("NMTC", "8874-B"))]
    return data


def passive_activity():
    from taxora.hoa_passive_8810 import WORKSHEET1_DEDUCTIONS, WORKSHEET1_INCOME
    income = dict.fromkeys(WORKSHEET1_INCOME, "0")
    income["gross_receipts"] = "400"
    return dict(activity_id="rental-1", income=income,
                deductions=dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0"),
                prior_unallowed_losses="0", reviewed=True)


class ReviewTests(unittest.TestCase):
    def test_form8810_current_passive_credit_reconciles_into_form3800(self):
        data = sample()
        data["inputs"]["tax_credits"] = "50"
        data["credit_rows"] = [dict(form="3800", amount="50", source_id="Passive GBC", reviewed=True)]
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[passive_activity()],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                          origin_year=2025, amount="50", part_iv_line="1e", reviewed=True)])
        data["form_3800"] = [dict(line="1e", amount="0", applied="50", reviewed=True,
                                  passive="50", passive_allowed="50", passive_report_line="3")]
        data["overpayment"] = dict(credit="0", refund="10")
        from taxora.hoa_pdf import prepare
        prepared = prepare(**data)
        self.assertEqual(prepared["passive_8810"]["line9"], 50)
        self.assertEqual(prepared["business"][0][5], 50)
        self.assertIn("Form 8810", prepared["attachments"])
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 16)
        self.assertTrue(any("Form 8810 Worksheet 1" in page.extract_text() for page in reader.pages))
        self.assertTrue(any("Form 8810 Worksheet 2" in page.extract_text() for page in reader.pages))
        self.assertIn("Form 8810 Worksheet 6", reader.pages[-1].extract_text())
        fields = {key.split(".")[-1]: value.get("/V") for key, value in reader.get_fields().items()
                  if key.startswith("Form8810.")}
        for field, expected in (("f1_1[0]", "Synthetic HOA"), ("f1_2[0]", "00-0000000"),
                                ("f1_3[0]", "400.00"), ("f1_6[0]", "400.00"),
                                ("f1_8[0]", "400.00"), ("f1_10[0]", "50.00"),
                                ("f1_15[0]", "50.00")):
            self.assertEqual(fields[field], expected)

    def test_form8810_rejects_mismatched_worksheet_and_tracks_prior_credit_vintage(self):
        data = sample()
        data["inputs"]["tax_credits"] = "50"
        data["credit_rows"] = [dict(form="3800", amount="50", source_id="Passive GBC", reviewed=True)]
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[passive_activity()],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                          origin_year=2025, amount="50", part_iv_line="1e", reviewed=True)])
        data["form_3800"] = [dict(line="1e", amount="0", applied="50", reviewed=True,
                                  passive="50", passive_allowed="49", passive_report_line="3")]
        from taxora.hoa_pdf import prepare
        with self.assertRaisesRegex(ValueError, "Worksheet 6"):
            prepare(**data)
        data["form_8810"]["credits"][0]["origin_year"] = 2024
        data["form_3800"] = []
        prepared = prepare(**data)
        self.assertEqual(prepared["passive_8810"]["line5b"], 50)
        vintage = prepared["passive_8810"]["allocation"]["vintages"][0]
        self.assertEqual((vintage["origin_year"], vintage["credits"], vintage["allowed"],
                          vintage["unallowed"]), (2024, 50, 50, 0))
        self.assertTrue(any("origin 2024: allowed 50.00, unallowed carryforward 0.00" in row
                            for row in prepared["credit_detail"]))
        data["credit_rows"][0]["amount"] = "49"
        data["inputs"]["tax_credits"] = "49"
        with self.assertRaisesRegex(ValueError, "line 38"):
            prepare(**data)

    def test_prior_passive_credit_bundle_imports_and_remaining_balance_exports(self):
        data = sample()
        data["inputs"]["tax_credits"] = "120"
        data["credit_rows"] = [dict(form="3800", amount="120", source_id="Passive GBC", reviewed=True)]
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[passive_activity()],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                          origin_year=2025, amount="5000", part_iv_line="1e", reviewed=True)],
            credit_carryforward_bundle=dict(
                schema="taxora/hoa-form8810-credit-carryforward/1", source_year=2024,
                target_year=2025, reviewed=True,
                credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                              origin_year=2024, amount="20", part_iv_line="1e",
                              history="50 2024=30", history_changed=True, reviewed=True)]))
        data["form_3800"] = [dict(line="1e", amount="0", applied="119.52", reviewed=True,
                                  passive="5000", passive_allowed="119.52", passive_report_line="3")]
        data["overpayment"] = dict(credit="0", refund="80")
        from taxora.hoa_pdf import prepare
        prepared = prepare(**data)
        result = prepared["passive_8810"]
        self.assertNotIn("Form 3800 history statement for imported passive-credit vintages",
                         prepared["missing_forms"])
        self.assertTrue(any("Form 3800 Part IV 1e" in title for title, _ in prepared["histories"]))
        self.assertEqual((result["line5a"], result["line5b"], result["line6"]), (5000, 20, 5020))
        self.assertEqual(result["line8"], Decimal("4900.00"))
        self.assertEqual(result["allocation"]["vintages"][0]["origin_year"], 2024)
        self.assertEqual({key: prepared["business"][4][key] for key in range(40, 46)}, {
            40: Decimal("20.00"), 41: Decimal("0.48"), 42: Decimal("0.00"),
            43: Decimal("0.48"), 44: Decimal("0.00"), 45: Decimal("0.00")})
        self.assertEqual(prepared["business"][6][162], Decimal("0.00"))
        carryforward = result["credit_carryforward_bundle"]
        self.assertEqual((carryforward["source_year"], carryforward["target_year"]), (2025, 2026))
        self.assertGreater(sum((Decimal(row["amount"]) for row in carryforward["credits"]), Decimal(0)), 0)
        reader = PdfReader(BytesIO(review_pdf(**data)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("Form 8810 reviewed credit carryforward to 2026", text)
        self.assertIn("Original credit 50.00", text)
        self.assertIn("Carryforward changed from original report: Yes", text)
        from copy import deepcopy
        incomplete = deepcopy(data)
        del incomplete["form_8810"]["credit_carryforward_bundle"]["credits"][0]["history"]
        missing_history = prepare(**incomplete)["missing_forms"]
        self.assertTrue(any("history statement" in item for item in missing_history))

    def test_reviewed_form8810_basis_election_flows_to_attached_pdf(self):
        data = sample()
        data["inputs"]["tax_credits"] = "120"
        data["credit_rows"] = [dict(form="3800", amount="120", source_id="Passive GBC", reviewed=True)]
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[passive_activity()],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                          origin_year=2025, amount="500", part_iv_line="1e", reviewed=True)],
            basis_election=dict(activity_id="rental-1", source_line="2", report_line="3", origin_year=2025,
                                property_description="Solar panels on clubhouse",
                                basis_reduction="400", amount="300", entire_interest_disposed=True,
                                fully_taxable_transaction=True, reviewed=True))
        data["form_3800"] = [dict(line="1e", amount="0", applied="120", reviewed=True,
                                  passive="500", passive_allowed="120", passive_report_line="3")]
        data["overpayment"] = dict(credit="0", refund="80")
        from taxora.hoa_pdf import prepare
        prepared = prepare(**data)
        self.assertEqual(prepared["passive_8810"]["line8"], 380)
        self.assertEqual(prepared["passive_8810"]["basis_election"]["remaining_total_credit_carryforward"], 80)
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {key.rsplit(".", 1)[-1]: value.get("/V")
                  for key, value in reader.get_fields().items()}
        self.assertEqual(fields["f1_16[0]"], "rental-1")
        self.assertEqual(fields["f1_19[0]"], "300.00")
        self.assertEqual(fields["c1_1[0]"], "/1")
        part_iii_statement = next(page.extract_text() or "" for page in reader.pages
                                  if "Form 8810 Part III - Basis election carryforward adjustment"
                                  in (page.extract_text() or ""))
        self.assertIn("400.00", part_iii_statement)
        self.assertIn("300.00", part_iii_statement)
        self.assertIn("80.00", part_iii_statement)
        basis_widget = next(widget.get_object() for page in reader.pages for widget in page.get("/Annots", [])
                            if widget.get_object().get("/T") == "c1_1[0]"
                            and widget.get_object().get("/AS") == "/1")
        self.assertIn(b"1.2 4 m 3.2 1.7 l 6.8 6.5 l S", basis_widget["/AP"]["/N"]["/1"].get_object().get_data())

    def test_form8810_worksheets3_and4_reconcile_and_print(self):
        from taxora.hoa_passive_8810 import WORKSHEET1_DEDUCTIONS, WORKSHEET1_INCOME
        data = sample()
        income = dict.fromkeys(WORKSHEET1_INCOME, "0")
        income.update(gross_receipts="100000", schedule_d_gains="1000", form_4797_gains="5000")
        deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        deductions.update(salaries_and_wages="120000", schedule_d_losses="2000",
                          form_4797_losses="2000")
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[
                dict(activity_id="Rental activity", income=income, deductions=deductions,
                     prior_unallowed_losses="0", reviewed=True)],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="Rental activity", source_line="2", report_line="3",
                          origin_year=2025, amount="500", part_iv_line="1e", reviewed=True)])
        data["form_3800"] = [dict(line="1e", amount="0", applied="0", reviewed=True,
                                  passive="500", passive_allowed="0", passive_report_line="3")]
        from taxora.hoa_pdf import prepare
        prepared = prepare(**data)
        loss_sheets = prepared["passive_8810"]["loss_worksheets"]
        self.assertEqual(loss_sheets["worksheet3_unallowed_total"], 18000)
        self.assertEqual(loss_sheets["worksheet4"][0]["form1120_unallowed"], Decimal("17142.86"))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("Form 8810 Worksheet 3 - Allocation of unallowed losses", text)
        self.assertIn("Form 8810 Worksheet 4 - Allowed and unallowed losses", text)
        self.assertIn("17142.86", text)
        self.assertIn("857.14", text)
        self.assertIn("Form 8810 reviewed loss carryforward to 2026", text)
        from taxora.hoa_pdf import review_text
        preview = review_text(**data)
        self.assertEqual(preview["form_8810_loss_carryforward"]["target_year"], 2026)
        self.assertEqual(
            preview["form_8810_loss_carryforward"]["activities"][0]
            ["prior_unallowed_loss_lines"]["salaries_and_wages"], "17142.86")

    def test_form8810_prior_year_loss_bundle_is_applied_in_return_review(self):
        from taxora.hoa_passive_8810 import (WORKSHEET1_DEDUCTIONS, WORKSHEET1_INCOME,
                                             build_loss_carryforward_bundle)
        from taxora.hoa_pdf import prepare
        data = sample()
        income = dict.fromkeys(WORKSHEET1_INCOME, "0")
        income["gross_receipts"] = "100000"
        deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        deductions["salaries_and_wages"] = "120000"
        data["form_8810"] = dict(
            corporation_type="personal_service", net_active_income="0", activities=[
                dict(activity_id="Rental activity", income=income, deductions=deductions,
                     prior_unallowed_losses="0", reviewed=True)],
            nonpassive_credits="0", disposition_loss="0", reviewed=True,
            credits=[dict(activity_id="Rental activity", source_line="2", report_line="3",
                          origin_year=2025, amount="500", part_iv_line="1e", reviewed=True)])
        bundle = build_loss_carryforward_bundle(
            {"worksheet4": [{"activity_id": "Rental activity",
                             "form1120_deductions": [{"source": "salaries_and_wages",
                                                      "unallowed": "1000"}],
                             "schedule_d": {"unallowed": "0"},
                             "form4797": {"unallowed": "0"},
                             "unallowed_total": "1000"}]}, source_year=2024)
        data["form_8810"]["loss_carryforward_bundle"] = bundle
        data["form_3800"] = [dict(line="1e", amount="0", applied="0", reviewed=True,
                                  passive="500", passive_allowed="0", passive_report_line="3")]
        result = prepare(**data)
        worksheet = result["passive_8810"]["worksheets"]
        self.assertEqual(worksheet["totals"]["line1c"], Decimal("1000.00"))
        self.assertEqual(worksheet["activities"][0]["prior_unallowed_loss_lines"]
                         ["salaries_and_wages"], Decimal("1000.00"))
        self.assertNotIn("prior_unallowed_loss_lines", data["form_8810"]["activities"][0])

    def test_credit_review_rejects_overclaim_and_ambiguous_source(self):
        data = credit_sample()
        data["credit_rows"][0]["source_id"] = "Ref|2"
        with self.assertRaisesRegex(ValueError, "printable"):
            review_pdf(**data)
        data = credit_sample()
        data["credit_rows"][0]["amount"] = "221"
        data["inputs"]["tax_credits"] = "241"
        with self.assertRaisesRegex(ValueError, "exceed"):
            review_pdf(**data)

    def test_credit_review(self):
        # references/federal/irs/2025/i1120h--2025.pdf p. 7. 240 - 30 + 15 - 200 = 25.
        from taxora.hoa_pdf import review_text
        data = credit_sample()
        text = review_text(**data)
        self.assertFalse(text["ready_for_review"])
        trace = text["trace"]["line20"]
        self.assertEqual(trace["operation"], "tax")
        self.assertIn("irs-1120h-2025-form", trace["sources"])
        source = text["sources"]["irs-1120h-2025-form"]
        self.assertEqual(source["tax_year"], 2025)
        self.assertEqual(len(source["sha256"]), 64)
        self.assertEqual(text["lines"]["24"], "25.00")
        self.assertIn("Attach Form 1118", str(text["open_items"]))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = reader.get_form_text_fields()
        self.assertEqual(fields["f1_37[0]"], "30.00")
        self.assertEqual(fields["f1_38[0]"], "225.00")
        for kind in ("LIHTC", "NMTC", "QEV"):
            self.assertIn(f"{kind} recapture 5.00", reader.pages[0].extract_text())
        self.assertIn("Form 8874-B", reader.pages[-1].extract_text())

    def test_computed_form1118_credit_ties_to_hoa_line21(self):
        from tests.test_form1118 import empty_schedule_k
        data = credit_sample()
        data["credit_rows"] = [row for row in data["credit_rows"] if row["form"] != "1118"]
        data["form_1118"] = {
            "tax_year": 2025, "reviewed": True, "us_tax_liability": "240",
            "categories": [{
                "code": "PAS", "schedule_a_line17": "50", "taxes_paid_accrued": "10",
                "taxes_suspended_909": "0", "taxes_deemed_paid": "0", "schedule_g_reductions": "0",
                "high_tax_reclass": "0", "carrybacks_carryovers": "0", "worldwide_taxable_income": "500",
                "line8b_adjustment": "0", "limitation_increase_960c": "0", "schedule_j_required": False,
                "source_id": "hoa-pas-2025", "reviewed": True}],
            "boycott_reduction": "0", "boycott_reviewed": True, "boycott_source_id": "hoa-boycott-review",
        }
        data["form_1118"]["categories"][0]["schedule_k"] = empty_schedule_k("PAS")
        from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS
        foreign_income = dict.fromkeys(INCOME_COLUMNS, "0")
        foreign_income["sales"] = "61"
        data["form_1118"]["schedule_a_rows"] = [{
            "category": "PAS", "foreign_taxpayer_id": "Unrelated code", "country_code": "CA",
            "currency_gain_code": None, "currency_loss_code": None, "income": foreign_income,
            "deductions": dict.fromkeys(DEDUCTION_COLUMNS, "0"),
            "apportioned_deductions": "11", "net_operating_loss_deduction": "0",
            "source_id": "foreign-sales-ledger", "reviewed": True,
        }]
        from tests.test_form1118_schedule_h_assets import group as h_group
        data["form_1118"]["schedule_h_assets"] = {
            "tax_year": 2025, "reviewed": True, "asset_value_method": "tax_book",
            "nonfinancial_asset_total": "1000", "nonfinancial_related_party_assets": "0",
            "nonfinancial_specific_assets": "0", "nonfinancial_excluded_assets": "0",
            "financial_asset_total": "0", "financial_related_party_assets": "0",
            "financial_specific_assets": "0", "financial_excluded_assets": "0",
            "interest_nonfinancial_total": "0", "interest_nonfinancial_related_party": "0",
            "interest_nonfinancial_specific": "0", "interest_financial_total": "0",
            "interest_financial_related_party": "0", "interest_financial_specific": "0",
            "stewardship_deductions": "20", "industrial_investor_damages": "0",
            "other_asset_based_deductions": "0",
            "groups": [h_group("PAS", "100", "400"), h_group("US", "100", "400")],
            "source_id": "hoa-schedule-h-assets-2025",
        }
        from tests.test_form1118_schedule_h_part_iii import request as h_part_iii_request
        data["form_1118"]["schedule_h_part_iii"] = h_part_iii_request()
        data["form_1118"]["schedule_h_part_iii"]["statutory_categories"] = ["PAS"]
        data["form_1118"]["schedule_h_part_iii"]["claims"][0]["expense"] = "1"
        data["form_1118"]["schedule_h_part_iii"]["claims"][0]["gross_income_by_group"] = {
            "PAS": "1", "US": "0"}
        data["form_1118"]["schedule_h_part_iii"]["claims"].append({
            "claim_id": "officer-comp-hoa", "claim_type": "officers_compensation",
            "income_class": "all gross income supported by officer services",
            "expense": "2", "gross_income_by_group": {"PAS": "1", "US": "0"},
            "section_245a_gross_income_by_group": {"PAS": "0", "US": "0"},
            "reasonable_method_reviewed": True, "source_id": "hoa-payroll-ledger",
            "gross_income_source_id": "hoa-gross-income-source", "reviewed": True,
        })
        from taxora.hoa_pdf import prepare, review_pdf, review_text
        prepared = prepare(**data)
        self.assertEqual(prepared["foreign_credit"]["part_iii_line10"], 10)
        self.assertEqual(prepared["foreign_credit"]["schedule_a"]["categories"]["PAS"]["line17"], 50)
        self.assertEqual(prepared["foreign_credit"]["schedule_h_assets"]
                         ["foreign_deductions_by_category"]["PAS"], 8)
        self.assertEqual(prepared["foreign_credit"]["schedule_h_part_iii"]
                         ["foreign_deductions_by_category"]["PAS"], 3)
        self.assertEqual(prepared["foreign_credit"]["categories"][0]["line8b"], -4)
        self.assertIn("Foreign tax credit (Form 1118) 10.00", prepared["credit_detail"])
        text = review_text(**data)
        self.assertTrue(any("Attach Form 1118" in item for item in text["open_items"]))
        self.assertTrue(any("Form 1118 Schedule A PAS Unrelated code CA: line 12 61.00" in line
                            for line in text["text"].splitlines()))
        self.assertEqual(text["form_1118_schedule_k_carryforward"]["PAS"]["target_year"], 2026)
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        self.assertTrue(any("line 14 credit 10.00" in page.extract_text() for page in pdf.pages))
        self.assertTrue(any("Form 1118 Schedule A - source and deduction detail" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("Form 1118 Schedule K - Foreign tax carryover workpaper" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("Form 1118 Schedule H Part II - asset apportionment" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("DRAFT - NOT FOR FILING - SCHEDULE H PART II" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("DRAFT - NOT FOR FILING - SCHEDULE H PART III" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("officer compensation" in page.extract_text()
                            and "officer-comp-hoa" in page.extract_text() for page in pdf.pages))
        schedule_h_iii_page = next(page for page in pdf.pages
                                   if "DRAFT - NOT FOR FILING - SCHEDULE H PART III" in page.extract_text())
        page_fields = schedule_h_iii_page.extract_text()
        self.assertIn("3.00", page_fields)
        self.assertTrue(any("U.S. source residual non-245A allocation 8.00" in page.extract_text()
                            for page in pdf.pages))

        data["credit_rows"][0]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "reviewed"):
            review_pdf(**data)

    def test_long_held_equipment_cross_form_transfer(self):
        # references/federal/irs/2025/f4797--2025.pdf lines 19–25b, 30–32, 6–9, 12–13, 17
        # and f1120sd--2025.pdf lines 11, 15–18. 900 - (500 + 50 - 100) = 450.
        # 100 recovered, 350 less 200 loss and 40 prior losses = 110 capital.
        data = sample()
        form = equipment()
        for sale in form["sales"]:
            sale["acquired"] = "2024-05-09"
        form["sales"][0]["price"] = "900"
        form["prior_1231_losses"] = "40"
        data["form_4797"] = form
        data["items"][1]["amount"] = "550"
        data["items"].append(dict(label="Mower", category="equipment_gain", amount="450"))
        data["inputs"].update(interest="550", gain_4797="140", capital_gain="110", estimated_payments="0")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(k.split(".")[0], k.split(".")[-1]): v.get("/V")
                  for k, v in reader.get_fields().items()}
        for page, values in ((1, {12:-200, 37:350, 38:150, 39:40, 40:110, 70:40, 71:100, 75:140}),
                             (2, {13:900, 17:550, 21:100, 25:450, 29:450, 33:100, 37:100,
                                  97:450, 98:100, 99:350})):
            for field, expected in values.items():
                self.assertEqual(fields["Form4797", f"f{page}_{field}[0]"], f"{expected}.00")
        self.assertEqual(fields["ScheduleD", "f1_37[0]"], "110.00")
        self.assertEqual(fields["ScheduleD", "f1_44[0]"], "110.00")
        data["schedule_d"] = dict(short_proceeds="10", short_basis="60", long_proceeds="0",
                                  long_basis="0", distributions="0", direct_only=True)
        data["inputs"]["capital_gain"] = "60"
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(next(v["/V"] for k, v in reader.get_fields().items()
                              if k.startswith("ScheduleD.") and k.endswith("f1_44[0]")), "60.00")

    def test_long_held_loss_and_recapture_limits(self):
        from taxora.corporate_4797 import compute
        form = equipment()
        form["prior_1231_losses"] = "0"
        for sale in form["sales"]:
            sale["acquired"] = "2023-01-01"
        # 150 gain, 100 recapture, 50 residual less 200 loss = (150) line 11.
        result = compute(form)
        self.assertEqual((result.first[69], result.ordinary, result.capital), (150, -50, 0))
        form["sales"][1]["price"] = "470"
        # Second gain 20, fully recaptured. Prior loss limited to remaining 50.
        form["prior_1231_losses"] = "90"
        result = compute(form)
        self.assertEqual((result.second[38], result.first[70], result.ordinary, result.capital),
                         (20, 50, 170, 0))
        form["prior_1231_losses"] = "-1"
        with self.assertRaisesRegex(ValueError, "1231"):
            compute(form)

    def test_equipment_attachment(self):
        # references/federal/irs/2025/f4797--2025.pdf lines 1a, 10 and 17,
        # i1120h--2025.pdf p. 6 line 6. 600+100-550=150, 250+100-550=-200.
        data = sample()
        data["inputs"].update(interest="850", gain_4797="-50", estimated_payments="0")
        data["form_4797"] = equipment()
        with self.assertRaisesRegex(ValueError, "equipment gains"):
            review_pdf(**data)
        data["items"][1]["amount"] = "850"
        data["items"].append(dict(label="Mower", category="equipment_gain", amount="150"))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()
                  if k.startswith("Form4797.")}
        for number, expected in {3:"600.00", 41:"Mower", 42:"05/10/2024", 46:"550.00",
                                 47:"150.00", 54:"-200.00", 75:"-50.00"}.items():
            self.assertEqual(fields[f"f1_{number}[0]"], expected)
        data["inputs"]["gain_4797"] = "150"
        with self.assertRaisesRegex(ValueError, "line 17"):
            review_pdf(**data)

    def test_equipment_rejects_unsupported_sales(self):
        from taxora.corporate_4797 import compute
        for changes in (dict(acquired="2024-05-09"), dict(sold="2026-01-01"), dict(price="-1"),
                        dict(depreciation="501"), dict(reported="no"), dict(sold="2025-02-30")):
            form = equipment()
            form["sales"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compute(form)
    def test_ratios_alone_do_not_establish_eligibility(self):
        # i1120h--2025.pdf p. 2. Even with 9000/10000 = 90% and 900/1000 = 90%.
        data = sample()
        confirmed = data.pop("eligibility")
        for case in (None, dict(confirmed, type_confirmed="timeshare"),
                     dict(confirmed, no_private_profit=False), dict(confirmed, elect_528="yes")):
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "eligibility"):
                review_pdf(**data, eligibility=case)

    def test_schedule_d_attachment(self):
        # f1120sd--2025.pdf: -50 short + 120 long + 30 distributed = 100.
        data = sample()
        data["inputs"].update(interest="900", capital_gain="100")
        data["schedule_d"] = dict(short_proceeds="200", short_basis="250", long_proceeds="420",
                                  long_basis="300", distributions="30", direct_only=True)
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 2)
        self.assertIn("Capital Gains and Losses", reader.pages[1].extract_text())
        pages = [{a.get_object()["/T"]: a.get_object().get("/V") for a in p["/Annots"]}
                 for p in reader.pages]
        self.assertEqual(pages[0]["f1_21[0]"], "100.00")
        self.assertEqual(pages[1]["f1_21[0]"], "-50.00")
        self.assertEqual(pages[1]["f1_44[0]"], "100.00")
        self.assertEqual(pages[1]["c1_1[1]"], "/No")
        data["schedule_d"]["long_basis"] = "300.01"
        with self.assertRaisesRegex(ValueError, "line 5"):
            review_pdf(**data)
        data["schedule_d"]["direct_only"] = False
        with self.assertRaisesRegex(ValueError, "8949"):
            review_pdf(**data)

    def test_backup_withholding_prints_and_reconciles(self):
        # i1120h--2025.pdf p. 8. Tax 240 less 200 + 10 + 5 + 12.34 leaves 12.66.
        data = sample()
        data["inputs"].update(prior_overpayment="10", extension_payment="5", backup_withholding="12.34")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = reader.get_form_text_fields()
        self.assertEqual(fields["f1_45[0]"], "227.34")
        self.assertEqual(fields["f1_46[0]"], "12.66")
        text = reader.pages[0].extract_text()
        self.assertIn("Backup Withholding", text)
        self.assertIn("12.34", text)

    def test_statements_reconcile_and_print(self):
        data = sample()
        data["inputs"].update(interest="900", other_income="100", other_deductions="50")
        data["statements"] = {
            "7": [{"type": "Pool passes", "amount": "70.01"}, {"type": "Keys (lost)", "amount": "29.99"}],
            "15": [{"type": "Pool supplies", "amount": "50"}],
        }
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 3)
        # (1000 - 100 - 50 - 100) * .30 - 200 = 25
        self.assertEqual(reader.get_form_text_fields()["f1_46[0]"], "25.00")
        for page, strings in zip(reader.pages[1:], [("Pool passes", "Keys (lost)", "100.00"),
                                                   ("Pool supplies", "50.00")]):
            for label in (*strings, "Synthetic HOA", "00-0000000", "DRAFT"):
                self.assertIn(label, page.extract_text())
        data["statements"]["7"][0]["amount"] = "70"
        with self.assertRaisesRegex(ValueError, "line 7"):
            review_pdf(**data)

    def test_missing_and_unsupported_attachments_block(self):
        data = sample()
        data["inputs"]["other_deductions"] = "1"
        with self.assertRaisesRegex(ValueError, "line 15"):
            review_pdf(**data)
        data["statements"] = {"15": [{"type": "Supplies", "amount": "1"}]}
        data["inputs"]["depreciation"] = "10"
        with self.assertRaisesRegex(ValueError, "diagnostics"):
            review_pdf(**data)

    def test_statement_continuation(self):
        data = sample()
        data["inputs"]["other_deductions"] = "55"
        data["statements"] = {"15": [{"type": f"Charge {i}", "amount": "1"} for i in range(55)]}
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertIn("Charge 54", reader.pages[2].extract_text())
        self.assertIn("55.00", reader.pages[2].extract_text())

    def test_refund_instructions(self):
        from hashlib import sha256
        from taxora.hoa_pdf import FORM
        source = FORM.with_name("i1120h--2025.pdf")
        self.assertEqual(sha256(source.read_bytes()).hexdigest(),
                         "7d858eda25a2ffba81ebb9f2c1d03b101090bf3c215c8bf1359e6d9230d4428c")

    def test_refund_split(self):
        data = sample()
        data["inputs"]["estimated_payments"] = "500"
        # 500 paid less 240 tax leaves 260. Credit 60 and refund 200.
        with self.assertRaisesRegex(ValueError, "26"):
            review_pdf(**data)
        bank = dict(routing="011000015", account="00A-123", kind="savings",
                    domestic_institution=True, ein_received=True)
        split = dict(credit="60", refund="200", deposit=bank)
        def fields(direction):
            pdf = PdfReader(BytesIO(review_pdf(**data, overpayment=direction)))
            return {k.split(".")[-1]: v.get("/V") for k, v in pdf.get_fields().items()}
        result = fields(split)
        reader = PdfReader(BytesIO(review_pdf(**data, overpayment=split)))
        selected = {a["/T"]: a for ref in reader.pages[0]["/Annots"]
                    if (a := ref.get_object()).get("/AS") == "/2"}
        for key in ("c1_5[1]", "c1_11[1]"):
            appearance = selected[key]["/AP"]["/N"]["/2"].get_data()
            self.assertIn(b" l S", appearance)
            self.assertNotIn(b"Tf", appearance)
        for field, expected in {"f1_47":"260.00", "f1_48":"60.00", "f1_49":"200.00",
                                "f1_51":"011000015", "c1_11":"/2", "f1_52":"00A-123"}.items():
            self.assertEqual(result[field + ("[1]" if field == "c1_11" else "[0]")], expected)
        self.assertEqual(fields(dict(credit="260", refund="0"))["f1_48[0]"], "260.00")
        self.assertEqual(fields(dict(credit="0", refund="260"))["f1_49[0]"], "260.00")
        for bad in (dict(split, credit="59.99"), dict(split, credit="-1", refund="261"),
                    dict(split, credit="260", refund="0")):
            with self.assertRaises(ValueError):
                fields(bad)
        for change in (dict(routing="130000000"), dict(account="1"*18), dict(kind="both"),
                       dict(ein_received=False), dict(domestic_institution=False), dict(account="----")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                fields(dict(split, deposit=dict(bank, **change)))

    def test_official_fields(self):
        reader = PdfReader(BytesIO(review_pdf(**sample())))
        fields = {k.split(".")[-1]: v.get("/V") for k, v in reader.get_fields().items()}
        self.assertEqual(fields["c1_5[1]"], "/2")
        self.assertIn("DRAFT", fields["f1_04[0]"])
        # (1000 - 100 - 100) x 30% = 240, less 200 paid = 40 due.
        for i, value in {13:9000, 14:900, 15:1000, 18:1000, 24:1000, 26:100,
                         35:800, 36:240, 38:240, 40:200, 45:200, 46:40, 47:0}.items():
            self.assertEqual(fields[f"f1_{i:02}[0]"], f"{value}.00")

    def test_mismatched_income(self):
        data = sample()
        data["inputs"]["interest"] = "999"
        with self.assertRaisesRegex(ValueError, "line 8"):
            review_pdf(**data)
