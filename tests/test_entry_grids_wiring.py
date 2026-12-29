"""Entry-grid wiring for W-2 box 12, excess social security credit and asset disposals (no Tk)."""
import tempfile
import unittest

from taxora.workspace import Workspace


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name)
        self.path = self.ws.create_client(number="1", code="S", name="Pat Sample", entity="1040")
        self.ws.open_client(self.path)
        self.addCleanup(self.ws.close)
        self.ws.set_value("1040", "1040:p1:cb8", "X")          # single

    def value(self, form, line):
        return self.ws.values(form).get(self.ws._grid_field(form, line), "")

    def notes(self, result, key, kind):
        return [n for n in result.notes[key] if n.kind == kind]


class W2Wiring(Case):
    def test_box_12_uncollected_taxes_and_golden_parachute_route_to_schedule_2(self):
        r = self.ws.set_grid("w2", [{
            "employer": "A", "ein": "11-1111111", "1": "50000",
            "box12": [{"code": "A", "amount": "12.34"}, {"code": "B", "amount": "0.66"},
                      {"code": "M", "amount": "2"}, {"code": "N", "amount": "3"},
                      {"code": "K", "amount": "500"}, {"code": "D", "amount": "100"}],
        }])
        self.assertEqual(self.value("1040s2", "13"), "18.00")
        self.assertEqual(self.value("1040s2", "p2:17k"), "500.00")
        unused = [n for n in self.notes(r, "w2", "unused") if n.field == "box12"]
        self.assertEqual(len(unused), 1)
        self.assertIn("Code D", unused[0].text)
        self.assertEqual([d.text() for d in self.ws.diagnostics()], [])

    def test_excess_social_security_credit_with_two_employers(self):
        r = self.ws.set_grid("w2", [
            {"employer": "A", "ein": "11-1111111", "1": "100", "3": "180000", "4": "10918.20"},
            {"employer": "B", "ein": "22-2222222", "1": "100", "3": "10000", "4": "620"},
        ])
        # One maximum ($10,918.20) for the 2025 wage base; the second employer's $620 is the credit.
        self.assertEqual(self.value("1040s3", "11"), "620.00")
        self.assertEqual(self.notes(r, "w2", "check"), [])

    def test_one_employer_or_same_employer_is_not_the_excess_credit(self):
        self.ws.set_grid("w2", [{"employer": "A", "ein": "11-1111111", "1": "100", "3": "200000", "4": "10918.20"}])
        self.assertEqual(self.value("1040s3", "11"), "")
        r = self.ws.set_grid("w2", [
            {"employer": "A", "ein": "11-1111111", "1": "100", "3": "180000", "4": "10918.20"},
            {"employer": "A", "ein": "11-1111111", "1": "100", "3": "10000", "4": "620"},
        ])
        self.assertEqual(self.value("1040s3", "11"), "")
        self.assertFalse([n for n in self.notes(r, "w2", "check") if "excess social security" in n.text])

    def test_employer_withholding_above_the_maximum_is_a_check_note(self):
        r = self.ws.set_grid("w2", [
            {"employer": "A", "ein": "11-1111111", "1": "100", "3": "180000", "4": "11160"},
            {"employer": "B", "ein": "22-2222222", "1": "100", "3": "10000", "4": "620"},
        ])
        # Only the second employer's 620 is credit; A's 241.80 excess needs an employer correction.
        self.assertEqual(self.value("1040s3", "11"), "620.00")
        self.assertTrue(any("Ask the employer for a correction" in n.text for n in self.notes(r, "w2", "check")))

    def test_missing_employer_identity_blocks_the_credit(self):
        r = self.ws.set_grid("w2", [
            {"1": "100", "3": "180000", "4": "10918.20"},
            {"1": "100", "3": "10000", "4": "620"},
        ])
        self.assertEqual(self.value("1040s3", "11"), "")
        self.assertTrue(any("EIN or name" in n.text for n in self.notes(r, "w2", "check")))


