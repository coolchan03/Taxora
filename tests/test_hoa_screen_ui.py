"""Tk construction tests for the HOA screen (item 3.9). Skipped when no display is available."""
import tkinter as tk
import unittest

from taxora.hoa_income_classification import IncomeItem


class HoaLaunchTests(unittest.TestCase):
    def test_open_2025_return_routes_toolbar_to_saved_review(self):
        from unittest.mock import Mock
        from taxora.ui.app import TaxoraApp
        from taxora.ui_session import ReturnSession
        app = TaxoraApp.__new__(TaxoraApp)
        app.session = ReturnSession()
        app.session.load("synthetic.taxora", 2025, "1120-H")
        app._flush_then = Mock()
        app._open_hoa()
        app._flush_then.assert_called_once_with(app._edit_hoa_review)

    def test_standalone_does_not_require_client_database(self):
        from unittest.mock import patch
        from taxora.__main__ import main
        with patch("taxora.ui.hoa_screen.open_hoa") as launch:
            self.assertEqual(main(["--hoa"]), 0)
            launch.return_value.mainloop.assert_called_once_with()


class HoaScreenWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.host = tk.Tk()
        except tk.TclError as exc:
            if "display" in str(exc).lower():
                raise unittest.SkipTest("No display available for Tk") from exc
            raise
        cls.host.withdraw()
        cls.addClassCleanup(cls.host.destroy)

    def setUp(self):
        from taxora.ui.hoa_screen import HoaScreen
        self.root = tk.Toplevel(self.host)
        self.screen = HoaScreen(self.root, mode=None)
        self.screen.pack()
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_workspace_jump_opens_hoa_entry_screen_for_diagnostic_targets(self):
        import tempfile
        from taxora.ui.hoa_screen import HoaScreen
        from taxora.ui.workspace import WorkspaceApp
        from taxora.workspace import Workspace
        ws = Workspace(tempfile.mkdtemp())
        path = ws.create_client(number="9", code="H", name="Synthetic HOA", entity="1120")
        ws.open_client(path)
        app = WorkspaceApp(self.root, ws)
        try:
            app.show("Forms")
            app.jump("hoa_1120h", "expenditures")
            self.assertEqual(app.entry_form, "hoa_1120h")
            self.assertIsInstance(app.hoa, HoaScreen)
            self.assertTrue(app.hoa.focus_field("association_type"))
            self.assertFalse(app.hoa.focus_field("unknown_field"))
        finally:
            ws.close()

    def test_fuel_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["diesel_other_use_reviewed"] = False
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        self.assertEqual(editor.payload(), data)
        editor.fuel_rows.insert("1.0", " ")
        self.root.update()
        self.assertFalse(editor.payload()["form_4136"]["reviewed"])

    def test_registered_card_issuer_line13_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        editor.fuel_card_issuer_registration.set("1234567890")
        editor.fuel_card_issuer_eligibility_reviewed.set(True)
        editor.fuel_card_issuer_vars["aviation_kerosene"][0].set("100")
        editor.fuel_card_issuer_vars["aviation_kerosene"][1].set("219.00")
        editor.fuel_card_issuer_aviation_rate.set("0.244")
        payload = editor.payload()
        self.assertEqual(payload["form_4136"]["card_issuer_registration"], "1234567890")
        self.assertTrue(payload["form_4136"]["card_issuer_eligibility_reviewed"])
        self.assertEqual(payload["form_4136"]["card_issuer_aviation_kerosene_gallons"], "100")
        self.assertEqual(payload["form_4136"]["card_issuer_aviation_kerosene_tax_rate"], "0.244")

    def test_registered_ultimate_vendor_sale_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        editor.vendor_rows.insert("1.0", "1 | 6a | INV-1 | 100 | 244.00 | UV12345678 |  | City | 123456789 | 1 Main, Austin TX | 2025-06-30 | yes")
        self.root.update()
        self.assertFalse(editor.fuel_vendor_sales_reviewed.get())
        editor.fuel_vendor_sales_reviewed.set(True)
        payload = editor.payload()
        self.assertTrue(payload["form_4136"]["ultimate_vendor_sales_reviewed"])
        row = payload["form_4136"]["ultimate_vendor_claims"][0]
        self.assertEqual(row["line"], "6a")
        self.assertEqual(row["registration"], "UV12345678")
        self.assertTrue(row["supporting_document_reviewed"])

    def test_alternative_fuel_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            alternative_lpg_quantity="100", alternative_lpg_unit="gallons",
            alternative_lpg_cost="135.30", alternative_fuel_use_type="5")
        data["form_4136"]["alternative_fuel_use_reviewed"] = True
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertTrue(editor.fuel_alternative_use_reviewed.get())
        payload = editor.payload()
        activity = payload["form_4136"]["activities"][0]
        self.assertEqual(activity["alternative_lpg_quantity"], "100")
        self.assertEqual(activity["alternative_lpg_unit"], "gallons")
        self.assertEqual(activity["alternative_fuel_use_type"], "5")
        self.assertTrue(payload["form_4136"]["alternative_fuel_use_reviewed"])

    def test_type8_fuel_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "8"
        data["form_4136"]["diesel_type8_use_reviewed"] = True
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["diesel_other_use_reviewed"] = False
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_type67_diesel_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "7"
        data["form_4136"]["diesel_type67_use_reviewed"] = True
        data["form_4136"]["diesel_other_use_reviewed"] = False
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_commercial_fishing_fuel_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25")
        data["form_4136"]["fishing_use_reviewed"] = True
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["diesel_other_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_aviation_gasoline_type_and_attestation_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            aviation_gallons="10", aviation_cost="25.00", aviation_use_type="2",
            aviation_export_gallons="10", aviation_export_cost="25.00",
            aviation_lust_gallons="100", aviation_lust_cost="30.00",
            aviation_commercial_gallons="100", aviation_commercial_cost="50.00",
            export_gas_gallons="10", export_gas_cost="6.00",
            export_diesel_gallons="10", export_diesel_cost="6.00")
        data["form_4136"]["activities"][0].update(
            kerosene_gallons="10", kerosene_cost="6.00", kerosene_use_type="8")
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
        data["form_4136"]["aviation_use_reviewed"] = True
        data["form_4136"]["aviation_export_reviewed"] = True
        data["form_4136"]["aviation_lust_reviewed"] = True
        data["form_4136"]["aviation_commercial_reviewed"] = True
        data["form_4136"]["kerosene_use_reviewed"] = True
        data["form_4136"]["farm_use_reviewed"] = True
        data["form_4136"]["kerosene_bus_use_reviewed"] = True
        data["form_4136"]["kerosene_commercial_aviation_reviewed"] = True
        data["form_4136"]["kerosene_noncommercial_aviation_reviewed"] = True
        data["form_4136"]["kerosene_aviation_lust_reviewed"] = True
        data["form_4136"]["diesel_water_use_reviewed"] = True
        data["form_4136"]["diesel_water_export_reviewed"] = True
        data["form_4136"]["diesel_water_blending_reviewed"] = True
        data["form_4136"]["diesel_water_blender_registration"] = "1234567890"
        data["form_4136"]["dyed_fuel_export_reviewed"] = True
        data["form_4136"]["exported_fuel_reviewed"] = True
        data["form_4136"].update(diesel_type8_use_reviewed=False, diesel_type67_use_reviewed=False,
                                 diesel_other_use_reviewed=False, fishing_use_reviewed=False,
                                 gas_bus_use_reviewed=False, gas_other_use_reviewed=False)
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_type7_gasoline_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="7")
        data["form_4136"]["gas_bus_use_reviewed"] = True
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["diesel_other_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_special_organization_gasoline_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="14")
        data["form_4136"]["gas_other_use_reviewed"] = True
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["diesel_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_special_organization_diesel_review_roundtrip(self):
        from tests.test_hoa_4136 import fuel_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "14"
        data["form_4136"]["diesel_other_use_reviewed"] = True
        data["form_4136"]["diesel_type8_use_reviewed"] = False
        data["form_4136"]["diesel_type67_use_reviewed"] = False
        data["form_4136"]["fishing_use_reviewed"] = False
        data["form_4136"]["gas_bus_use_reviewed"] = False
        data["form_4136"]["gas_other_use_reviewed"] = False
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_access_editor_roundtrip(self):
        from tests.test_hoa_8826 import access_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = access_sample()
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)
        editor.access["employees"].set("12")
        self.assertFalse(editor.payload()["form_8826"]["reviewed"])

    def test_election_editor_roundtrip(self):
        from tests.test_hoa_3800 import election_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = election_sample()
        data["carryovers_3800"] = [dict(line="1e", year=2023, amount="50", reviewed=True,
                                       history="60 2023=10 2024=0")]
        data["form_3800"] = [dict(data["form_3800"][0], amount="200", applied="120",
                                  registration=f"TEST{i:08d}") for i in (2, 1)]
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)

    def test_carryover_editor_roundtrip_includes_ein_and_passive_amounts(self):
        from taxora.ui.hoa_screen import HoaReviewEditor
        from tests.test_hoa_pdf import sample
        data = sample()
        data["carryovers_3800"] = [dict(line="1e", year=2024, amount="40", reviewed=True,
                                       history="50 2024=10", pass_through_ein="12-3456789",
                                       passive_before="80", passive_after="60", part_vi_item_count=2)]
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        carryover = editor.payload()["carryovers_3800"][0]
        self.assertEqual({key: carryover[key] for key in ("pass_through_ein", "passive_before", "passive_after")},
                         {"pass_through_ein": "12-3456789", "passive_before": "80", "passive_after": "60"})
        self.assertEqual(carryover["part_vi_item_count"], "2")

    def test_credit_review_invalidated_on_edit(self):
        from tests.test_hoa_pdf import credit_sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        data = credit_sample()
        data["form_3800"] = [dict(line="1e", amount="20", applied="20", reviewed=True)]
        editor = HoaReviewEditor(self.root, data.pop("inputs"), data)
        self.root.update()
        self.assertEqual(editor.payload(), data)
        editor.support["credit_rows"][0].insert("1.0", " ")
        self.root.update()
        self.assertFalse(editor.payload()["credit_rows"][0]["reviewed"])

    def test_return_editor_roundtrip(self):
        from tests.test_hoa_pdf import sample
        from taxora.ui.hoa_screen import HoaReviewEditor
        from taxora.hoa_pdf import review_pdf
        data = sample()
        inputs = data.pop("inputs")
        inputs.update(interest="900", capital_gain="100")
        data["schedule_d"] = dict(short_proceeds="0", short_basis="0", long_proceeds="0",
                                  long_basis="0", distributions="100", direct_only=True)
        data["statements"] = {"15": [{"type": "Other fees", "amount": "20"}]}
        inputs.update(other_deductions="20", estimated_payments="300")
        data["overpayment"] = {"credit": "6", "refund": "60"}
        editor = HoaReviewEditor(self.root, inputs, data)
        self.assertEqual(editor.payload(), data)
        self.assertTrue(review_pdf(inputs=inputs, **editor.payload()).startswith(b"%PDF"))
        from tests.test_hoa_pdf import equipment
        from tests.test_hoa_4562 import inventory
        data["form_4562"] = inventory()
        data["form_4562"]["section179"] = dict(confirmed=True, eligible={"Pump": "200"},
                                               active_income="150", carryover="25")
        data["form_4797"] = equipment()
        data["form_4797"]["prior_1231_losses"] = "25"
        data["form_4797"]["sales"][0]["acquired"] = "2023-02-01"
        self.assertEqual(HoaReviewEditor(self.root, inputs, data).payload(), data)
        editor.screen.amount_var.set("100")
        with self.assertRaisesRegex(ValueError, "unfinished"):
            editor.payload()


    def test_toolbar_reopens_same_worksheet_without_global_shortcuts(self):
        from taxora.ui.app import TaxoraApp
        app = TaxoraApp.__new__(TaxoraApp)
        app.root = self.root
        from taxora.ui_session import ReturnSession
        app.session = ReturnSession()
        original = self.root.bind_all("<F5>")
        app._open_hoa()
        window = app._hoa_window
        app._open_hoa()
        self.assertIs(window, app._hoa_window)
        self.assertTrue(window.bind("<F5>"))
        window.destroy()
        self.assertEqual(self.root.bind_all("<F5>"), original)

    def test_empty_screen_is_blocked_and_shows_the_missing_items_error(self):
        self.assertEqual(self.screen.status_var.get(), "Blocked: fix errors")
        self.assertEqual(len(self.screen.diag_tree.get_children()), 1)

    def test_adding_a_valid_item_renders_income_and_tests(self):
        self.screen.label_var.set("monthly dues")
        self.screen.category_var.set("Residential assessment")
        self.screen.amount_var.set("900.00")
        self.screen.add_item()
        self.screen.expend_var.set("1000.00")
        self.screen.qualifying_var.set("950.00")
        self.screen._refresh()
        self.assertEqual(len(self.screen.items_tree.get_children()), 1)
        self.assertEqual(self.screen.items_tree.item("0", "values")[2], "Yes")
        self.assertEqual(len(self.screen.tests_tree.get_children()), 2)

    def test_delete_key_path_removes_selected_item(self):
        self.screen.items = [IncomeItem("a", "assessment_residential", "10.00"),
                             IncomeItem("b", "assessment_residential", "20.00")]
        self.screen._refresh()
        self.screen.items_tree.selection_set("1")
        self.screen.remove_selected()
        self.assertEqual([i.label for i in self.screen.items], ["a"])


if __name__ == "__main__":
    unittest.main()
