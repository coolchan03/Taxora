import unittest

from taxora.field_map_generated import field_for
from taxora.form_screens import TITLES, available_forms, print_values, sections_for
from taxora.return_entry_screen import build_entry_screen


class FormScreenTests(unittest.TestCase):
    def test_every_checked_map_has_a_screen(self):
        forms = available_forms()
        self.assertGreaterEqual(len(forms), 17)
        for form in forms:
            s = sections_for(form)
            self.assertTrue(s)
            for section in s:
                for f in section.fields:
                    page, line = int(f.name.split(":")[1][1:]), f.line
                    field_for(form, 2025, page, line)  # every screen line maps to a reviewed PDF field

    def test_schedule_c_screen(self):
        s = sections_for("1040sc")
        self.assertEqual([x.title for x in s], ["Schedule C (Form 1040) page 1", "Schedule C (Form 1040) page 2"])
        lines = [f.line for f in s[0].fields]
        self.assertEqual(lines[:3], ["1", "2", "3"])
        self.assertLess(lines.index("16a"), lines.index("16b"))
        self.assertLess(lines.index("9"), lines.index("10"))
        caps = {f.line: f.caption for f in s[0].fields}
        self.assertEqual(caps["8"], "Advertising")
        self.assertTrue(all(c.startswith("Line ") or len(c) > 3 for c in caps.values()))  # unreadable captions fall back to "Line N"
        self.assertTrue(all(c for c in caps.values()))

    def test_k1_and_8949_text_lines(self):
        from taxora.form_screens import is_text_line, print_values
        self.assertTrue(is_text_line("1065sk1", "14.1.code"))
        self.assertTrue(is_text_line("1065sk1", "J.profit.begin"))
        self.assertFalse(is_text_line("1065sk1", "14.1.amount"))
        self.assertTrue(is_text_line("8949", "r3.f"))
        self.assertFalse(is_text_line("8949", "r3.d"))
        out = print_values("8949", {"8949:p1:name": "Pat Example", "8949:p1:r1.d": "100", "8949:p1:r1.c": "01/02/2025"})
        self.assertEqual(out, {(1, "name"): "Pat Example", (1, "r1.d"): "100.00", (1, "r1.c"): "01/02/2025"})
        with self.assertRaises(ValueError):
            print_values("8949", {"8949:p1:r1.d": "abc"})
        kinds = {f.line: f.kind for sec in sections_for("1065sk1") for f in sec.fields}
        self.assertEqual((kinds["14.1.code"], kinds["14.1.amount"], kinds["A"]), ("text", "money", "text"))

    def test_schedule_l_and_m_keys(self):
        from taxora.form_screens import is_text_line, print_values
        self.assertFalse(is_text_line("1120s", "M1.3"))
        self.assertFalse(is_text_line("1120s", "L1.b"))
        self.assertEqual(print_values("1120s", {"1120s:p4:L1.b": "5000", "1120s:p5:M1.1": "12000"}),
                         {(4, "L1.b"): "5000.00", (5, "M1.1"): "12000.00"})
        names = {f.line for sec in sections_for("1120s") for f in sec.fields}
        self.assertIn("L27.d", names)
        self.assertIn("M2.d.8", names)
        self.assertIn("M1.8", names)

    def test_check_boxes(self):
        from taxora.form_screens import is_check_line, print_values
        self.assertTrue(is_check_line("8949", "box.A"))
        self.assertTrue(is_check_line("1065sk1", "G.limited"))
        self.assertTrue(is_check_line("1065sk1", "16"))
        self.assertFalse(is_check_line("1065sk1", "1"))
        self.assertTrue(is_check_line("1120ssk", "14"))
        self.assertFalse(is_check_line("1120ssk", "1"))
        self.assertEqual(print_values("8949", {"8949:p1:box.B": "X"}), {(1, "box.B"): "X"})
        with self.assertRaises(ValueError):
            print_values("8949", {"8949:p1:box.B": "yes"})
        kinds = {f.line: (f.kind, f.choices) for sec in sections_for("8949") for f in sec.fields}
        self.assertEqual(kinds["box.A"], ("choice", ("X",)))

    def test_6765_screen_and_check_boxes(self):
        from taxora.form_screens import is_text_line, print_values
        s = sections_for("6765")
        self.assertEqual([x.title for x in s], ["Form 6765 page 1", "Form 6765 page 2"])
        fields = {f.name: f for sec in s for f in sec.fields}
        self.assertEqual(fields["6765:p1:1"].caption, "Certain amounts paid or incurred to energy consortia (see instructions)")
        self.assertEqual(fields["6765:p1:cb1"].kind, "choice")
        self.assertEqual(fields["6765:p1:cb1"].caption, "A - Electing the reduced credit under section 280C - Yes")
        self.assertEqual(fields["6765:p1:cb2"].caption, "A - Electing the reduced credit under section 280C - No")
        self.assertEqual(fields["6765:p2:cb1"].caption, "33a - Qualified small business electing the payroll tax credit")
        self.assertTrue(is_text_line("6765", "6"))
        self.assertFalse(is_text_line("6765", "13"))
        self.assertEqual(print_values("6765", {"6765:p1:6": "0.1234", "6765:p1:13": "1200",
                                               "6765:p2:cb1": "X"}),
                         {(1, "6"): "0.1234", (1, "13"): "1200.00", (2, "cb1"): "X"})

    def test_unchecked_map_has_no_screen(self):
        with self.assertRaises(ValueError):
            sections_for("9999")

    def test_values_flow_to_print_values(self):
        s = sections_for("1040sc")
        model = build_entry_screen({"1040sc:p1:8": "1200.5", "1040sc:p1:7": "9000"}, tax_year=2025, sections=s)
        self.assertTrue(model.ready)
        vals = print_values("1040sc", {"1040sc:p1:8": "1200.5", "1040sc:p1:7": "9000", "1040sc:p1:9": ""})
        self.assertEqual(vals, {(1, "8"): "1200.50", (1, "7"): "9000.00"})
        for bad in ({"1040sc:p1:8": "12.345"}, {"1040sc:p1:8": "abc"}, {"1040sd:p1:8": "1"}):
            with self.assertRaises(ValueError):
                print_values("1040sc", bad)

    def test_4868_money_lines_and_2441_ratio_line(self):
        from taxora.form_screens import is_ratio_line, is_text_line, print_values
        self.assertFalse(is_text_line("4868", "4"))
        self.assertFalse(is_text_line("4868", "7"))
        self.assertEqual(print_values("4868", {"4868:p1:4": "12000", "4868:p1:7": "3000"}),
                         {(1, "4"): "12000.00", (1, "7"): "3000.00"})
        self.assertTrue(is_ratio_line("2441", "8"))
        self.assertEqual(print_values("2441", {"2441:p1:8": "0.20"}), {(1, "8"): "0.20"})

    def test_8810_and_1065x_screens(self):
        self.assertEqual([x.title for x in sections_for("8810")], ["Form 8810 page 1"])
        self.assertEqual([x.title for x in sections_for("1065x")],
                         ["Form 1065-X page 1", "Form 1065-X page 2", "Form 1065-X page 3", "Form 1065-X page 4"])
        self.assertEqual(len([f for sec in sections_for("8810") for f in sec.fields]), 20)
        self.assertEqual(len([f for sec in sections_for("1065x") for f in sec.fields]), 221)
        fields = {f.name: f for sec in sections_for("1065x") for f in sec.fields}
        self.assertIn("Part I", fields["1065x:p1:cb1"].caption)
        self.assertIn("Line 1", fields["1065x:p2:1.a"].caption)
        self.assertIn("Part III", fields["1065x:p3:1.a"].caption)

    def test_titles_cover_every_map_file(self):
        import glob, os
        files = {os.path.basename(f)[:-10] for f in glob.glob("data/pdf_field_maps/*-2025.json")
                }
        self.assertEqual(files, set(TITLES))

    def test_hand_written_captions_replace_machine_read_ones(self):
        fields = {f.name: f for sec in sections_for("1040") for f in sec.fields}
        self.assertEqual(fields["1040:p1:w14"].caption, "Your first name and middle initial")
        self.assertEqual(fields["1040:p1:w16"].caption, "Your social security number")
        self.assertEqual(fields["1040:p1:cb10"].caption, "Filing status: Married filing jointly")
        self.assertEqual(fields["1040:p1:w31"].caption, "Dependent 1: first name")
        self.assertEqual(fields["1040:p2:w3"].caption, "Line 35b: routing number")
        self.assertEqual(fields["1040:p2:cb18"].caption, "Third party designee: Yes")
        self.assertEqual(fields["1040:p1:cb52"].caption, "Line 7b: Schedule D not required")

    def test_schedule_b_hand_written_captions(self):
        fields = {f.name: f for sec in sections_for("1040sb") for f in sec.fields}
        self.assertEqual(fields["1040sb:p1:w2"].caption, "Your social security number")
        self.assertEqual(fields["1040sb:p1:w4"].caption, "Part I, line 1, row 1: interest amount")
        self.assertEqual(fields["1040sb:p1:w63"].caption, "Part II, line 5, row 8: ordinary dividend amount")
        self.assertEqual(fields["1040sb:p1:cb6"].caption,
                         "Line 8: foreign trust distribution, grantor or transferor - No")
        for name, f in fields.items():
            if ":w" in name or ":cb" in name:
                self.assertNotIn("field", f.caption.lower().split(":")[0], name)

    def test_schedule_e_hand_written_captions(self):
        fields = {f.name: f for sec in sections_for("1040se") for f in sec.fields}
        self.assertEqual(fields["1040se:p1:cb7"].caption, "Line 2: qualified joint venture (QJV), property C")
        self.assertEqual(fields["1040se:p1:w22"].caption, "Line 6: Auto and travel, property B")
        self.assertEqual(fields["1040se:p1:w50"].caption, "Line 19: Other expenses, property C")
        self.assertEqual(fields["1040se:p2:cb14"].caption, "Line 28, row D: (f) any amount is not at risk")
        self.assertIn("(h) passive income", fields["1040se:p2:w36"].caption)
        self.assertIn("leave blank", fields["1040se:p2:w35"].caption)
        self.assertNotIn("leave blank", fields["1040se:p2:w36"].caption)
        self.assertEqual(fields["1040se:p2:w69"].caption, "Line 38: (e) income from Schedules Q, line 3b")

    def test_schedules_se_1_2_3_a_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertIn("not a fillable amount", cap("1040sse", "p1:w3"))
        self.assertEqual(cap("1040s3", "p1:w4"), "Line 13z: other refundable credits, list type")
        self.assertIn("Line 18", cap("1040sa", "p1:cb3"))
        self.assertEqual(cap("1040s1", "p1:cb2"), "Line 4: other gains or losses include Form 4684")
        self.assertEqual(cap("1040s1", "p2:w1"), "Line 19b: alimony recipient's SSN")
        self.assertEqual(cap("1040s2", "p1:cb7"), "Line 1f: 20% EP (iii) Line 1d")
        self.assertEqual(cap("1040s2", "p2:w2"), "Line 17z: any other taxes, list type")

    def test_schedules_c_d_f_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertEqual(cap("1040sc", "p1:cb11"), "Line 1: income was reported on Form W-2 and Statutory employee box was checked")
        self.assertEqual(cap("1040sc", "p1:cb13"), "Line 32b: some investment is not at risk")
        self.assertEqual(cap("1040sc", "p2:cb12"), "Line 47b: is the evidence written? - Yes")
        self.assertEqual(cap("1040sc", "p2:w25"), "Part V, row 1: other business expense (amount)")
        self.assertEqual(cap("1040sd", "p1:w6"), "Part I, line 1a (Form 1099-B/1099-DA, basis reported, no adjustments): (h) gain or (loss)")
        self.assertIn("leave blank", cap("1040sd", "p1:w5"))
        self.assertNotIn("leave blank", cap("1040sd", "p1:w9"))
        self.assertEqual(cap("1040sd", "p2:cb6"), "Line 22: qualified dividends on Form 1040 line 3a? - No")
        self.assertEqual(cap("1040sf", "p1:cb9"), "Line 6c: election to defer to 2026 is attached")
        self.assertEqual(cap("1040sf", "p1:w11"), "Line 32f: other expenses, specify")

    def test_form_1120_hand_written_captions(self):
        def cap(key):
            return {f.name: f for sec in sections_for("1120") for f in sec.fields}[f"1120:{key}"].caption
        self.assertEqual(cap("p1:w4"), "Name of corporation")
        self.assertEqual(cap("p1:cb10"), "Line 34: Form 2220 is attached")
        self.assertEqual(cap("p2:w77"), "Schedule C line 1: (c) special deductions")
        self.assertEqual(cap("p2:w2"), "Schedule C line 1: (a) dividends and inclusions")
        self.assertIn("not a fillable amount", cap("p2:w1"))
        self.assertIn("leave blank", cap("p2:w44"))
        self.assertEqual(cap("p2:w76"), "Schedule C line 24 (total special deductions): (c) special deductions")
        self.assertEqual(cap("p4:w9"), "Question 5a, row 1: (iv) percentage owned in voting stock")
        self.assertEqual(cap("p5:cb2"), "Question 13: total receipts and assets less than $250,000 - No")
        self.assertEqual(cap("p5:cb50"), "Question 32: reserved for future use - No")

    def test_form_1065_hand_written_captions(self):
        def cap(key):
            return {f.name: f for sec in sections_for("1065") for f in sec.fields}[f"1065:{key}"].caption
        self.assertEqual(cap("p1:w5"), "Name of partnership")
        self.assertEqual(cap("p1:cb11"), "Item K (2): grouped activities for section 469 passive activity purposes")
        self.assertEqual(cap("p2:cb5"), "Question 1e: entity type - Foreign partnership")
        self.assertEqual(cap("p2:w26"), "Question 3b, row 1: (v) maximum percentage owned in profit, loss or capital")
        self.assertEqual(cap("p3:w5"), "Question 14: number of Forms 8805 filed")
        self.assertEqual(cap("p4:w17"), "Designation of designated individual: U.S. phone number")
        self.assertEqual(cap("p5:w3"), "Line 13d(2): section 59(e)(2) expenditures, amount")

    def test_form_1120s_hand_written_captions(self):
        def cap(key):
            return {f.name: f for sec in sections_for("1120s") for f in sec.fields}[f"1120s:{key}"].caption
        self.assertEqual(cap("p1:w4"), "Item A: S election effective date")
        self.assertEqual(cap("p1:cb8"), "Item H (5): S election termination or revocation")
        self.assertEqual(cap("p2:w8"), "Question 4a, row 1: (v) date a Qualified Subchapter S Subsidiary election was made (if 100% owned)")
        self.assertEqual(cap("p2:cb22"), "Question 11: total receipts and total assets both less than $250,000? - No")
        self.assertEqual(cap("p3:w8"), "Schedule K line 13g: other credits, type")

    def test_form_4562_hand_written_captions(self):
        def cap(key):
            return {f.name: f for sec in sections_for("4562") for f in sec.fields}[f"4562:{key}"].caption
        self.assertEqual(cap("p1:cb1"), "Line 18: electing to group assets placed in service this year into one or more general asset accounts")
        self.assertIn("leave blank", cap("p1:w10"))
        self.assertNotIn("leave blank", cap("p1:w52"))
        self.assertIn("not fillable", cap("p1:w50"))
        self.assertEqual(cap("p1:w49"), "Line 19g 25-year property: (e) convention")
        self.assertEqual(cap("p2:w10"), "Line 26, row 1: (h) depreciation deduction")
        self.assertEqual(cap("p2:cb19"), "Line 34, vehicle 6: was the vehicle available for personal use during off-duty hours? - No")
        self.assertEqual(cap("p2:w77"), "Line 33, vehicle 6: total miles driven (add lines 30 through 32)")
        self.assertEqual(cap("p3:w12"), "Line 42, row 2: (f) amortization for this year")

    def test_forms_8582_and_4797_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertEqual(cap("8582", "p1:w4"), "Part IV, row 1: name of activity")
        self.assertIn("leave blank", cap("8582", "p1:w38"))
        self.assertNotIn("leave blank", cap("8582", "p1:w36"))
        self.assertEqual(cap("8582", "p2:w125"), "Part VIII, total: (c) allowed loss")
        self.assertIn("not fillable", cap("8582", "p2:w67"))
        self.assertEqual(cap("8582", "p3:w7"), "Part IX, activity 1, line 1c: (d) unallowed loss")
        self.assertEqual(cap("4797", "p1:w9"), "Line 2, row 1: (g) gain or (loss): subtract (f) from the sum of (d) and (e)")
        self.assertEqual(cap("4797", "p1:w58"), "Line 10, row 4: (g) gain or (loss): subtract (f) from the sum of (d) and (e)")
        self.assertEqual(cap("4797", "p2:w13"), "Line 20 gross sales price: property B")
        self.assertEqual(cap("4797", "p2:w75"), "Line 29b the smaller of line 24 or 29a: property D")

    def test_forms_2210_and_8962_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertEqual(cap("2210", "p1:cb7"), "Part II, box E: filed or are filing a joint return for 2024 or 2025, but not both years")
        self.assertEqual(cap("2210", "p2:w1"), "Part III line 10 required installments: (b) 6/15/25")
        self.assertIn("leave blank", cap("2210", "p2:w21"))
        self.assertEqual(cap("2210", "p3:w8"), "Schedule AI line 3 annualized income (line 1 times line 2): (b) 1/1/25-5/31/25")
        self.assertIn("preprinted", cap("2210", "p3:w4"))
        self.assertEqual(cap("8962", "p1:w81"), "Line 23 December: monthly (f) advance payment of PTC (Form(s) 1095-A)")
        self.assertEqual(cap("8962", "p2:w22"), "Line 33, allocation 4: (a) policy number (Form 1095-A, line 2)")
        self.assertEqual(cap("8962", "p2:w36"), "Line 36, alternative entries for your spouse's SSN: (b) alternative monthly contribution amount")

    def test_forms_8825_and_8908_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertEqual(cap("8825", "p1:w3"), "Line 1, property A: (a) physical address of each property (street, city, state, ZIP code)")
        self.assertEqual(cap("8825", "p1:w23"), "Line 2a gross rents: property B")
        self.assertIn("leave blank", cap("8825", "p1:w70"))
        self.assertEqual(cap("8825", "p1:w88"), "Line 22b, row 3: (2) employer identification number")
        self.assertEqual(cap("8825", "p2:w29"), "Page 2 line 2a gross rents: property F")
        self.assertEqual(cap("8825", "p2:w88"), "Page 2 line 19 income or (loss) from each rental real estate property: property H")
        self.assertEqual(cap("8908", "p1:cb4"), "Question B: had a basis in a qualified new energy efficient home before it was acquired as a residence? - No")
        self.assertEqual(cap("8908", "p2:w3"), "Part II, row 1: (b) state where certifier is located")
        self.assertEqual(cap("8908", "p2:w32"), "Part II, row 8: (a) name of issuing certifier")
        self.assertIn("leave blank", cap("8908", "p2:w156"))
        self.assertEqual(cap("8908", "p3:w60"), "Part III, row 20: (d) ZIP code")

    def test_form_4684_hand_written_captions(self):
        def cap(key):
            return {f.name: f for sec in sections_for("4684") for f in sec.fields}[f"4684:{key}"].caption
        self.assertEqual(cap("p1:w4"), "Section A: FEMA disaster declaration number, EM-")
        self.assertEqual(cap("p1:w44"), "Section A line 9 subtract line 3 from line 8 (if zero or less, enter -0-): property D")
        self.assertEqual(cap("p2:w28"), "Section B Part I line 27 subtract line 21 from line 26 (if zero or less, enter -0-): property B")
        self.assertEqual(cap("p2:w49"), "Line 35 totals: (b)(ii) losses - income-producing property")
        self.assertEqual(cap("p4:w13"), "Section D Part II line 57: repayment arrangements or evidence (continued)")

    def test_forms_5695_and_8283_hand_written_captions(self):
        def cap(form, key):
            return {f.name: f for sec in sections_for(form) for f in sec.fields}[f"{form}:{key}"].caption
        self.assertEqual(cap("5695", "p1:w7"), "Part I home address: ZIP code")
        self.assertEqual(cap("5695", "p2:w12"), "Line 19d(i): Qualified Manufacturer Identification Number of the door (second part)")
        self.assertEqual(cap("5695", "p3:w39"), "Line 25d(ii): Qualified Manufacturer Identification Number of the enabling property")
        self.assertEqual(cap("5695", "p4:cb4"), "Line 32b: condominium or cooperative with a fractional share of the improvements or expenditures")
        self.assertEqual(cap("8283", "p1:cb12"), "Section B Part I line 2: type of property donated - b(1) Certified historic structure")
        self.assertEqual(cap("8283", "p1:w68"), "Section B line 3, property C: (i) amount claimed as a deduction")
        self.assertEqual(cap("8283", "p2:cb8"), "Part V: does the organization intend to use the property for an unrelated use? - No")


