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

    def test_other_box_12_and_state_boxes_keep_their_notes(self):
        r = self.ws.set_grid("w2", [{"employer": "A", "1": "100", "box12": [{"code": "W", "amount": "5"}],
                                     "states": [{"state": "MI", "tax": "10"}]}])
        unused = {(n.field, n.text.split(".")[0][:20]) for n in self.notes(r, "w2", "unused")}
        self.assertIn("box12", {f for f, _t in unused})
        self.assertIn("states", {f for f, _t in unused})


if __name__ == "__main__":
    unittest.main()
