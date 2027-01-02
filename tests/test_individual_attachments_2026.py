"""Supporting forms inside the 2026 Form 1040 review copy: every value sits in its printed box and ties."""
import re
import unittest
from io import BytesIO

from pypdf import PdfReader

from taxora import field_map_generated as maps, form1040_print_2026 as p26, individual_attachments_2026 as at, print_2026
from taxora.form4952 import investment_interest
from taxora.form8582 import form8582
from taxora.form8606_part3_roth import traditional_ira
from taxora.form8829_home_office import home_office
from taxora.form8839_adoption import adoption_credit
from taxora.form8880_savers_credit import savers_credit
from taxora.farm_rental_4835 import farm_rental_4835
from taxora.form2441_dependent_care import credit as care_credit
from taxora.form4137_unreported_tips import unreported_tips
from taxora.form6252 import form6252
from taxora.print_set import PrintSetError
from taxora.schedule_b import schedule_b
from taxora.schedule_c import schedule_c
from taxora.schedule_e import schedule_e_part1
from tests.test_year_2026_calculator_flow import PART3, ZERO, one, schedule_c_with_home_office, schedule_f_2026

HAVE_PDFS = all(print_2026.printable(f) for f in print_2026.PRINT_FORMS_2026)
NAMES = {"w_name": "Pat Sample", "w_ssn": "000-11-2222"}


def tips():
    return unreported_tips([{"received": "10000", "reported": "0"}], social_security_wages="180000", reviewed=True,
                           tax_year=2026)


def care():
    return care_credit(expenses_by_person=["4000"], earned_income="50000", spouse_earned_income="0",
                       married_filing_jointly=False, agi="50000", qualifying_persons=1, tax_liability_limit="9999",
                       reviewed=True, tax_year=2026)


def rental(name, rents="2000", cost="100"):
    return {"name": name, "rents": rents, "expenses": {"13a": cost}, "line22": "0"}


def business():
    return one(schedule_c=schedule_c_with_home_office("513"), form8829=home_office(
        area_business="200", area_total="2000", line8="50000", home_basis="250000", land_value="50000", reviewed=True,
        tax_year=2026))


C_ENTRIES = {"A": "Design", "B": "541400", "F.cash": True, "G.yes": True, "I.no": True, "1": "50000.00",
             "8": "1000.00", "16b": "300.00", "16c": "600.00", "48.1.text": "Dues", "48.1.amount": "100.00"}