class Captions8933And8990(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("Line 4c(i): Latitude - sign", cap("8933", "8933:p1:w11"))
        self.assertIn("Line 33", cap("8933", "8933:p2:cb29"))
        self.assertIn("Yes", cap("8933", "8933:p2:cb29"))
        self.assertIn("Line 7c: (iv)", cap("8933", "8933:p4:w14"))
        self.assertIn("Schedule A line 43 row 6: (b) EIN", cap("8990", "8990:p3:w47"))
        self.assertIn("Schedule B line 46 total: (d)", cap("8990", "8990:p3:w79"))
        for form in ("8933", "8990"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [])


class Captions1116And8839And8863(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("Category g", cap("1116", "1116:p1:cb4"))
        self.assertIn("Line 3g", cap("1116", "1116:p1:w77"))
        self.assertIn("Part II country C: (u)", cap("1116", "1116:p1:w76"))
        self.assertIn("Child 3", cap("8839", "8839:p1:w16"))
        self.assertIn("Line 27: Decimal", cap("8839", "8839:p2:w12"))
        self.assertIn("Line 22b(4)", cap("8863", "8863:p2:w30"))
        self.assertIn("Line 26", cap("8863", "8863:p2:cb16"))
        for form in ("1116", "8839", "8863"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [])


class CaptionsSecondBatch(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("column C", cap("8995a", "8995a:p1:w10"))
        self.assertIn("shaded", cap("8995a", "8995a:p1:w37"))
        self.assertIn("Part II line 2 person 3: (d)", cap("2441", "2441:p1:w26"))
        self.assertIn("Line 8: Decimal", cap("2441", "2441:p1:8"))
        self.assertIn("Line 26d", cap("1120h", "1120h:p1:cb9"))
        self.assertIn("shaded", cap("1120sd", "1120sd:p1:w3"))
        self.assertIn("Line 10", cap("1065sd", "1065sd:p1:w34"))
        for form in ("8995a", "2441", "1120h", "1120sd", "1065sd"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [])


class CaptionsThirdBatch(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("Line 1 row 5: (f)", cap("8919", "8919:p1:w27"))
        self.assertIn("Part II line 8", cap("8824", "8824:p1:w8"))
        self.assertIn("Line 26", cap("8824", "8824:p2:w9"))
        self.assertIn("row E: (d)", cap("4137", "4137:p1:w22"))
        self.assertIn("Line 5b", cap("7004", "7004:p1:cb8"))
        self.assertIn("Line 29e", cap("6252", "6252:p1:cb11"))
        self.assertIn("preprinted", cap("8864", "8864:p1:w16"))
        for form in ("8919", "8824", "4137", "7004", "6252", "8864"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [])


class CaptionsFourthBatch(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        # 1040 dependents table: rows are first name, last name, SSN, relationship; columns are dependents 1-4
        self.assertEqual(cap("1040", "1040:p1:w31"), "Dependent 1: first name")
        self.assertEqual(cap("1040", "1040:p1:w35"), "Dependent 1: last name")
        self.assertEqual(cap("1040", "1040:p1:w39"), "Dependent 1: SSN")
        self.assertEqual(cap("1040", "1040:p1:w43"), "Dependent 1: relationship to you")
        self.assertEqual(cap("1040", "1040:p1:w46"), "Dependent 4: relationship to you")
        self.assertIn("Dependent 4: credit for other dependents", cap("1040", "1040:p1:cb40"))
        self.assertIn("column (b)", cap("8829", "8829:p1:w15"))
        self.assertIn("Line 3c", cap("8888", "8888:p1:cb6"))
        self.assertIn("Line 1 row v", cap("8995", "8995:p1:w17"))
        self.assertIn("line 7", cap("4868", "4868:p1:7"))
        self.assertIn("Line 10: Decimal", cap("8606", "8606:p1:w10"))
        for form in ("1040", "8995", "4868", "8606", "8829", "8888"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [])


class CaptionsFifthBatch(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("Married filing separately", cap("8615", "8615:p1:cb3"))
        self.assertIn("Your spouse", cap("8880", "8880:p1:w8"))
        self.assertIn("Line 15", cap("8814", "8814:p1:cb3"))
        self.assertIn("Line 19", cap("1040s8", "1040s8:p2:cb2"))
        self.assertIn("Credit Limit Worksheet line 3", cap("8396", "8396:p2:w3"))
        self.assertIn("Line B", cap("8941", "8941:p1:w4"))
        self.assertIn("Tax year ending - year", cap("1065sk1", "1065sk1:p1:w5"))
        self.assertIn("shaded", cap("8949", "8949:p1:w1"))
        for form in ("8615", "8880", "8814", "1040s8", "8396", "8941", "6251", "8949", "8960", "4952", "8801", "8911", "8936", "8959", "1065sk1", "1120ssk"):
            bad = [f.name for s in sections_for(form) for f in s.fields
                   if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
            self.assertEqual(bad, [], form)


class Captions1040es(unittest.TestCase):
    def test_hand_written(self):
        def cap(form, name):
            return next(f.caption for s in sections_for(form) for f in s.fields if f.name == name)
        self.assertIn("Line 14b", cap("1040es", "1040es:p8:cb4"))
        self.assertIn("payment 4: (f)", cap("1040es", "1040es:p9:w28"))
        self.assertIn("preprinted", cap("1040es", "1040es:p9:w1"))
        self.assertEqual(cap("1040es", "1040es:p10:w4"), "Payment voucher 4: Your social security number")
        self.assertEqual(cap("1040es", "1040es:p11:w1"), "Payment voucher 3: Amount of estimated tax you are paying by check or money order")
        self.assertEqual(cap("1040es", "1040es:p11:w42"), "Payment voucher 1: Foreign postal code")
        bad = [f.name for s in sections_for("1040es") for f in s.fields
               if (":w" in f.name or ":cb" in f.name) and ("field" in f.caption or "Check box" in f.caption)]
        self.assertEqual(bad, [])


class Captions3800(unittest.TestCase):
    def test_hand_written(self):
        names = {f.name: f.caption for s in sections_for("3800") for f in s.fields}
        # Part III row 1a (Form 3468, Part II): column (a) open, column (b) shaded
        row1a = sorted(k for k, v in names.items() if "Part III, line 1a (Form 3468, Part II)" in v)
        self.assertEqual(len(row1a), 10)
        shaded = [k for k in row1a if "shaded" in names[k]]
        self.assertEqual(len(shaded), 4)
        # Reserved rows are shaded end to end
        for k, v in names.items():
            if "(Reserved)" in v:
                self.assertIn("shaded", v)
        self.assertEqual(sum("Part V upper table" in v for v in names.values()), 150)
        self.assertEqual(sum("Part V lower table" in v for v in names.values()), 120)
        self.assertEqual(sum(v.startswith("Part VI, line") for v in names.values()), 315)
        bad = [k for k, v in names.items() if (":w" in k or ":cb" in k) and ("field" in v or "Check box" in v)]
        self.assertEqual(bad, [])


class CaptionsScorpK1(unittest.TestCase):
    def test_k1_boxes_have_names(self):
        caps = {f.name: f.caption for s in sections_for("1120ssk") for f in s.fields}
        self.assertEqual(caps["1120ssk:p1:1"], "Box 1: Ordinary business income (loss)")
        self.assertEqual(caps["1120ssk:p1:16.1.code"], "Box 16: Items affecting shareholder basis, row 1: code")
        self.assertIn("Item F1", caps["1120ssk:p1:F1"])
        self.assertFalse([k for k, v in caps.items() if v.startswith("Line ")])


class Captions1065K1(unittest.TestCase):
    def test_k1_boxes_have_names(self):
        caps = {f.name: f.caption for s in sections_for("1065sk1") for f in s.fields}
        self.assertEqual(caps["1065sk1:p1:4c"], "Box 4c: Total guaranteed payments")
        self.assertEqual(caps["1065sk1:p1:13.2.amount"], "Box 13: Other deductions, row 2: amount")
        self.assertIn("Item L: Ending capital account", caps["1065sk1:p1:L.ending"])
        self.assertIn("Box 16", caps["1065sk1:p1:16"])
        self.assertFalse([k for k, v in caps.items() if v.startswith("Line ")])


if __name__ == "__main__":
    unittest.main()
