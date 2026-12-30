"""2025 Form 1120-H, references/federal/irs/2025/f1120h--2025.pdf."""
from io import BytesIO
from decimal import Decimal
import unittest

from pypdf import PdfReader
from taxora.storage import VersionConflict
from taxora.ui_session import ReturnSession, ConflictingFieldsError
from tests.test_hoa_pdf import passive_activity, sample
from tests.test_ui_session import snapshot


class SavedHoaTests(unittest.TestCase):
    def test_form1118_limitation_workpaper_survives_save_and_reopen(self):
        from tests.test_form1118 import empty_schedule_k
        data = sample()
        data["inputs"]["tax_credits"] = "10"
        data["form_1118"] = {
            "tax_year": 2025, "reviewed": True, "us_tax_liability": "240",
            "categories": [{
                "code": "PAS", "schedule_a_line17": "50", "taxes_paid_accrued": "10",
                "taxes_suspended_909": "0", "taxes_deemed_paid": "0", "schedule_g_reductions": "0",
                "high_tax_reclass": "0", "carrybacks_carryovers": "0", "worldwide_taxable_income": "500",
                "line8b_adjustment": "0", "limitation_increase_960c": "0", "schedule_j_required": False,
                "source_id": "saved-hoa-pas", "reviewed": True}],
            "boycott_reduction": "0", "boycott_reviewed": True, "boycott_source_id": "saved-boycott-review",
        }
        data["form_1118"]["categories"][0]["schedule_k"] = empty_schedule_k("PAS")
        from taxora.form1118_schedule_a import DEDUCTION_COLUMNS, INCOME_COLUMNS
        foreign_income = dict.fromkeys(INCOME_COLUMNS, "0")
        foreign_income["sales"] = "50"
        data["form_1118"]["schedule_a_rows"] = [{
            "category": "PAS", "foreign_taxpayer_id": "Unrelated code", "country_code": "CA",
            "currency_gain_code": None, "currency_loss_code": None, "income": foreign_income,
            "deductions": dict.fromkeys(DEDUCTION_COLUMNS, "0"),
            "apportioned_deductions": "0", "net_operating_loss_deduction": "0",
            "source_id": "foreign-sales-ledger", "reviewed": True,
        }]
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        review = saved["data"]["hoa_review"]
        self.assertEqual(review["form_1118"], data["form_1118"])
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        self.assertTrue(any("Part III line 10 foreign tax credit 10.00" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("Form 1118 Schedule A - source and deduction detail" in page.extract_text()
                            for page in pdf.pages))

    def test_form8611_workpaper_survives_save_and_reopen(self):
        from tests.test_hoa_form8611 import workpaper
        data = sample()
        data["inputs"]["credit_recapture"] = "79.82"
        data["form_8611"] = [workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                       interest="0")]
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        review = saved["data"]["hoa_review"]
        self.assertEqual(review["form_8611"], data["form_8611"])
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        self.assertEqual(len(pdf.pages), 3)

    def test_form8810_workpaper_survives_save_and_reopen(self):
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
                                fully_taxable_transaction=True, reviewed=True),
            credit_carryforward_bundle=dict(
                schema="taxora/hoa-form8810-credit-carryforward/1", source_year=2024,
                target_year=2025, reviewed=True,
                credits=[dict(activity_id="rental-1", source_line="2", report_line="3",
                              origin_year=2024, amount="50", part_iv_line="1e",
                              history="100 2024=50", reviewed=True)]))
        data["form_3800"] = [dict(line="1e", amount="0", applied="109.09", reviewed=True,
                                  passive="500", passive_allowed="109.09", passive_report_line="3")]
        data["overpayment"] = dict(credit="0", refund="80")
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        ticket = self.session.begin_save()
        saved = snapshot(ticket.data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        review = saved["data"]["hoa_review"]
        self.assertEqual(review["form_8810"], data["form_8810"])
        self.assertEqual(review["form_3800"], data["form_3800"])
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        self.assertEqual(len(pdf.pages), 19)
        self.assertTrue(any("Form 8810 reviewed credit carryforward to 2026" in page.extract_text()
                            for page in pdf.pages))
        self.assertTrue(any("Original credit 100.00" in page.extract_text() for page in pdf.pages))
        fields = {key.rsplit(".", 1)[-1]: value.get("/V") for key, value in pdf.get_fields().items()}
        self.assertEqual(fields["f1_19[0]"], "300.00")
        self.assertEqual(fields["c1_1[0]"], "/1")

    def test_fuel_activities_survive_reopening(self):
        from tests.test_hoa_4136 import fuel_sample
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="7",
            aviation_gallons="10", aviation_cost="25.00", aviation_use_type="2",
            aviation_export_gallons="10", aviation_export_cost="25.00",
            aviation_lust_gallons="100", aviation_lust_cost="30.00",
            aviation_commercial_gallons="100", aviation_commercial_cost="50.00",
            export_gas_gallons="10", export_gas_cost="6.00",
            export_diesel_gallons="10", export_diesel_cost="6.00")
        data["form_4136"]["activities"][0].update(
            kerosene_gallons="10", kerosene_cost="6.00", kerosene_use_type="8")
        data["form_4136"]["activities"][0].update(
            kerosene_044_gallons="10", kerosene_044_cost="6.00",
            kerosene_219_gallons="10", kerosene_219_cost="6.00")
        data["form_4136"]["activities"][0].update(
            kerosene_farm_gallons="10", kerosene_farm_cost="6.00",
            kerosene_bus_gallons="10", kerosene_bus_cost="6.00",
            kerosene_export_gallons="10", kerosene_export_cost="6.00")
        for fuel, use_type in (("aviation_kerosene_commercial_200", None),
                               ("aviation_kerosene_commercial_175", None),
                               ("aviation_kerosene_noncommercial_243", "9"),
                               ("aviation_kerosene_noncommercial_218", "10"),
                               ("aviation_kerosene_lust", None)):
            data["form_4136"]["activities"][0][fuel + "_gallons"] = "10"
            data["form_4136"]["activities"][0][fuel + "_cost"] = "6.00"
            if use_type:
                data["form_4136"]["activities"][0][fuel + "_use_type"] = use_type
        data["form_4136"]["activities"][0].update(
            diesel_water_gallons="10", diesel_water_cost="6.00", diesel_water_use_type="2",
            diesel_water_export_gallons="10", diesel_water_export_cost="6.00",
            diesel_water_blender_gallons="10", diesel_water_blender_cost="6.00",
            export_dyed_diesel_gallons="10", export_dyed_diesel_cost="6.00",
            export_gasoline_blendstock_gallons="10", export_gasoline_blendstock_cost="6.00",
            export_dyed_kerosene_gallons="10", export_dyed_kerosene_cost="6.00")
        data["form_4136"]["gas_bus_use_reviewed"] = True
        data["form_4136"]["aviation_use_reviewed"] = True
        data["form_4136"]["aviation_export_reviewed"] = True
        data["form_4136"]["aviation_lust_reviewed"] = True
        data["form_4136"]["aviation_commercial_reviewed"] = True
        data["form_4136"]["kerosene_use_reviewed"] = True
        data["form_4136"]["kerosene_offhighway_reviewed"] = True
        data["form_4136"]["kerosene_bus_use_reviewed"] = True
        data["form_4136"]["farm_use_reviewed"] = True
        data["form_4136"]["kerosene_commercial_aviation_reviewed"] = True
        data["form_4136"]["kerosene_noncommercial_aviation_reviewed"] = True
        data["form_4136"]["kerosene_aviation_lust_reviewed"] = True
        data["form_4136"]["diesel_water_use_reviewed"] = True
        data["form_4136"]["diesel_water_export_reviewed"] = True
        data["form_4136"]["diesel_water_blending_reviewed"] = True
        data["form_4136"]["diesel_water_blender_registration"] = "1234567890"
        data["form_4136"]["dyed_fuel_export_reviewed"] = True
        data["form_4136"]["exported_fuel_reviewed"] = True
        data["form_4136"].update(card_issuer_registration="1234567890",
                                 card_issuer_eligibility_reviewed=True,
                                 card_issuer_diesel_gallons="100",
                                 card_issuer_diesel_cost="244.00")
        from tests.test_form4136_vendor import sale
        data["form_4136"].update(
            ultimate_vendor_sales_reviewed=True,
            ultimate_vendor_claims=[sale("6a", sale_id="GOV-DIESEL-1", gallons="100", cost="244.00")])
        data["form_4136"]["activities"][0].update(
            alternative_lpg_quantity="100", alternative_lpg_unit="gallons",
            alternative_lpg_cost="135.30", alternative_fuel_use_type="5")
        data["form_4136"]["alternative_fuel_use_reviewed"] = True
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["activities"][1]["diesel_use_type"] = "8"
        data["form_4136"]["diesel_type8_use_reviewed"] = True
        from taxora.form4136 import compute as compute_fuel
        expected_fuel = compute_fuel(data["form_4136"])[0]["total"]
        data["inputs"]["fuel_credit"] = str(expected_fuel)
        data["overpayment"] = dict(credit="0", refund=str(expected_fuel - Decimal("40.00")))
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        from taxora.hoa_pdf import review_text
        trace_before = review_text(**data)["trace"]["line20"]
        trace_after = review_text(inputs=reopened.inputs, **saved["data"]["hoa_review"])["trace"]["line20"]
        self.assertEqual(trace_after, trace_before)
        self.assertEqual(trace_after["sources"], ["irs-1120h-2025-form", "irs-1120h-2025-instructions"])
        self.assertEqual(pdf.get_form_text_fields()["f1_49[0]"], str(expected_fuel - Decimal("40.00")))
        self.assertEqual(len(pdf.pages), 15)
        schedule_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                             if key.startswith("Form4136A2.") and key.endswith("f1_63[0]"))
        self.assertEqual(schedule_type, "8")
        fishing_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                            if key.startswith("Form4136A1.") and key.endswith("f1_16[0]"))
        self.assertEqual(fishing_type, "7")
        aviation_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                             if key.startswith("Form4136A1.") and key.endswith("f1_39[0]"))
        self.assertEqual(aviation_type, "2")
        export_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                              if key.startswith("Form4136A1.") and key.endswith("f1_49[0]"))
        self.assertEqual(export_gallons, "10")
        lust_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                            if key.startswith("Form4136A1.") and key.endswith("f1_57[0]"))
        self.assertEqual(lust_gallons, "100")
        commercial_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                                  if key.startswith("Form4136A1.") and key.endswith("f1_33[0]"))
        self.assertEqual(commercial_gallons, "100")
        export_gas_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                                  if key.startswith("Form4136A1.") and key.endswith("f1_25[0]"))
        self.assertEqual(export_gas_gallons, "10")
        export_diesel_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                                     if key.startswith("Form4136A1.") and key.endswith("f1_92[0]"))
        self.assertEqual(export_diesel_gallons, "10")
        alt_fuel_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                                if key.startswith("Form4136A1.") and key.endswith("f3_31[0]"))
        self.assertEqual(alt_fuel_gallons, "74")
        for field in ("f1_100[0]", "f1_103[0]", "f1_111[0]", "f1_119[0]", "f1_127[0]", "f1_135[0]"):
            gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                           if key.startswith("Form4136A1.") and key.endswith(field))
            self.assertEqual(gallons, "10")
        kerosene_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                             if key.startswith("Form4136A1.") and key.endswith("f1_98[0]"))
        self.assertEqual(kerosene_type, "8")
        for field in ("f2_3[0]", "f2_11[0]", "f2_19[0]", "f2_27[0]", "f2_35[0]"):
            gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                           if key.startswith("Form4136A1.") and key.endswith(field))
            self.assertEqual(gallons, "10")
        for field in ("f4_3[0]", "f4_11[0]", "f4_19[0]", "f4_33[0]"):
            gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                           if key.startswith("Form4136A1.") and key.endswith(field))
            self.assertEqual(gallons, "10")
        line16a_gallons = next(value.get("/V") for key, value in pdf.get_fields().items()
                               if key.startswith("Form4136A1.") and key.endswith("f4_26[0]"))
        self.assertEqual(line16a_gallons, "20")
        blender_registration = next(value.get("/V") for key, value in pdf.get_fields().items()
                                    if key.startswith("Form4136A1.") and key.endswith("f4_17[0]"))
        self.assertEqual(blender_registration, "1234567890")
        self.assertEqual(saved["data"]["hoa_review"]["form_4136"]["card_issuer_registration"], "1234567890")
        self.assertIn("24.30", pdf.pages[4].extract_text())
        self.assertEqual(saved["data"]["hoa_review"]["form_4136"]["ultimate_vendor_claims"][0]["line"], "6a")
        self.assertIn("123456789", pdf.pages[-1].extract_text())
        self.assertTrue(any("at least 14% water" in page.extract_text() for page in pdf.pages))

    def test_special_diesel_use_attestation_survives_reopening(self):
        from tests.test_hoa_4136 import fuel_sample
        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "14"
        data["form_4136"]["diesel_other_use_reviewed"] = True
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["inputs"]["fuel_credit"] = "66.90"
        data["overpayment"] = dict(credit="0", refund="26.90")
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        schedule_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                             if key.startswith("Form4136A2.") and key.endswith("f1_63[0]"))
        self.assertEqual(schedule_type, "14")

    def test_special_gasoline_use_attestation_survives_reopening(self):
        from tests.test_hoa_4136 import fuel_sample
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="14")
        data["form_4136"]["gas_other_use_reviewed"] = True
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["inputs"]["fuel_credit"] = "68.73"
        data["overpayment"] = dict(credit="0", refund="28.73")
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        schedule_type = next(value.get("/V") for key, value in pdf.get_fields().items()
                             if key.startswith("Form4136A1.") and key.endswith("f1_16[0]"))
        self.assertEqual(schedule_type, "14")

    def test_access_credit_reopens_without_duplicate_credit_entry(self):
        from tests.test_hoa_8826 import access_sample
        data = access_sample()
        del data["credit_rows"], data["form_3800"]
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        keys = {k.split(".")[0] for k in pdf.get_fields()}
        self.assertTrue({"Form3800", "Form8826"} <= keys)
        self.assertEqual(pdf.get_form_text_fields()["f1_46[0]"], "139.75")
    def test_credit_support_reopens_and_checks_changed_totals(self):
        from tests.test_hoa_pdf import credit_sample
        data = credit_sample()
        data["form_3800"] = [dict(line="1e", amount="20", applied="20", reviewed=True)]
        base = dict(inputs=data["inputs"], form="1120-H")
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(base, year=2025))
        self.session.set_hoa_review(data)
        saved = snapshot(self.session.begin_save().data, 2, 2025)
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        self.assertIn("Form 3800 attached", pdf.pages[-1].extract_text())
        self.assertEqual(len(pdf.pages), 11)
        reopened.edit_input("credit_recapture", "12")
        ticket = reopened.begin_save()
        reopened.acknowledge(ticket, snapshot(ticket.data, 3, 2025))
        with self.assertRaisesRegex(ValueError, "recapture rows total"):
            reopened.hoa_pdf()

    def test_desktop_export_from_reopened_client(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from taxora.storage import ClientStore
        try:
            from taxora.ui.app import TaxoraApp, _calculation_record
        except ImportError as exc:
            self.skipTest(f"tkinter unavailable: {exc}")

        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.taxora"
            with ClientStore.create(path, client_number="SYN-001", client_code="HOA",
                                    display_name="Synthetic HOA", entity_type="Homeowners association") as store:
                first = store.save_draft(2025, self.base, expected_revision=0)
                self.session.load(path, 2025, "1120-H", first)
                self.session.set_hoa_review(self.data)
                ticket = self.session.begin_save()
                ticket.data["_calculation"] = _calculation_record(2025, "1120-H", ticket.data)
                store.save_draft(2025, ticket.data, expected_revision=ticket.expected_revision)
            app = TaxoraApp.__new__(TaxoraApp)
            app.root = None
            app.session = ReturnSession()
            with ClientStore(path) as store:
                app.session.load(path, 2025, "1120-H", store.get_draft(2025))
            out = Path(folder) / "draft.pdf"
            with patch("taxora.ui.app.filedialog.asksaveasfilename", return_value=str(out)), \
                    patch.object(app, "_set_status"), patch("taxora.ui.app.messagebox.showerror") as errors:
                app._export_hoa_review()
                errors.assert_not_called()
            self.assertEqual(PdfReader(out).get_form_text_fields()["f1_46[0]"], "40.00")

    def setUp(self):
        self.data = sample()
        self.session = ReturnSession()
        self.base = {"inputs": self.data["inputs"], "form": "1120-H"}
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(self.base, year=2025))

    def test_depreciation_inventory_survives_save_and_reopen(self):
        from tests.test_hoa_4562 import inventory
        self.data["inputs"].update(depreciation="552", estimated_payments="0")
        self.data["form_4562"] = inventory()
        self.session.load("synthetic.taxora", 2025, "1120-H", snapshot(self.base, year=2025))
        self.session.set_hoa_review(self.data)
        ticket = self.session.begin_save()
        reopened = ReturnSession()
        reopened.load("synthetic.taxora", 2025, "1120-H", snapshot(ticket.data, 2, 2025))
        pdf = PdfReader(BytesIO(reopened.hoa_pdf()))
        # i1120h--2025.pdf p. 7. (1000 - 100 - 552 - 100) * 30% = 74.40.
        fields = pdf.get_fields()
        for prefix, key, value in (("Form4562", "f2_2[0]", "552.00"), ("topmostSubform", "f1_46[0]", "74.40")):
            self.assertEqual(next(v["/V"] for k, v in fields.items()
                                  if k.startswith(prefix) and k.endswith(key)), value)

    def test_save_reload_and_recalculate(self):
        self.session.set_hoa_review(self.data)
        with self.assertRaises(ValueError):
            self.session.hoa_pdf()
        ticket = self.session.begin_save()
        saved = snapshot(ticket.data, 2, 2025)
        self.session.acknowledge(ticket, saved)
        self.session.load("synthetic.taxora", 2025, "1120-H", saved)
        pdf = PdfReader(BytesIO(self.session.hoa_pdf()))
        # (1000 - 100 - 100) x 30% - 200
        self.assertEqual(pdf.get_form_text_fields()["f1_46[0]"], "40.00")
        self.session.edit_input("interest", "999")
        ticket = self.session.begin_save()
        self.session.acknowledge(ticket, snapshot(ticket.data, 3, 2025))
        with self.assertRaisesRegex(ValueError, "line 8"):
            self.session.hoa_pdf()

    def test_mismatch_cannot_replace_return(self):
        self.data["inputs"]["interest"] = "1"
        with self.assertRaises(ValueError):
            self.session.set_hoa_review(self.data)
        self.assertFalse(self.session.dirty)

    def test_concurrent_review_conflict(self):
        self.session.set_hoa_review(self.data)
        ticket = self.session.begin_save()
        self.session.reject(ticket, VersionConflict(2025, 1, 2))
        remote = snapshot(ticket.data, 2, 2025)
        remote["data"]["hoa_review"]["expenditures"] = "1010"
        with self.assertRaises(ConflictingFieldsError):
            self.session.rebase(remote)