class Lines(unittest.TestCase):
    def parts(self, result, entries=None):
        made, items, _ = at.attachments(result, entries)
        return {form: {key: text for (_, key), text in values.items()} for form, values, _ in made}, items

    def test_printed_decimal_boxes_get_digits_only(self):
        # The forms print "X ." (Form 2441 line 8) and "x 0." (Form 8880 line 9) themselves.
        saver = savers_credit(filing_status="single", persons={"a": {"iras": "3000", "deferrals": "0", "eligible": True}},
                              line4={"a": "0"}, line8_agi="26000", form1040_line18="900", schedule3_credits="0",
                              reviewed=True, tax_year=2026)
        parts, _ = self.parts(one(form2441=care(), form8880=saver))
        self.assertEqual(parts["2441"]["8"], "35")
        self.assertEqual((parts["8880"]["9"], parts["8880"]["10"], parts["8880"]["12"]), ("2", "400.00", "400.00"))

    def test_home_office_columns_and_line_30(self):
        parts, _ = self.parts(business(), {"1040sc": C_ENTRIES})
        self.assertEqual((parts["1040sc"]["30"], parts["1040sc"]["31"]), ("513.00", "47487.00"))
        self.assertEqual((parts["8829"]["12"], parts["8829"]["12.b"], parts["8829"]["36"]), ("0.00", "0.00", "513.00"))

    def test_detail_must_add_to_the_computed_total(self):
        with self.assertRaisesRegex(PrintSetError, "line 28 adds to 1400.00"):
            at.attachments(business(), {"1040sc": {k: v for k, v in C_ENTRIES.items() if k != "16c"}})

    def test_an_entry_cannot_replace_a_computed_line(self):
        with self.assertRaisesRegex(PrintSetError, "can't replace"):
            at.attachments(business(), {"1040sc": {"31": "1.00"}})
        with self.assertRaisesRegex(PrintSetError, "not a box"):
            at.attachments(business(), {"1040sc": {"999": "1.00"}})

    def test_blank_boxes_are_open_items(self):
        _, items = self.parts(business())
        self.assertIn("Schedule C (Form 1040): expense detail (lines 8 to 27b) is blank.", items)
        _, items = self.parts(business(), {"1040sc": C_ENTRIES})
        self.assertEqual(items, [])

    def test_schedule_e_columns_and_continuation(self):
        r = one(schedule_e=schedule_e_part1([rental(n) for n in "ABCD"], tax_year=2026))
        made, _, _ = at.attachments(r)
        pages = [{k: v for (_, k), v in values.items()} for form, values, _ in made if form == "1040se"]
        self.assertEqual(len(pages), 2)
        self.assertEqual((pages[0]["21"], pages[0]["21.B"], pages[0]["21.C"]), ("1900.00",) * 3)
        self.assertEqual((pages[0]["26"], pages[0]["23e"]), ("7600.00", "400.00"))
        self.assertEqual(pages[1], {"20": "100.00", "21": "1900.00"})

    def test_farm_rental_reaches_schedule_e_lines_40_and_41(self):
        r = one(form4835=farm_rental_4835(income={"1": "5000"}, expenses={"19b": "700"}, tax_year=2026))
        parts, _ = self.parts(r)
        self.assertEqual(parts["1040se"], {"40": "4300.00", "41": "4300.00"})
        self.assertEqual(r["schedule1"]["5"], "4300.00")

    def test_form5329_schedule_2_amounts_are_not_form_lines(self):
        parts, _ = self.parts(one(form5329={"5": "80.00", "18": "150.00"}))
        self.assertNotIn("5329", parts)

    def test_adoption_children_and_ratio(self):
        r = adoption_credit([{"expenses": "20000"}, {"expenses": "1000"}], magi="275080", line18_1040="3000",
                            reviewed=True, tax_year=2026)
        lines = at.form_lines("8839", r)
        self.assertEqual((lines["5"], lines["5.2"], lines["9.whole"], lines["9.decimals"]), ("20000.00", "1000.00", "0", "250"))
        self.assertEqual((lines["18a"], lines["8.yes"]), ("3000.00", "X"))
        lines = at.form_lines("8839", adoption_credit([{"expenses": "1000"}], magi="0", reviewed=True, tax_year=2026))
        self.assertNotIn("8", lines)
        self.assertEqual(lines["8.no"], "X")

    def test_every_computed_line_has_a_box(self):
        capital = {"schedule_d": {"part3": PART3}}
        sale = form6252(kind="capital_long", year_of_sale=True, line5="100000", line8="40000", line21="20000", tax_year=2026)
        loss = schedule_e_part1([{"name": "A", "rents": "0", "expenses": {"13a": "15000"}, "line22": "15000"}], tax_year=2026)
        ira = traditional_ira(nondeductible_contributions="7000", prior_basis="3000", year_end_value="30000",
                              distributions="5000", converted="5000", reviewed=True, tax_year=2026)
        r = one(capital=capital, form6252=[sale, sale], schedule_f=schedule_f_2026(), form8606=ira, form4137=tips(),
                schedule_e=loss, form8582=form8582(
                    filing_status="single", magi="100000", rental_income="0", rental_loss="-15000", rental_prior="0",
                    other_income="0", other_loss="0", other_prior="0", tax_year=2026))
        made, _, _ = at.attachments(r)
        self.assertEqual([form for form, _, _ in made], ["1040se", "1040sf", "4137", "8606", "6252", "6252", "8582"])
        self.assertEqual([left for _, _, left in made], [[]] * 7)

    def test_form4952_lines(self):
        lines = at.form_lines("4952", investment_interest(entries={"1": "100", "4a": "60"}, reviewed=True, tax_year=2026))
        self.assertEqual((lines["1"], lines["8"]), ("100.00", "60.00"))

    def test_sequence_numbers_and_keys_are_real(self):
        self.assertEqual(set(at.SOURCES.values()) - set(at.SEQUENCE), set())
        for form, groups in at.NEEDED.items():
            for keys in groups.values():
                for key in keys:
                    at.place(form, key)
        for form, sums in at.SUMS.items():
            for total, parts in sums:
                for key in (total, *parts):
                    at.place(form, key)


