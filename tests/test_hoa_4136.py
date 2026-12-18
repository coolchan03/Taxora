"""references/federal/irs/2025/ f4136--2025.pdf pp. 1, 4, f4136sa--2025.pdf,
i4136--2025.pdf pp. 1–4 and i1120h--2025.pdf p. 7 line 23e.
"""
from io import BytesIO
from decimal import Decimal
import unittest
from pypdf import PdfReader
from taxora.form4136 import compute
from taxora.hoa_pdf import review_pdf, review_text
from tests.test_hoa_pdf import sample


def fuel_sample():
    data = sample()
    first = dict(code="561730", make="Alpha", model="A1", equipment="Mower",
                 gas_gallons="100", gas_cost="312.50", diesel_gallons="0", diesel_cost="0")
    second = dict(code="238910", make="Beta", model="B2", equipment="Loader",
                  gas_gallons="0", gas_cost="0", diesel_gallons="200", diesel_cost="690.15")
    data["form_4136"] = dict(reviewed=True, aviation_use_reviewed=False,
                             aviation_export_reviewed=False, aviation_lust_reviewed=False,
                             aviation_commercial_reviewed=False,
                             exported_fuel_reviewed=False, kerosene_use_reviewed=False,
                             kerosene_offhighway_reviewed=False,
                             kerosene_bus_use_reviewed=False, farm_use_reviewed=False,
                             kerosene_commercial_aviation_reviewed=False,
                             kerosene_noncommercial_aviation_reviewed=False,
                             kerosene_aviation_lust_reviewed=False,
                             diesel_water_use_reviewed=False, diesel_water_export_reviewed=False,
                             diesel_water_blending_reviewed=False, diesel_water_blender_registration="",
                             dyed_fuel_export_reviewed=False,
                             activities=[first, second])
    data["inputs"]["fuel_credit"] = "66.90"
    data["overpayment"] = dict(credit="0", refund="26.90")
    return data