class PassiveLossWiring(Case):
    def facts(self, agi="100000"):
        self.ws.set_value("1040", "1040:p1:11a", agi)

    def test_rental_loss_uses_form_8582_special_allowance(self):
        self.facts("100000")
        r = self.ws.set_grid("rentals", [{"address": "A", "3": "1000", "5": "31000", "participation": "Active"}])
        self.assertEqual(self.value("1040se", "21"), "-30000.00")
        self.assertEqual(self.value("1040se", "22"), "25000.00")
        self.assertEqual(self.value("1040s1", "5"), "-25000.00")
        limit = r.limitations["form8582"]
        self.assertEqual((limit["line9"], limit["unallowed"]), ("25000.00", "5000.00"))
        self.assertEqual(limit["activities"][0]["allowed"], "25000.00")
        self.assertEqual(limit["activities"][0]["suspended"], "5000.00")
        self.assertTrue(any("Form 8582 limited" in n.text for n in self.notes(r, "rentals", "check")))

    def test_rental_loss_special_allowance_phases_out_above_100000_magi(self):
        self.facts("120000")
        r = self.ws.set_grid("rentals", [{"address": "A", "3": "1000", "5": "31000", "participation": "Active"}])
        self.assertEqual(self.value("1040se", "22"), "15000.00")
        self.assertEqual(self.value("1040s1", "5"), "-15000.00")
        self.assertEqual(r.limitations["form8582"]["activities"][0]["suspended"], "15000.00")

    def test_k1_passive_loss_is_limited_by_passive_income_and_suspended(self):
        self.facts("100000")
        r = self.ws.set_grid("k1p", [
            {"payer": "Income LP", "ein": "11-1111111", "treat": "Passive", "1": "10000"},
            {"payer": "Loss LP", "ein": "22-2222222", "treat": "Passive", "1": "-30000"}])
        self.assertEqual(self.value("1040se", "30"), "10000.00")
        self.assertEqual(self.value("1040se", "31"), "10000.00")
        self.assertEqual(self.value("1040s1", "5"), "")
        limit = r.limitations["form8582"]
        self.assertEqual(limit["activities"][0]["allowed"], "10000.00")
        self.assertEqual(limit["activities"][0]["suspended"], "20000.00")

    def test_k1_nonpassive_loss_still_needs_the_reviewed_allowed_amount(self):
        self.facts("100000")
        r = self.ws.set_grid("k1s", [{"payer": "S", "treat": "Nonpassive", "1": "-900"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertTrue(any("loss of 900.00" in n.text for n in self.notes(r, "k1s", "check")))
        self.ws.set_grid("k1s", [{"payer": "S", "treat": "Nonpassive", "1": "-900", "allowed": "400"}])
        self.assertEqual(self.value("1040s1", "5"), "-400.00")

    def test_missing_passive_facts_keep_the_manual_allowed_entry(self):
        self.facts("100000")
        r = self.ws.set_grid("rentals", [{"address": "A", "3": "1000", "5": "31000"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertTrue(any("line 22" in n.text for n in self.notes(r, "rentals", "check")))
        self.assertNotIn("form8582", r.limitations)


class AssetWiring(Case):
    TRUCK = {"description": "Truck", "activity": "Shop", "placed": "03/01/2024", "cost": "10000",
             "class": "5", "convention": "HY", "prior": "2000", "disposed": "06/01/2025",
             "proceeds": "12000", "expense": "500", "section": "1245", "reviewed": "X"}

    def test_reviewed_disposal_routes_form_4797_and_form_4562(self):
        r = self.ws.set_grid("assets", [self.TRUCK])
        self.assertEqual(self.value("4797", "13"), "3600.00")
        self.assertEqual(self.value("4797", "6"), "1500.00")
        self.assertEqual(self.value("4562", "17"), "1600.00")
        self.assertTrue(any("Disposal figured on Form 4797" in n.text for n in self.notes(r, "assets", "check")))
        self.assertEqual([d.text() for d in self.ws.diagnostics()], [])

    def test_missing_disposal_facts_get_a_check_note_and_route_nothing(self):
        r = self.ws.set_grid("assets", [{k: v for k, v in self.TRUCK.items() if k not in ("section", "prior", "reviewed")}])
        self.assertEqual(self.value("4797", "13"), "")
        self.assertEqual(self.value("4562", "17"), "")
        text = [n.text for n in self.notes(r, "assets", "check") if n.field == "disposed"]
        self.assertTrue(text and "recapture section" in text[0] and "disposal reviewed" in text[0])

    def test_disposed_date_alone_keeps_the_honest_unused_note(self):
        row = {"description": "Van", "placed": "03/01/2023", "cost": "10000", "class": "5", "convention": "HY",
               "disposed": "06/01/2025"}
        r = self.ws.set_grid("assets", [row])
        unused = self.notes(r, "assets", "unused")
        self.assertEqual([(n.row, n.field) for n in unused], [(0, "disposed")])
        self.assertIn("not on Form 4562", unused[0].text)

    def test_section_1250_without_detail_is_left_for_manual_form_4797(self):
        row = dict(self.TRUCK, section="1250")
        r = self.ws.set_grid("assets", [row])
        self.assertEqual(self.value("4797", "13"), "")
        self.assertTrue(any("Section 1250 detail" in n.text for n in self.notes(r, "assets", "check")))

    def test_loss_keeps_line_17_and_notes_manual_4797(self):
        row = dict(self.TRUCK, proceeds="1000", prior="5200")
        r = self.ws.set_grid("assets", [row])
        self.assertEqual(self.value("4562", "17"), "1600.00")
        self.assertEqual(self.value("4797", "13"), "")
        self.assertTrue(any("Report it on Form 4797 Part I or II" in n.text for n in self.notes(r, "assets", "check")))

    def test_removing_the_disposal_clears_the_form_4797_lines(self):
        self.ws.set_grid("assets", [self.TRUCK])
        self.assertEqual(self.value("4797", "13"), "3600.00")
        self.ws.set_grid("assets", [{"description": "Van", "activity": "Shop", "placed": "03/01/2025",
                                     "cost": "10000", "class": "5", "convention": "HY"}])
        self.assertEqual(self.value("4797", "13"), "")
        self.assertEqual(self.value("4797", "6"), "")
        self.assertEqual(self.value("4562", "17"), "")

    def test_prior_and_book_amounts_are_not_flagged_unused(self):
        r = self.ws.set_grid("assets", [{"description": "Van", "placed": "03/01/2024", "cost": "10000",
                                        "class": "5", "convention": "HY", "prior": "2000", "book": "1800"}])
        self.assertEqual([n.field for n in self.notes(r, "assets", "unused")], [])
        self.assertEqual(self.value("4562", "17"), "3200.00")


class StillHonestNotes(Case):
    def test_rental_and_k1_losses_still_wait_for_the_allowed_amount(self):
        r = self.ws.set_grid("rentals", [{"address": "A", "3": "10", "5": "100"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertTrue(any("line 22" in n.text for n in self.notes(r, "rentals", "check")))
        r = self.ws.set_grid("k1s", [{"payer": "S", "treat": "Passive", "1": "-900"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertTrue(any("loss of 900.00" in n.text for n in self.notes(r, "k1s", "check")))

    def test_box_12_keeps_its_note_and_w2_state_boxes_reach_the_state_workpaper(self):
        r = self.ws.set_grid("w2", [{"employer": "A", "ein": "11-1111111", "1": "100", "2": "5",
                                     "box12": [{"code": "W", "amount": "5"}],
                                     "states": [{"state": "NY", "state_id": "NY-123", "wages": "100",
                                                 "tax": "7", "local_wages": "100", "local_tax": "3",
                                                 "locality": "NYC", "return": "NY IT-201"}]}])
        unused = {n.field for n in self.notes(r, "w2", "unused")}
        self.assertIn("box12", unused)
        self.assertNotIn("states", unused)
        self.assertEqual(r.state_wages["by_state"]["NY"]["box16"], "100.00")
        self.assertEqual(r.state_wages["by_state"]["NY"]["box17"], "7.00")
        self.assertEqual(r.state_wages["by_state"]["NY"]["box18"], "100.00")
        self.assertEqual(r.state_wages["by_state"]["NY"]["box19"], "3.00")
        self.assertEqual(r.state_wages["by_state"]["NY"]["state_ids"], ["NY-123"])
        self.assertEqual(r.state_wages["entries"]["NY IT-201"],
                         {"state_withholding": "7.00", "nyc_withholding": "3.00"})
        self.assertEqual(r.state_wages["records"][0]["states"][0]["return"], "NY IT-201")
        self.assertEqual(r.state_wages["records"][0]["states"][0]["local"], {"NYC": "3.00"})
        self.assertEqual(r.state_wages["trace"][0]["box15"], "NY")
        self.assertEqual(r.state_wages["trace"][0]["locality"], "NYC")
        self.assertEqual(self.notes(r, "w2", "check"), [])

    def test_w2_state_wage_link_accepts_the_reviewed_records(self):
        from taxora.wage_links import wages
        r = self.ws.set_grid("w2", [{"employer": "A", "ein": "11-1111111", "1": "100", "2": "5",
                                     "states": [{"state": "NY", "wages": "100", "tax": "7", "return": "NY IT-201"}]}])
        federal, states, trace = wages({"filing_status": "single", "lines": {}},
                                       {"NY IT-201": {}}, r.state_wages["records"], 2025)
        self.assertEqual(states["NY IT-201"]["state_withholding"], "7.00")
        self.assertEqual(federal["lines"]["1z"], "100.00")
        self.assertTrue(any(item["from"] == "11-1111111 box17" and item["amount"] == "7.00" for item in trace))

    def test_w2_state_code_and_local_tax_need_a_state_code(self):
        r = self.ws.set_grid("w2", [{"employer": "A", "1": "100",
                                     "states": [{"tax": "10"}, {"state": "MI", "tax": "5"}]}])
        check = self.notes(r, "w2", "check")
        self.assertTrue(any("box 15 state code" in n.text for n in check))
        self.assertEqual(r.state_wages["by_state"]["MI"]["box17"], "5.00")


class StateWageStorage(Case):
    def test_w2_state_boxes_reach_state_entries_and_clear_with_the_row(self):
        self.ws.set_grid("w2", [{"employer": "A", "ein": "11-1111111", "1": "100", "2": "5",
                                 "states": [{"state": "NY", "wages": "100", "tax": "7",
                                             "return": "NY IT-201"}]}])
        self.assertEqual(self.ws.state_entries("NY IT-201"), {"state_withholding": "7.00"})
        self.ws.set_grid("w2", [{"employer": "A", "ein": "11-1111111", "1": "100", "2": "5"}])
        self.assertEqual(self.ws.state_entries("NY IT-201"), {})


if __name__ == "__main__":
    unittest.main()