@unittest.skipUnless(HAVE_PDFS, "pinned 2026 PDFs are not in references/")
class Package(unittest.TestCase):
    def test_sequence_printed_on_each_form(self):
        for form, number in at.SEQUENCE.items():
            if form != "1040":
                text = PdfReader(print_2026.REFERENCE_DIR / print_2026.PRINT_FORMS_2026[form]).pages[0].extract_text()
                self.assertEqual(int(re.search(r"Sequence No\.\s*(\d+)", text)[1]), number, form)

    def test_set_is_ordered_indexed_named_and_stamped(self):
        r = one(lines=dict(ZERO, **{"1z": "50000", "2b": "1500", "3b": "200", "12e": "16100", "25d": "0"}),
                schedule_b=schedule_b(interest=[("Bank", "1500")], excludable="0", dividends=[("Fund", "200")], year=2026),
                form2441=care(), form4137=tips())
        entries = {"1040sb": {"1.1.payer": "Bank", "1.1.amount": "1500.00", "5.1.payer": "Fund", "5.1.amount": "200.00"}}
        pdf, manifest = p26.build(r, print_2026.REFERENCE_DIR, header=NAMES, entries=entries)
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040s2", "1040s3", "1040sb", "2441", "4137"])
        self.assertEqual(manifest["not_printed"], [])
        self.assertTrue(any("care provider" in item for item in manifest["open_items"]))
        pages = PdfReader(BytesIO(pdf)).pages
        self.assertEqual(len(pages), manifest["pages"])
        for f in manifest["forms"][1:]:
            self.assertIn("Pat Sample", pages[f["first_page"] - 1].extract_text(), f["form"])
        for page in pages:
            self.assertIn("NOT FOR FILING", page.extract_text().upper())
        with self.assertRaisesRegex(PrintSetError, "not complete"):
            p26.build(r, print_2026.REFERENCE_DIR, header=NAMES, entries=entries, require_complete=True)

    def test_joint_names_stay_off_one_person_forms(self):
        r = one(form4137=tips())
        r["filing_status"] = "mfj"
        pdf, manifest = p26.build(r, print_2026.REFERENCE_DIR, header=NAMES)
        page = PdfReader(BytesIO(pdf)).pages[next(f for f in manifest["forms"] if f["form"] == "4137")["first_page"] - 1]
        self.assertNotIn("Pat Sample", page.extract_text())
        self.assertIn("Form 4137: the name at the top is blank.", manifest["open_items"])
        entries = {"4137": {"w_name": "Lee Sample", "w_ssn": "000-33-4444"}}
        pdf, manifest = p26.build(r, print_2026.REFERENCE_DIR, header=dict(NAMES, **{"p1:w14": "Pat"}), entries=entries)
        self.assertEqual(manifest["open_items"], [])

    def test_taxpayer_header_and_status_box(self):
        who = {"first": "Pat", "last": "Sample", "ssn": "000-11-2222", "street": "1 Main St", "city": "Anytown",
               "state": "OK", "zip": "00000", "digital_assets": False,
               "dependents": [{"first": "Kid", "last": "Sample", "ssn": "000-55-6666", "relationship": "Son"}]}
        pdf, manifest = p26.build(one(form4137=tips()), print_2026.REFERENCE_DIR, taxpayer=who)
        self.assertEqual(manifest["open_items"], [])
        page = PdfReader(BytesIO(pdf)).pages[manifest["forms"][0]["first_page"] - 1]
        for text in ("Pat", "1 Main St", "Anytown", "Kid", "Son"):
            self.assertIn(text, page.extract_text())
        header = p26.taxpayer_header(who, False)
        self.assertEqual((header["w_name"], header["w_ssn"], header["p1:cb15"]), ("Pat Sample", "000-11-2222", "X"))
        for bad in ({"ssn": "12"}, {"nickname": "P"}, {"digital_assets": "no"}, {"dependents": [{}] * 5}):
            with self.assertRaises(PrintSetError):
                p26.taxpayer_header(bad, False)

    def test_amounts_that_do_not_reach_the_return_are_open(self):
        r = one(form8839=adoption_credit([{"expenses": "20000"}], magi="0", line18_1040="3000", reviewed=True,
                                         tax_year=2026), schedule_c=schedule_c_with_home_office("0"))
        _, manifest = p26.build(r, print_2026.REFERENCE_DIR)
        self.assertIn("Form 8839 line 13 is 5120.00, but Form 1040 line 30 is 0.", manifest["open_items"])
        self.assertTrue(any("no Schedule SE" in item for item in manifest["open_items"]))

    def test_long_text_and_stray_entries_are_refused(self):
        r = one(form4137=tips())
        with self.assertRaisesRegex(PrintSetError, "too long"):
            p26.build(r, print_2026.REFERENCE_DIR, entries={"4137": {"w_ssn": "x" * 80}})
        with self.assertRaisesRegex(PrintSetError, "not in this return"):
            p26.build(r, print_2026.REFERENCE_DIR, entries={"1040sc": {"A": "Design"}})

    def test_form_8889_check_boxes(self):
        r = one(hsa=[{"months": ["self"] * 7 + ["family"] * 5, "age_55_or_older": True, "line2": "3000",
                      "line14a": "1000", "excepted_distributions": "400"}])
        _, manifest = p26.build(r, print_2026.REFERENCE_DIR)
        self.assertEqual(p26._form8889(r["trace"]["form8889"][0])[1], ((1, "1.family"), (1, "17a")))
        self.assertNotIn("Form 8889", str(manifest["omitted"]))

    def qbi_form(self, qbi, **kw):
        r = one(qbi=qbi)
        pdf, manifest = p26.build(r, print_2026.REFERENCE_DIR, **kw)
        at_page = next(i for i, page in enumerate(PdfReader(BytesIO(pdf)).pages)
                       if "Qualified Business Income Deduction" in page.extract_text() and "Form 8995" in page.extract_text()
                       and "Simplified Computation" in page.extract_text())
        parts, items, _ = at.attachments(r, kw.get("entries"))
        lines = next({key: text for (_, key), text in values.items()} for form, values, _ in parts if form == "8995")
        return PdfReader(BytesIO(pdf)).pages[at_page].extract_text(), lines, manifest

    def test_qbi_prints_on_the_official_form_8995(self):
        # $10,000 of QBI: 20% is $2,000, over the $400 minimum on line 16.
        text, lines, manifest = self.qbi_form(
            {"trades": [{"qbi": "10000", "materially_participates": True}]}, header=dict(NAMES),
            entries={"8995": {"w3": "Sample Design", "w4": "000-11-2222", "w5": "10000.00"}})
        self.assertEqual({k: lines[k] for k in ("2", "4", "5", "11", "14", "15", "16", "17")},
                         {"2": "10000.00", "4": "10000.00", "5": "2000.00", "11": "33900.00", "14": "6780.00",
                          "15": "2000.00", "16": "400.00", "17": "2000.00"})
        self.assertNotIn("3", lines)                        # the form prints its own brackets around losses
        for word in ("Pat Sample", "Sample Design"):
            self.assertIn(word, text)
        self.assertNotIn("Form 8995", str(manifest["omitted"]))
        self.assertNotIn("Form 8995", str(manifest["open_items"]))

    def test_form_8995_loss_lines_drop_the_minus_sign(self):
        _, lines, _ = self.qbi_form({"trades": [{"qbi": "1000", "materially_participates": True}],
                                     "qbi_loss_carryforward": "5000"})
        self.assertEqual((lines["3"], lines["4"], lines["18"]), ("5000.00", "0.00", "4000.00"))

    def test_form_8995_asks_for_each_business_and_its_line_1_must_add_up(self):
        _, _, manifest = self.qbi_form({"trades": [{"qbi": "10000"}]})
        items = str(manifest["open_items"])
        for word in ("business name (line 1i)", "taxpayer number (line 1i)", "business income (line 1i)", "Form 8995 line 16"):
            self.assertIn(word, items)
        with self.assertRaisesRegex(PrintSetError, "line 2"):
            self.qbi_form({"trades": [{"qbi": "10000"}]}, entries={"8995": {"w5": "9000.00"}})

    def test_itemized_return_names_schedule_a(self):
        from taxora.form1040_from_data import form1040_from_data
        r = form1040_from_data(filing_status="single", itemized=True, tax_year=2026,
                               lines=dict(ZERO, **{"1z": "50000", "25d": "0"}),
                               schedule_a={"tax_year": 2026, "itemize": True, "filing_status": "single",
                                           "line_candidates": {"7": "0", "9": "0", "17": "20000"}})
        _, manifest = p26.build(r, print_2026.REFERENCE_DIR)
        self.assertIn({"document": "Schedule A (Form 1040)",
                       "why": "no official 2026 form with a checked field map is available"}, manifest["omitted"])


if __name__ == "__main__":
    unittest.main()