class FuelTests(unittest.TestCase):
    def test_exported_gasoline_and_diesel_lines_use_their_2025_rates_and_fields(self):
        for fuel, gallons_field, cost_field, expected_credit, main_type, main_gallons, schedule_type, schedule_gallons in (
                ("export_gas", "export_gas_gallons", "export_gas_cost", "18.40", "f1_24[0]", "f1_26[0]",
                 "f1_23[0]", "f1_25[0]"),
                ("export_diesel", "export_diesel_gallons", "export_diesel_cost", "24.40", "f1_91[0]", "f1_93[0]",
                 "f1_90[0]", "f1_92[0]")):
            with self.subTest(fuel=fuel):
                data = fuel_sample()
                data["form_4136"]["activities"][0].update({gallons_field: "100", cost_field: "45.00"})
                with self.assertRaisesRegex(ValueError, "proof of exportation"):
                    compute(data["form_4136"])
                data["form_4136"]["exported_fuel_reviewed"] = True
                main, _ = compute(data["form_4136"])
                self.assertEqual(main[fuel + "_credit"], Decimal(expected_credit))
                data["inputs"]["fuel_credit"] = str(Decimal("66.90") + Decimal(expected_credit))
                data["overpayment"] = dict(credit="0", refund=str(Decimal("26.90") + Decimal(expected_credit)))
                fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
                self.assertEqual(fields["Form4136", main_type], "3")
                self.assertEqual(fields["Form4136", main_gallons], "100")
                self.assertEqual(fields["Form4136A1", schedule_type], "3")
                self.assertEqual(fields["Form4136A1", schedule_gallons], "100")

    def test_kerosene_line4a_nontaxable_use_rate_and_printed_fields(self):
        invalid = fuel_sample()["form_4136"]
        invalid["activities"][0].update(
            kerosene_gallons="100", kerosene_cost="45.00", kerosene_use_type="1")
        invalid["kerosene_use_reviewed"] = True
        with self.assertRaisesRegex(ValueError, "requires type of use"):
            compute(invalid)

        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(kerosene_gallons="100", kerosene_cost="45.00", kerosene_use_type="8")
        with self.assertRaisesRegex(ValueError, "undyed"):
            compute(claim)
        claim["kerosene_use_reviewed"] = True
        main, _ = compute(claim)
        self.assertEqual((main["kerosene_credit"], main["total"]),
                         (Decimal("24.30"), Decimal("91.20")))

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            kerosene_gallons="100", kerosene_cost="45.00", kerosene_use_type="8")
        data["form_4136"]["kerosene_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "91.20"
        data["overpayment"] = dict(credit="0", refund="51.20")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f2_3[0]"], "100")
        self.assertEqual(fields["Form4136", "f2_1[0]"], "8")
        self.assertEqual(fields["Form4136", "f2_7[0]"], "45")
        self.assertEqual(fields["Form4136", "f2_9[0]"], "24")
        self.assertEqual(fields["Form4136A1", "f1_100[0]"], "100")
        self.assertEqual(fields["Form4136A1", "f1_98[0]"], "8")
        self.assertEqual(fields["Form4136A1", "f1_104[0]"], "45")
        self.assertEqual(fields["Form4136A1", "f1_106[0]"], "24")
        self.assertIsNone(fields["Form4136A1", "f2_19[0]"])

    def test_reduced_tax_kerosene_lines4e_and4f_use_type2_rates_and_correct_rows(self):
        for fuel, expected, main_gallons, sched_gallons, cost_field, credit_field in (
                ("kerosene_044", Decimal("4.30"), "f2_30[0]", "f1_127[0]",
                 "f1_128[0]", "f1_130[0]"),
                ("kerosene_219", Decimal("21.80"), "f2_38[0]", "f1_135[0]",
                 "f1_136[0]", "f1_138[0]")):
            with self.subTest(fuel=fuel):
                data = fuel_sample()
                data["form_4136"]["activities"][0].update(
                    {fuel + "_gallons": "100", fuel + "_cost": "45.00"})
                with self.assertRaisesRegex(ValueError, "type 2 off-highway"):
                    compute(data["form_4136"])
                data["form_4136"]["kerosene_offhighway_reviewed"] = True
                main, _ = compute(data["form_4136"])
                self.assertEqual((main[fuel + "_credit"], main["total"]),
                                 (expected, Decimal("66.90") + expected))
                data["inputs"]["fuel_credit"] = str(Decimal("66.90") + expected)
                data["overpayment"] = dict(credit="0", refund=str(Decimal("26.90") + expected))
                fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
                self.assertEqual(fields["Form4136", main_gallons], "100")
                self.assertEqual(fields["Form4136A1", sched_gallons], "100")
                self.assertEqual(fields["Form4136", "f2_28[0]" if fuel == "kerosene_044" else "f2_36[0]"], "2")
                self.assertEqual(fields["Form4136A1", "f1_125[0]" if fuel == "kerosene_044" else "f1_133[0]"], "2")
                self.assertEqual(fields["Form4136A1", cost_field], "45")
                self.assertEqual(fields["Form4136A1", credit_field], str(int(expected)))

    def test_kerosene_farm_bus_and_export_lines4b_to4d(self):
        for fuel, flag, expected, main_gallons, schedule_gallons, main_cost, schedule_cost, main_credit, schedule_credit in (
                ("kerosene_farm", "farm_use_reviewed", Decimal("24.30"), "f2_6[0]", "f1_103[0]",
                 "f2_7[0]", "f1_104[0]", "f2_9[0]", "f1_106[0]"),
                ("kerosene_bus", "kerosene_bus_use_reviewed", Decimal("17.00"), "f2_14[0]", "f1_111[0]",
                 "f2_15[0]", "f1_112[0]", "f2_17[0]", "f1_114[0]"),
                ("kerosene_export", "exported_fuel_reviewed", Decimal("24.40"), "f2_22[0]", "f1_119[0]",
                 "f2_23[0]", "f1_120[0]", "f2_25[0]", "f1_122[0]")):
            with self.subTest(fuel=fuel):
                data = fuel_sample()
                data["form_4136"]["activities"][0].update(
                    {fuel + "_gallons": "100", fuel + "_cost": "45.00"})
                with self.assertRaises(ValueError):
                    compute(data["form_4136"])
                data["form_4136"][flag] = True
                amount = Decimal("66.90") + expected
                data["inputs"]["fuel_credit"] = str(amount)
                data["overpayment"] = dict(credit="0", refund=str(amount - Decimal("40.00")))
                main, _ = compute(data["form_4136"])
                self.assertEqual(main["total"], amount)
                fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
                self.assertEqual(fields["Form4136", main_gallons], "100")
                self.assertEqual(fields["Form4136A1", schedule_gallons], "100")
                self.assertEqual(fields["Form4136", main_cost], "45")
                self.assertEqual(fields["Form4136A1", schedule_cost], "45")
                self.assertEqual(fields["Form4136", main_credit], str(int(expected)))
                self.assertEqual(fields["Form4136A1", schedule_credit], str(int(expected)))

    def test_aviation_kerosene_lines5a_to5e_rates_types_and_printed_fields(self):
        unpaired = fuel_sample()["form_4136"]
        unpaired["activities"][0].update(aviation_kerosene_lust_gallons="100",
                                          aviation_kerosene_lust_cost="45.00")
        unpaired["kerosene_aviation_lust_reviewed"] = True
        with self.assertRaisesRegex(ValueError, "requires the corresponding type 9"):
            compute(unpaired)

        rows = (
            ("aviation_kerosene_commercial_200", "kerosene_commercial_aviation_reviewed", None,
             Decimal("20.00"), 46, 47, 49, 3, 4, 6),
            ("aviation_kerosene_commercial_175", "kerosene_commercial_aviation_reviewed", None,
             Decimal("17.50"), 54, 55, 57, 11, 12, 14),
            ("aviation_kerosene_noncommercial_243", "kerosene_noncommercial_aviation_reviewed", "9",
             Decimal("24.30"), 62, 63, 65, 19, 20, 22),
            ("aviation_kerosene_noncommercial_218", "kerosene_noncommercial_aviation_reviewed", "10",
             Decimal("21.80"), 70, 71, 73, 27, 28, 30),
            ("aviation_kerosene_lust", "kerosene_aviation_lust_reviewed", None,
             Decimal("0.10"), 78, 79, 81, 35, 36, 38),
        )
        for fuel, flag, use_type, expected, main_gallons, main_cost, main_credit, sched_gallons, sched_cost, sched_credit in rows:
            with self.subTest(fuel=fuel):
                data = fuel_sample()
                values = {fuel + "_gallons": "100", fuel + "_cost": "45.00"}
                if use_type:
                    values[fuel + "_use_type"] = use_type
                data["form_4136"]["activities"][0].update(values)
                with self.assertRaises(ValueError):
                    compute(data["form_4136"])
                data["form_4136"][flag] = True
                extra_base_credit = Decimal("0")
                if fuel == "aviation_kerosene_lust":
                    data["form_4136"]["activities"][0].update(
                        aviation_kerosene_noncommercial_243_gallons="100",
                        aviation_kerosene_noncommercial_243_cost="45.00",
                        aviation_kerosene_noncommercial_243_use_type="9")
                    data["form_4136"]["kerosene_noncommercial_aviation_reviewed"] = True
                    extra_base_credit = Decimal("24.30")
                main, _ = compute(data["form_4136"])
                self.assertEqual(main[fuel + "_credit"], expected)
                total = Decimal("66.90") + expected + extra_base_credit
                data["inputs"]["fuel_credit"] = str(total)
                data["overpayment"] = dict(credit="0", refund=str(total - Decimal("40.00")))
                fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
                self.assertEqual(fields["Form4136", f"f2_{main_gallons}[0]"], "100")
                self.assertEqual(fields["Form4136", f"f2_{main_cost}[0]"], "45")
                self.assertEqual(fields["Form4136", f"f2_{main_credit}[0]"], str(int(expected)))
                self.assertEqual(fields["Form4136A1", f"f2_{sched_gallons}[0]"], "100")
                self.assertEqual(fields["Form4136A1", f"f2_{sched_cost}[0]"], "45")
                self.assertEqual(fields["Form4136A1", f"f2_{sched_credit}[0]"], str(int(expected)))
                if use_type:
                    main_type, schedule_type = ((60, 17) if fuel.endswith("_243") else (68, 25))
                    self.assertEqual(fields["Form4136", f"f2_{main_type}[0]"], use_type)
                    self.assertEqual(fields["Form4136A1", f"f2_{schedule_type}[0]"], use_type)

    def test_diesel_water_emulsion_line14a_use_rates_and_line14b_export(self):
        for use_type, rate, expected, printed_type in (
                ("2", Decimal("0.197"), Decimal("19.70"), "2"),
                ("5", Decimal("0.124"), Decimal("12.40"), "Bus")):
            with self.subTest(use_type=use_type):
                data = fuel_sample()
                data["form_4136"]["activities"][0].update(
                    diesel_water_gallons="100", diesel_water_cost="45.00", diesel_water_use_type=use_type)
                with self.assertRaisesRegex(ValueError, "diesel-water emulsion use"):
                    compute(data["form_4136"])
                data["form_4136"]["diesel_water_use_reviewed"] = True
                main, _ = compute(data["form_4136"])
                self.assertEqual(main["diesel_water_credit"], expected)
                total = Decimal("66.90") + expected
                data["inputs"]["fuel_credit"] = str(total)
                data["overpayment"] = dict(credit="0", refund=str(total - Decimal("40.00")))
                output = PdfReader(BytesIO(review_pdf(**data)))
                fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in output.get_fields().items()}
                self.assertEqual(fields["Form4136", "f4_86[0]"], printed_type)
                self.assertEqual(fields["Form4136", "f4_88[0]"], "100")
                self.assertEqual(fields["Form4136", "f4_91[0]"], str(int(expected)))
                self.assertEqual(fields["Form4136A1", "f4_1[0]"], printed_type)
                self.assertEqual(fields["Form4136A1", "f4_3[0]"], "100")
                self.assertEqual(fields["Form4136A1", "f4_6[0]"], str(int(expected)))
                if use_type == "5":
                    self.assertEqual(fields["Form4136", "f4_87[0]"], ".124")
                    self.assertEqual(fields["Form4136A1", "f4_2[0]"], ".124")
                    for page_index in (4, 8):
                        text = output.pages[page_index].extract_text()
                        for visible in ("Bus", "$.124", "100", "45.00", "12.40"):
                            self.assertIn(visible, text)

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            diesel_water_export_gallons="100", diesel_water_export_cost="45.00")
        with self.assertRaisesRegex(ValueError, "type 3 export"):
            compute(data["form_4136"])
        data["form_4136"]["diesel_water_export_reviewed"] = True
        total = Decimal("66.90") + Decimal("19.80")
        data["inputs"]["fuel_credit"] = str(total)
        data["overpayment"] = dict(credit="0", refund=str(total - Decimal("40.00")))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f4_96[0]"], "100")
        self.assertEqual(fields["Form4136A1", "f4_11[0]"], "100")
        self.assertEqual(fields["Form4136", "f4_99[0]"], "19")
        self.assertEqual(fields["Form4136A1", "f4_14[0]"], "19")
        for page_index in (4, 8):
            text = PdfReader(BytesIO(review_pdf(**data))).pages[page_index].extract_text()
            for visible in ("100", "45.00", "19.80"):
                self.assertIn(visible, text)

    def test_diesel_water_blender_line15_registration_statement_and_credit(self):
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            diesel_water_blender_gallons="100", diesel_water_blender_cost="24.40")
        data["form_4136"]["diesel_water_blending_reviewed"] = True
        with self.assertRaisesRegex(ValueError, "M registration number"):
            compute(data["form_4136"])
        data["form_4136"]["diesel_water_blender_registration"] = "1234567890"
        data["form_4136"]["diesel_water_blending_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "four Form 4136 line 15 certifications"):
            compute(data["form_4136"])
        data["form_4136"]["diesel_water_blending_reviewed"] = True
        main, activities = compute(data["form_4136"])
        self.assertEqual(main["diesel_water_blender_credit"], Decimal("4.60"))
        self.assertEqual(activities[0]["diesel_water_blender_credit"], Decimal("4.60"))
        total = Decimal("71.50")
        data["inputs"]["fuel_credit"] = str(total)
        data["overpayment"] = dict(credit="0", refund=str(total - Decimal("40.00")))
        output = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in output.get_fields().items()}
        self.assertEqual(fields["Form4136", "f4_102[0]"], "1234567890")
        self.assertEqual(fields["Form4136", "f4_104[0]"], "100")
        self.assertEqual(fields["Form4136", "f4_107[0]"], "4")
        self.assertEqual(fields["Form4136A1", "f4_17[0]"], "1234567890")
        self.assertEqual(fields["Form4136A1", "f4_19[0]"], "100")
        self.assertEqual(fields["Form4136A1", "f4_22[0]"], "4")
        for page_index in (4, 8):
            text = output.pages[page_index].extract_text()
            for visible in ("1234567890", "100", "24.40", "4.60"):
                self.assertIn(visible, text)
        statement = output.pages[-1].extract_text()
        self.assertTrue(all(len(line) <= 84 for line in statement.splitlines()))
        for certification in ("at least 14% water", "U.S. manufacturer", "taxed at $.244",
                              "blender's trade or business"):
            self.assertIn(certification, statement)

    def test_exported_dyed_fuel_lines16a_and16b(self):
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            export_dyed_diesel_gallons="100", export_dyed_diesel_cost="45.00",
            export_gasoline_blendstock_gallons="50", export_gasoline_blendstock_cost="25.00",
            export_dyed_kerosene_gallons="200", export_dyed_kerosene_cost="80.00")
        with self.assertRaisesRegex(ValueError, "exporter eligibility"):
            compute(data["form_4136"])
        data["form_4136"]["dyed_fuel_export_reviewed"] = True
        main, activities = compute(data["form_4136"])
        self.assertEqual(main["exported_dyed_fuel_credit"], Decimal("0.15"))
        self.assertEqual(main["exported_dyed_kerosene_credit"], Decimal("0.20"))
        self.assertEqual(activities[0]["total"], Decimal("18.65"))
        data["inputs"]["fuel_credit"] = "67.25"
        data["overpayment"] = dict(credit="0", refund="27.25")
        output = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in output.get_fields().items()}
        self.assertEqual(fields["Form4136", "f4_111[0]"], "150")
        self.assertEqual(fields["Form4136", "f4_112[0]"], "70")
        self.assertEqual(fields["Form4136", "f4_115[0]"], "15")
        self.assertEqual(fields["Form4136", "f4_118[0]"], "200")
        self.assertEqual(fields["Form4136", "f4_122[0]"], "20")
        self.assertEqual(fields["Form4136A1", "f4_26[0]"], "150")
        self.assertEqual(fields["Form4136A1", "f4_33[0]"], "200")
        for page_index in (4, 8):
            text = output.pages[page_index].extract_text()
            for visible in ("150", "70.00", "0.15", "200", "80.00", "0.20"):
                self.assertIn(visible, text)

        rounding_data = fuel_sample()
        rounding = rounding_data["form_4136"]
        rounding["activities"][0].update(
            export_dyed_diesel_gallons="5", export_dyed_diesel_cost="0.10",
            export_gasoline_blendstock_gallons="5", export_gasoline_blendstock_cost="0.10")
        rounding["dyed_fuel_export_reviewed"] = True
        main, _ = compute(rounding)
        self.assertEqual(main["exported_dyed_fuel_credit"], Decimal("0.01"))
        rounding_data["inputs"]["fuel_credit"] = "66.91"
        rounding_data["overpayment"] = dict(credit="0", refund="26.91")
        rounded_fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                          for key, value in PdfReader(BytesIO(review_pdf(**rounding_data))).get_fields().items()}
        self.assertEqual(rounded_fields["Form4136", "f4_115[0]"], "01")
        self.assertEqual(rounded_fields["Form4136A1", "f4_30[0]"], "01")

    def test_registered_credit_card_issuer_line13_claims_and_fail_closed_rules(self):
        data = fuel_sample()
        claim = data["form_4136"]
        claim.update(card_issuer_registration="1234567890",
                     card_issuer_eligibility_reviewed=True,
                     card_issuer_diesel_gallons="100", card_issuer_diesel_cost="244.00",
                     card_issuer_kerosene_gallons="50", card_issuer_kerosene_cost="122.00",
                     card_issuer_aviation_kerosene_gallons="100",
                     card_issuer_aviation_kerosene_cost="219.00")
        claim["card_issuer_eligibility_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "eligibility"):
            compute(claim)
        claim["card_issuer_eligibility_reviewed"] = True
        main, _ = compute(claim)
        self.assertEqual(main["card_issuer_total"], Decimal("58.25"))
        self.assertEqual(main["total"], Decimal("125.15"))
        data["inputs"]["fuel_credit"] = "125.15"
        data["overpayment"] = dict(credit="0", refund="85.15")
        pdf = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in pdf.get_fields().items()}
        self.assertEqual(fields["Form4136", "f4_64[0]"], "1234567890")
        self.assertEqual(fields["Form4136", "f4_66[0]"], "100")
        self.assertEqual(fields["Form4136", "f4_70[0]"], "30")
        self.assertIn("1234567890", pdf.pages[4].extract_text())
        for visible in ("100", "244.00", "24.30", "50", "122.00", "12.15", "219.00", "21.80"):
            self.assertIn(visible, pdf.pages[4].extract_text())
        claim["card_issuer_aviation_kerosene_tax_rate"] = "0.244"
        main, _ = compute(claim)
        self.assertEqual(main["card_issuer_claims"]["aviation_kerosene"]["credit"], Decimal("24.30"))
        data["inputs"]["fuel_credit"] = "127.65"
        data["overpayment"] = dict(credit="0", refund="87.65")
        alternate = PdfReader(BytesIO(review_pdf(**data)))
        alternate_text = alternate.pages[4].extract_text()
        self.assertIn("state or local government taxed at $.244", alternate_text)
        self.assertIn("$.243", alternate_text)
        with self.assertRaisesRegex(ValueError, "registration"):
            compute(dict(claim, card_issuer_registration=""))

    def test_zero_kerosene_fields_do_not_require_use_attestation(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(kerosene_gallons="0", kerosene_cost="0", kerosene_use_type="")
        claim["kerosene_use_reviewed"] = False
        main, _ = compute(claim)
        self.assertEqual(main["kerosene_credit"], Decimal("0.00"))

    def test_commercial_aviation_gasoline_line2a_rate_review_and_printed_forms(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_commercial_gallons="100",
                                      aviation_commercial_cost="50.00")
        with self.assertRaisesRegex(ValueError, "commercial aviation"):
            compute(claim)
        claim["aviation_commercial_reviewed"] = True
        main, activities = compute(claim)
        self.assertEqual((main["aviation_commercial_credit"], main["total"]),
                         (Decimal("15.00"), Decimal("81.90")))
        self.assertEqual(activities[0]["aviation_commercial_gallons"], Decimal("100"))

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            aviation_commercial_gallons="100", aviation_commercial_cost="50.00")
        data["form_4136"]["aviation_commercial_reviewed"] = True
        data["inputs"]["fuel_credit"] = "81.90"
        data["overpayment"] = dict(credit="0", refund="41.90")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f1_34[0]"], "100")
        self.assertEqual(fields["Form4136A1", "f1_33[0]"], "100")

    def test_unused_aviation_lines_accept_zero_gallons_and_zero_cost_without_attestation(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(
            aviation_gallons="0", aviation_cost="0", aviation_use_type="",
            aviation_export_gallons="0", aviation_export_cost="0",
            aviation_lust_gallons="0", aviation_lust_cost="0",
            aviation_commercial_gallons="0", aviation_commercial_cost="0",
            export_gas_gallons="0", export_gas_cost="0",
            export_diesel_gallons="0", export_diesel_cost="0")
        main, _ = compute(claim)
        self.assertEqual((main["aviation_credit"], main["aviation_export_credit"],
                          main["aviation_lust_credit"], main["aviation_commercial_credit"], main["total"]),
                         (Decimal("0.00"), Decimal("0.00"), Decimal("0.00"),
                          Decimal("0.00"), Decimal("66.90")))

    def test_aviation_lust_line2d_foreign_trade_rate_and_printed_forms(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_lust_gallons="100", aviation_lust_cost="30.00")
        with self.assertRaisesRegex(ValueError, "foreign trade and LUST tax was paid"):
            compute(claim)
        claim["aviation_lust_reviewed"] = True
        main, activities = compute(claim)
        self.assertEqual((main["aviation_lust_credit"], main["total"]),
                         (Decimal("0.10"), Decimal("67.00")))
        self.assertEqual(activities[0]["aviation_lust_gallons"], Decimal("100"))

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            aviation_lust_gallons="100", aviation_lust_cost="30.00")
        data["form_4136"]["aviation_lust_reviewed"] = True
        data["inputs"]["fuel_credit"] = "67.00"
        data["overpayment"] = dict(credit="0", refund="27.00")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f1_58[0]"], "100")
        self.assertIsNone(fields["Form4136", "f1_56[0]"])
        self.assertEqual(fields["Form4136A1", "f1_57[0]"], "100")

    def test_aviation_lust_line2d_requires_reviewed_foreign_trade_use(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_lust_gallons="100", aviation_lust_cost="30.00")
        claim["aviation_lust_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "Review that aviation fuel"):
            compute(claim)

    def test_exported_aviation_gasoline_line2c_rate_proof_and_printed_forms(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_export_gallons="10", aviation_export_cost="25.00")
        with self.assertRaisesRegex(ValueError, "proof of exportation"):
            compute(claim)
        claim["aviation_export_reviewed"] = True
        main, activities = compute(claim)
        self.assertEqual((main["aviation_export_credit"], main["total"]),
                         (Decimal("1.94"), Decimal("68.84")))
        self.assertEqual(activities[0]["aviation_export_gallons"], Decimal("10"))

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            aviation_export_gallons="10", aviation_export_cost="25.00")
        data["form_4136"]["aviation_export_reviewed"] = True
        data["inputs"]["fuel_credit"] = "68.84"
        data["overpayment"] = dict(credit="0", refund="28.84")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f1_50[0]"], "10")
        self.assertEqual(fields["Form4136A1", "f1_49[0]"], "10")

    def test_exported_aviation_fuel_requires_matched_gallons_and_cost(self):
        claim = fuel_sample()["form_4136"]
        claim["aviation_export_reviewed"] = True
        claim["activities"][0].update(aviation_export_gallons="0", aviation_export_cost="25.00")
        with self.assertRaisesRegex(ValueError, "Match actual costs"):
            compute(claim)

    def test_aviation_gasoline_line2b_types_eligibility_rate_and_printed_forms(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_gallons="10", aviation_cost="25.00",
                                      aviation_use_type="2")
        with self.assertRaisesRegex(ValueError, "Review aviation gasoline use"):
            compute(claim)
        claim["aviation_use_reviewed"] = True
        main, activities = compute(claim)
        self.assertEqual((main["aviation_credit"], main["total"]),
                         (Decimal("1.93"), Decimal("68.83")))
        self.assertEqual(activities[0]["aviation_use_type"], "2")

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            aviation_gallons="10", aviation_cost="25.00", aviation_use_type="2")
        data["form_4136"]["aviation_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "68.83"
        data["overpayment"] = dict(credit="0", refund="28.83")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136", "f1_40[0]"], "2")
        self.assertEqual(fields["Form4136", "f1_42[0]"], "10")
        self.assertIsNone(fields["Form4136", "f1_41[0]"])
        self.assertEqual(fields["Form4136A1", "f1_39[0]"], "2")
        self.assertEqual(fields["Form4136A1", "f1_41[0]"], "10")
        self.assertIsNone(fields["Form4136A1", "f1_40[0]"])

    def test_aviation_gasoline_line2b_refuses_ineligible_type_and_unreviewed_category(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(aviation_gallons="10", aviation_cost="25.00",
                                      aviation_use_type="3")
        claim["aviation_use_reviewed"] = True
        with self.assertRaisesRegex(ValueError, "supports reviewed types"):
            compute(claim)
        claim["activities"][0]["aviation_use_type"] = "14"
        claim["aviation_use_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "ultimate-purchaser"):
            compute(claim)

    def test_gasoline_type5_and7_bus_uses_share_the_line1c_rate(self):
        for use_type in ("5", "7"):
            claim = fuel_sample()["form_4136"]
            activity = claim["activities"][0]
            activity.update(fishing_gas_gallons="10", fishing_gas_cost="31.25",
                            gas_other_use_type=use_type)
            claim["gas_bus_use_reviewed"] = True
            main, _ = compute(claim)
            self.assertEqual((main["fishing_gas_credit"], main["total"]),
                             (Decimal("1.83"), Decimal("68.73")))
            self.assertEqual(main["gas_other_use_type"], use_type)

        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="7")
        data["form_4136"]["gas_bus_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "68.73"
        data["overpayment"] = dict(credit="0", refund="28.73")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        self.assertEqual(fields["Form4136", "f1_17[0]"], "7")
        self.assertEqual(fields["Form4136A1", "f1_16[0]"], "7")

    def test_gasoline_bus_use_requires_reviewed_eligibility(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type="5")
        with self.assertRaisesRegex(ValueError, "intercity/local or school-bus use"):
            compute(claim)

    def test_gasoline_special_organization_types_require_review_and_calculate(self):
        for use_type in ("11", "13", "14", "15"):
            claim = fuel_sample()["form_4136"]
            claim["activities"][0].update(
                fishing_gas_gallons="10", fishing_gas_cost="31.25", gas_other_use_type=use_type)
            with self.assertRaisesRegex(ValueError, "claimant eligibility"):
                compute(claim)
            claim["gas_other_use_reviewed"] = True
            main, _ = compute(claim)
            self.assertEqual((main["fishing_gas_credit"], main["total"], main["gas_other_use_type"]),
                             (Decimal("1.83"), Decimal("68.73"), use_type))

    def test_mixed_gasoline_line1c_types_stay_on_activity_schedules(self):
        data = fuel_sample()
        for activity, use_type in zip(data["form_4136"]["activities"], ("4", "7")):
            activity.update(fishing_gas_gallons="10", fishing_gas_cost="31.25",
                            gas_other_use_type=use_type)
        data["form_4136"]["fishing_use_reviewed"] = True
        data["form_4136"]["gas_bus_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "70.56"
        data["overpayment"] = dict(credit="0", refund="30.56")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertIsNone(fields["Form4136", "f1_17[0]"])
        self.assertEqual(fields["Form4136A1", "f1_16[0]"], "4")
        self.assertEqual(fields["Form4136A2", "f1_16[0]"], "7")

    def test_qualified_local_and_school_bus_diesel_types(self):
        for use_type in ("6", "7"):
            claim = fuel_sample()["form_4136"]
            claim["activities"][1]["diesel_use_type"] = use_type
            claim["diesel_type67_use_reviewed"] = True
            main, _ = compute(claim)
            self.assertEqual((main["diesel_credit"], main["total"]),
                             (Decimal("48.60"), Decimal("66.90")))
            self.assertEqual(main["diesel_use_type"], use_type)

        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "7"
        data["form_4136"]["diesel_type67_use_reviewed"] = True
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        self.assertEqual(fields["Form4136A2", "f1_63[0]"], "7")

    def test_diesel_special_organization_types_require_review_and_print(self):
        for use_type in ("11", "13", "14", "15"):
            claim = fuel_sample()["form_4136"]
            claim["activities"][0]["diesel_use_type"] = use_type
            with self.assertRaisesRegex(ValueError, "claimant eligibility"):
                compute(claim)
            claim["diesel_other_use_reviewed"] = True
            main, activities = compute(claim)
            self.assertEqual((main["diesel_credit"], activities[0]["diesel_use_type"]),
                             (Decimal("48.60"), use_type))

        data = fuel_sample()
        data["form_4136"]["activities"][1]["diesel_use_type"] = "14"
        data["form_4136"]["diesel_other_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "66.90"
        data["overpayment"] = dict(credit="0", refund="26.90")
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in PdfReader(BytesIO(review_pdf(**data))).get_fields().items()}
        self.assertEqual(fields["Form4136A2", "f1_63[0]"], "14")

    def test_diesel_type6_or7_requires_specific_review(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][1]["diesel_use_type"] = "6"
        with self.assertRaisesRegex(ValueError, "type 6 qualified local-bus"):
            compute(claim)

    def test_commercial_fishing_gasoline_calculation_and_forms(self):
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            fishing_gas_gallons="10", fishing_gas_cost="31.25")
        data["form_4136"]["fishing_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "68.73"
        data["overpayment"] = dict(credit="0", refund="28.73")
        main, activities = compute(data["form_4136"])
        self.assertEqual(activities[0]["fishing_gas_credit"], Decimal("1.83"))
        self.assertEqual(main["total"], Decimal("68.73"))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        for form, values in (("Form4136", {"f1_17[0]": "4", "f1_19[0]": "10",
                                            "f1_20[0]": "343", "f1_21[0]": "75",
                                            "f1_22[0]": "20", "f1_23[0]": "13"}),
                             ("Form4136A1", {"f1_16[0]": "4", "f1_18[0]": "10",
                                              "f1_19[0]": "343", "f1_20[0]": "75",
                                              "f1_21[0]": "20", "f1_22[0]": "13"})):
            for field, expected in values.items():
                self.assertEqual(fields[form, field], expected)

    def test_commercial_fishing_use_requires_reviewed_purpose(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(fishing_gas_gallons="10", fishing_gas_cost="31.25")
        with self.assertRaisesRegex(ValueError, "boat engaged in commercial fishing"):
            compute(claim)

    def test_type8_diesel_use_is_reviewed_and_printed_per_activity(self):
        data = fuel_sample()
        diesel_activity = data["form_4136"]["activities"][1]
        diesel_activity["diesel_use_type"] = "8"
        data["form_4136"]["diesel_type8_use_reviewed"] = True
        main, activities = compute(data["form_4136"])
        self.assertEqual(main["total"], Decimal("66.90"))
        self.assertEqual(activities[1]["diesel_use_type"], "8")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        self.assertEqual(fields["Form4136A2", "f1_63[0]"], "8")
        self.assertEqual(fields["Form4136A2", "f1_65[0]"], "200")
        self.assertEqual(fields["Form4136A2", "f1_69[0]"], "690")
        self.assertEqual(fields["Form4136A2", "f1_70[0]"], "15")
        self.assertEqual(fields["Form4136A2", "f1_71[0]"], "48")
        self.assertEqual(fields["Form4136A2", "f1_72[0]"], "60")

    def test_main_type_box_stays_blank_when_activities_use_different_types(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][0].update(diesel_gallons="100", diesel_cost="300")
        claim["activities"][1]["diesel_use_type"] = "8"
        claim["diesel_type8_use_reviewed"] = True
        main, _ = compute(claim)
        self.assertIsNone(main["diesel_use_type"])

    def test_type8_diesel_requires_explicit_review_and_rejects_other_types(self):
        claim = fuel_sample()["form_4136"]
        claim["activities"][1]["diesel_use_type"] = "8"
        with self.assertRaisesRegex(ValueError, "Review that type 8"):
            compute(claim)
        claim["diesel_type8_use_reviewed"] = True
        claim["diesel_type67_use_reviewed"] = True
        claim["activities"][1]["diesel_use_type"] = "5"
        with self.assertRaisesRegex(ValueError, "type of use 2, 6, 7, 8, 11, 13, 14, or 15"):
            compute(claim)

    def test_eligible_bus_diesel_uses_reduced_credit_rate(self):
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            bus_diesel_gallons="10", bus_diesel_cost="34.50")
        data["form_4136"]["bus_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "68.60"
        data["overpayment"] = dict(credit="0", refund="28.60")
        main, _ = compute(data["form_4136"])
        self.assertEqual((main["bus_diesel_credit"], main["total"]),
                         (Decimal("1.70"), Decimal("68.60")))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        for form, field, expected in (("Form4136", "f1_85[0]", "10"),
                                      ("Form4136", "f1_86[0]", "34"),
                                      ("Form4136", "f1_87[0]", "50"),
                                      ("Form4136", "f1_88[0]", "1"),
                                      ("Form4136", "f1_89[0]", "70"),
                                      ("Form4136A1", "f1_84[0]", "10"),
                                      ("Form4136A1", "f1_85[0]", "34"),
                                      ("Form4136A1", "f1_86[0]", "50"),
                                      ("Form4136A1", "f1_87[0]", "1"),
                                      ("Form4136A1", "f1_88[0]", "70")):
            self.assertEqual(fields[form, field], expected)

    def test_bus_diesel_requires_eligibility_attestation(self):
        data = fuel_sample()["form_4136"]
        data["activities"][0].update(bus_diesel_gallons="10", bus_diesel_cost="34.50")
        with self.assertRaisesRegex(ValueError, "intercity or local bus"):
            compute(data)

    def test_train_diesel_credit_and_schedule_a_lines(self):
        data = fuel_sample()
        data["form_4136"]["activities"][0].update(
            train_diesel_gallons="10", train_diesel_cost="34.50")
        data["form_4136"]["train_use_reviewed"] = True
        data["inputs"]["fuel_credit"] = "69.33"
        data["overpayment"] = dict(credit="0", refund="29.33")
        main, _ = compute(data["form_4136"])
        self.assertEqual((main["train_diesel_credit"], main["total"]),
                         (Decimal("2.43"), Decimal("69.33")))
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        for form, field, expected in (("Form4136", "f1_77[0]", "10"),
                                      ("Form4136", "f1_78[0]", "34"),
                                      ("Form4136", "f1_79[0]", "50"),
                                      ("Form4136", "f1_80[0]", "2"),
                                      ("Form4136", "f1_81[0]", "43"),
                                      ("Form4136A1", "f1_76[0]", "10"),
                                      ("Form4136A1", "f1_77[0]", "34"),
                                      ("Form4136A1", "f1_78[0]", "50"),
                                      ("Form4136A1", "f1_79[0]", "2"),
                                      ("Form4136A1", "f1_80[0]", "43"),
                                      ("Form4136", "f4_124[0]", "69"),
                                      ("Form4136", "f4_125[0]", "33")):
            self.assertEqual(fields[form, field], expected)

    def test_train_use_requires_reviewed_purpose(self):
        data = fuel_sample()["form_4136"]
        data["activities"][0].update(train_diesel_gallons="10", train_diesel_cost="34.50")
        with self.assertRaisesRegex(ValueError, "used in trains"):
            compute(data)

    def test_farm_use_gasoline_and_diesel_are_routed_to_their_form_lines(self):
        data = fuel_sample()
        activity = data["form_4136"]["activities"][0]
        activity.update(farm_gas_gallons="10", farm_gas_cost="31.25",
                        farm_diesel_gallons="20", farm_diesel_cost="69.00")
        data["form_4136"]["farm_use_reviewed"] = True
        main, activities = compute(data["form_4136"])
        self.assertEqual((main["farm_gas_credit"], main["farm_diesel_credit"], main["total"]),
                         (Decimal("1.83"), Decimal("4.86"), Decimal("73.59")))
        self.assertEqual(activities[0]["farm_gas_gallons"], Decimal("10"))
        # Base total is 66.90; farm use adds 1.83 + 4.86, or 73.59 in total.
        data["inputs"]["fuel_credit"] = "73.59"
        data["overpayment"] = dict(credit="0", refund="33.59")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        fields = {(key.split(".")[0], key.split(".")[-1]): value.get("/V")
                  for key, value in reader.get_fields().items()}
        for form, field, expected in (("Form4136", "f1_15[0]", "10"),
                                      ("Form4136", "f1_20[0]", "343"),
                                      ("Form4136", "f1_21[0]", "75"),
                                      ("Form4136", "f1_22[0]", "20"),
                                      ("Form4136", "f1_23[0]", "13"),
                                      ("Form4136", "f1_69[0]", "20"),
                                      ("Form4136", "f1_70[0]", "759"),
                                      ("Form4136", "f1_71[0]", "15"),
                                      ("Form4136", "f1_72[0]", "53"),
                                      ("Form4136", "f1_73[0]", "46"),
                                      ("Form4136A1", "f1_14[0]", "10"),
                                      ("Form4136A1", "f1_19[0]", "343"),
                                      ("Form4136A1", "f1_20[0]", "75"),
                                      ("Form4136A1", "f1_21[0]", "20"),
                                      ("Form4136A1", "f1_22[0]", "13"),
                                      ("Form4136A1", "f1_68[0]", "20"),
                                      ("Form4136A1", "f1_69[0]", "69"),
                                      ("Form4136A1", "f1_70[0]", "00"),
                                      ("Form4136A1", "f1_71[0]", "4"),
                                      ("Form4136A1", "f1_72[0]", "86")):
            self.assertEqual(fields[form, field], expected)
        self.assertEqual(fields["topmostSubform[0]", "f1_43[0]"], "73.59")

    def test_farm_use_requires_reviewed_qualifying_purpose(self):
        data = fuel_sample()["form_4136"]
        data["activities"][0].update(farm_gas_gallons="10", farm_gas_cost="31.25",
                                     farm_diesel_gallons="0", farm_diesel_cost="0")
        with self.assertRaisesRegex(ValueError, "farming purposes"):
            compute(data)

    def test_multiple_activities(self):
        # 100 x .183 + 200 x .243 = 66.90. Payments 266.90 less 240 tax = 26.90.
        data = fuel_sample()
        review = review_text(**data)
        self.assertEqual(review["lines"]["25"], "26.90")
        reader = PdfReader(BytesIO(review_pdf(**data)))
        self.assertEqual(len(reader.pages), 13)
        fields = {(k.split(".")[0], k.split(".")[-1]): v.get("/V") for k, v in reader.get_fields().items()}
        for key, value in {"f1_3":"2", "f1_6":"238910", "f1_7":"Beta", "f1_12":"100",
                           "f1_21":"50", "f1_64":"2", "f1_66":"200", "f1_71":"15",
                           "f4_124":"66", "f4_125":"90"}.items():
            self.assertEqual(fields["Form4136", key + "[0]"], value)
        self.assertEqual(fields["Form4136A1", "f4_39[0]"], "18")
        self.assertEqual(fields["Form4136A2", "f4_39[0]"], "48")
        self.assertEqual(fields["Form4136A2", "f4_40[0]"], "60")
        self.assertEqual(fields["topmostSubform[0]", "f1_43[0]"], "66.90")

    def test_single_and_rounding(self):
        data = fuel_sample()
        data["form_4136"]["activities"].pop()
        data["form_4136"]["activities"][0]["gas_gallons"] = "5"
        data["inputs"]["fuel_credit"] = "0.92"
        del data["overpayment"]
        self.assertEqual(len(PdfReader(BytesIO(review_pdf(**data))).pages), 5)

    def test_invalid_claim(self):
        data = fuel_sample()
        data["inputs"]["fuel_credit"] = "67"
        with self.assertRaisesRegex(ValueError, "23e"):
            review_text(**data)
        for changes in (dict(code="ABC123"), dict(gas_cost="0"), dict(gas_gallons="-1"),
                        dict(diesel_cost="1"), dict(equipment=""), dict(gas_gallons="NaN")):
            claim = fuel_sample()["form_4136"]
            claim["activities"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compute(claim)
        with self.assertRaises(ValueError):
            compute(dict(fuel_sample()["form_4136"], reviewed=False))
