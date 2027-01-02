"""Spreadsheet entry grids: figures, notes, saving, and the Tk screen (synthetic data only)."""
import tempfile
import time
import tkinter as tk
import unittest

from taxora import entry_grids as eg
from taxora.workspace import Workspace

SALE = dict(box="A", description="10 sh. Sample Co.", acquired="01/02/2025", sold="02/03/2025", proceeds="1,000", cost="900",
            reviewed="X")


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name)
        self.path = self.ws.create_client(number="1", code="S", name="Pat Sample", entity="1040")
        self.ws.open_client(self.path)
        self.addCleanup(self.ws.close)

    def value(self, form, line):
        return self.ws.values(form).get(self.ws._grid_field(form, line), "")

    def notes(self, result, key, kind):
        return [n for n in result.notes[key] if n.kind == kind]


class Figures(Case):
    def test_w2_reaches_the_return_and_unused_boxes_say_so(self):
        r = self.ws.set_grid("w2", [
            {"employer": "A", "1": "50,000", "2": "$5,000.50", "box12": [{"code": "d", "amount": "1500"}],
             "states": [{"state": "MI", "tax": "10"}, {"state": "OH", "tax": "20"}]},
            {"employer": "B", "1": "700", "statutory": "yes"}])
        self.assertEqual(self.value("1040", "1a"), "50000.00")
        self.assertEqual(self.value("1040", "25a"), "5000.50")
        unused = {(n.row, n.field) for n in self.notes(r, "w2", "unused")}
        self.assertEqual(unused, {(0, "box12"), (1, "1")})

    def test_every_filled_field_is_used_identifying_or_noted(self):
        # A box with neither a line nor a reason would be silently ignored.
        identifying = {"employer", "owner", "ein", "ssn", "employee", "employee_address", "control", "payer", "payer_tin",
                       "recipient_tin", "recipient", "account", "box", "description", "acquired", "sold", "code", "gain", "reviewed",
                       "collectible", "exclusion", "statutory", "share", "tin", "fiduciary", "treat",
                       "20", "21", "macrs", "disposed", "placed", "2b_nd", "2b_total", "7", "ira", "box12"}
        for grid in eg.GRIDS.values():
            for part in grid.parts:
                if grid.key == "w2" and part.id == "states":
                    continue  # routed to state entries in entry_grids._w2
                if not (part.why or getattr(part, "to", "") or part.id in identifying):
                    self.fail(f"{grid.key} {part.id} has no line and no reason")

    def test_an_unreadable_amount_keeps_the_grid_off_the_return(self):
        self.ws.set_grid("w2", [{"1": "100"}])
        r = self.ws.set_grid("w2", [{"1": "100"}, {"1": "12x"}])
        self.assertEqual(self.value("1040", "1a"), "")
        self.assertEqual(self.notes(r, "w2", "error")[0].row, 1)
        self.assertEqual(self.ws.grid_rows("w2")[1]["1"], "12x")

    def test_box_12_code_must_be_listed_and_needs_an_amount(self):
        r = self.ws.set_grid("w2", [{"1": "1", "box12": [{"code": "X", "amount": "5"}, {"code": "D"}]}])
        self.assertEqual(len([n for n in self.notes(r, "w2", "error") if n.field == "box12"]), 2)

    def test_a_typed_value_is_kept_and_the_difference_is_shown(self):
        name = self.ws._grid_field("1040", "1a")
        self.ws.set_value("1040", name, "123.00")
        r = self.ws.set_grid("w2", [{"1": "50"}])
        self.assertEqual(self.value("1040", "1a"), "123.00")
        self.assertIn("typed entry was kept", self.notes(r, "w2", "check")[0].text)
        self.ws.set_value("1040", name, "")
        self.ws.apply_grids()
        self.assertEqual(self.value("1040", "1a"), "50.00")
        self.ws.set_grid("w2", [])
        self.assertEqual(self.value("1040", "1a"), "")

    def test_1099r_lines(self):
        r = self.ws.set_grid("1099r", [
            {"1": "1000", "2a": "1000", "7": "7", "ira": "x", "4": "10"}, {"1": "900", "2a": "400", "7": "7"},
            {"1": "80", "7": "3"}, {"1": "60", "2a": "60", "7": "N", "ira": "x"}])
        self.assertEqual([self.value("1040", n) for n in ("4a", "4b", "5a", "5b", "25b")], ["", "1000.00", "900.00", "400.00", "10.00"])
        self.assertIn("Box 2a is blank", self.notes(r, "1099r", "check")[0].text)
        self.assertEqual(self.notes(r, "1099r", "unused")[0].row, 3)
        self.assertTrue(self.notes(self.ws.set_grid("1099r", [{"1": "1", "2a": "1", "7": "7I"}]), "1099r", "error"))

    def test_a_rollover_shows_zero_taxable(self):
        self.ws.set_grid("1099r", [{"1": "900", "2a": "0", "7": "G"}])
        self.assertEqual((self.value("1040", "5a"), self.value("1040", "5b")), ("900.00", "0.00"))

    def test_sales_wait_for_review_then_fill_schedule_d_and_form_8949(self):
        self.ws.set_value("1040", "1040:p1:cb8", "X")
        r = self.ws.set_grid("8949", [SALE, {**SALE, "reviewed": ""}])
        self.assertEqual(self.value("1040", "7a"), "")
        self.assertIn("1 of 2 sales", self.notes(r, "8949", "check")[0].text)
        self.ws.set_grid("8949", [SALE, SALE])
        self.assertEqual(self.value("1040", "7a"), "200.00")
        self.assertEqual(self.value("1040sd", "7"), "200.00")
        self.assertEqual(len(self.ws.print_instances("8949")), 1)
        self.ws.set_grid("8949", [])
        self.assertEqual(self.ws.print_instances("8949"), [])
        self.assertEqual(self.value("1040sd", "7"), "")

    def test_a_loss_needs_the_filing_status(self):
        r = self.ws.set_grid("8949", [{**SALE, "cost": "9000"}])
        self.assertEqual(self.value("1040", "7a"), "")
        self.assertTrue(any("filing status" in n.text for n in r.notes["8949"]))
        self.ws.set_value("1040", "1040:p1:cb12", "X")
        self.ws.apply_grids()
        self.assertEqual(self.value("1040", "7a"), "-1500.00")

    def test_a_mixed_up_holding_period_is_flagged(self):
        r = self.ws.set_grid("8949", [{**SALE, "acquired": "01/02/2020"}])
        self.assertTrue(any("disagree" in n.text for n in r.notes["8949"]))

    def test_interest_and_dividends(self):
        r = self.ws.set_grid("1099int", [{"payer": "Bank", "1": "2000", "3": "100", "2": "5", "8": "7"}])
        self.assertEqual([self.value("1040", "2b"), self.value("1040", "2a"), self.value("1040s1", "18")], ["2100.00", "7.00", "5.00"])
        self.assertEqual(self.value("1040sb", "2"), "2100.00")
        self.assertTrue(any("Part III" in n.text for n in r.notes["1099int"]))
        self.ws.set_grid("1099div", [{"payer": "Fund", "1a": "200", "1b": "150", "2a": "70", "12": "3"}])
        self.assertEqual([self.value("1040", n) for n in ("3b", "3a", "7a", "2a")], ["200.00", "150.00", "70.00", "10.00"])

    def test_1050_and_500_rows(self):
        self.ws.set_value("1040", "1040:p1:cb8", "X")
        for n in (1, 50, 500):
            start = time.time()
            self.ws.set_grid("w2", [{"1": "100.01"}] * n)
            self.ws.set_grid("8949", [SALE] * n)
            self.assertLess(time.time() - start, 5)
            self.assertEqual(self.value("1040", "1a"), f"{n * 100.01:.2f}")
            self.assertEqual(self.value("1040", "7a"), f"{n * 100}.00")

    def test_saved_and_reopened(self):
        self.ws.set_grid("w2", [{"1": "50", "box12": [{"code": "W", "amount": "5"}]}])
        self.ws.save()
        self.ws.close()
        self.ws.open_client(self.path)
        self.assertEqual(self.ws.grid_rows("w2"), [{"1": "50.00", "box12": [{"code": "W", "amount": "5.00"}]}])

    def test_a_client_saved_before_the_grids_opens(self):
        self.ws.set_value("1040", "1040:p1:1a", "9.00")
        self.assertNotIn("grids", self.ws._draft)
        self.ws.save()
        self.ws.close()
        self.ws.open_client(self.path)
        self.assertEqual(self.ws.grid_rows("w2"), [])
        self.ws.apply_grids()
        self.assertEqual(self.value("1040", "1a"), "9.00")

    def test_other_returns_have_no_grids(self):
        self.ws.close()
        self.ws.open_client(self.ws.create_client(number="2", code="C", name="Sample Corp", entity="1120"))
        self.assertFalse(self.ws.grids_available())
        with self.assertRaises(ValueError):
            self.ws.set_grid("w2", [{"1": "1"}])


class Items(Case):
    def test_k1_income_and_portfolio_items(self):
        self.ws.set_value("1040", "1040:p1:cb8", "X")
        r = self.ws.set_grid("k1p", [
            {"payer": "Sample LP", "ein": "00-0000000", "treat": "passive", "1": "1000", "4c": "200", "5": "30", "6a": "20", "6b": "10",
             "8": "5", "9a": "7", "20": [{"code": "Z", "amount": "9"}]},
            {"payer": "Loss LP", "treat": "Nonpassive", "1": "-900", "allowed": "400"}])
        self.assertEqual([self.value("1040", n) for n in ("2b", "3b", "3a", "7a")], ["30.00", "20.00", "10.00", "12.00"])
        self.assertEqual([self.value("1040se", n) for n in ("30", "31", "32", "41")], ["1200.00", "400.00", "800.00", "800.00"])
        self.assertEqual(self.value("1040s1", "5"), "800.00")
        self.assertEqual(self.ws.values("1040se")["1040se:p2:w3"], "Sample LP")
        self.assertIn((0, "20"), {(n.row, n.field) for n in self.notes(r, "k1p", "unused")})

    def test_a_k1_loss_waits_for_the_allowed_amount(self):
        r = self.ws.set_grid("k1s", [{"payer": "S", "treat": "Passive", "1": "-900"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.assertIn("loss of 900.00", self.notes(r, "k1s", "check")[0].text)

    def test_trust_k1(self):
        self.ws.set_grid("k1t", [{"payer": "Trust", "treat": "Nonpassive", "5": "50", "6": "60"}])
        self.assertEqual([self.value("1040se", "35"), self.value("1040se", "37"), self.value("1040s1", "5")], ["110.00"] * 3)

    def test_dependents(self):
        rows = [{"first": f"Child{n}", "last": "Sample", "ssn": "000-00-0000", "relationship": "Son", "lived": "x", "ctc": "x"} for n in range(5)]
        r = self.ws.set_grid("dependents", rows)
        v = self.ws.values("1040")
        self.assertEqual([v["1040:p1:w31"], v["1040:p1:w34"], v["1040:p1:cb39"], v["1040:p1:cb20"]], ["Child0", "Child3", "X", "X"])
        self.assertIn("the other 1", self.notes(r, "dependents", "check")[0].text)

    def test_rentals_on_two_sheets(self):
        rows = [{"address": f"{n} Main St", "type": "1", "days": "365", "3": "1000", "5": "100", "18": "50"} for n in range(4)]
        self.ws.set_grid("rentals", rows)
        self.assertEqual([self.value("1040se", n) for n in ("3", "20", "21", "23a", "23d", "26")],
                         ["1000.00", "150.00", "850.00", "4000.00", "200.00", "3400.00"])
        self.assertEqual(self.ws.values("1040se")["1040se:p1:w54"], "850.00")
        self.assertEqual(self.value("1040s1", "5"), "3400.00")
        self.assertEqual(self.ws._draft["extra_sheets"]["1040se"][0]["1:w3"], "3 Main St")

    def test_a_rental_loss_needs_line_22(self):
        self.ws.set_grid("rentals", [{"address": "A", "3": "10", "5": "100"}])
        self.assertEqual(self.value("1040s1", "5"), "")
        self.ws.set_grid("rentals", [{"address": "A", "3": "10", "5": "100", "22": "40"}])
        self.assertEqual(self.value("1040s1", "5"), "-40.00")

    def test_assets_use_the_macrs_tables(self):
        new = {"description": "Van", "activity": "Shop", "placed": "03/01/2025", "cost": "10000", "class": "5", "convention": "HY"}
        r = self.ws.set_grid("assets", [new, {**new, "placed": "03/01/2024"}, {**new, "special": "4000", "class": "7"},
                                        {**new, "activity": "Farm"}, {**new, "disposed": "05/01/2025"}])
        v = self.ws.values("4562")
        self.assertEqual([v["4562:p1:" + n] for n in ("14", "17", "w17", "w21", "w23", "w27", "w2")],
                         ["4000.00", "3200.00", "10000.00", "2000.00", "6000.00", "857.40", "Shop"])
        self.assertEqual(self.ws._draft["extra_sheets"]["4562"][0]["1:w21"], "2000.00")
        self.assertEqual(self.notes(r, "assets", "unused")[0].row, 4)
        r = self.ws.set_grid("assets", [{**new, "placed": "12/01/2025"}])
        self.assertTrue(any("mid-quarter" in n.text for n in r.notes["assets"]))

    def test_the_entry_screens_accept_every_value_the_grids_write(self):
        self.test_k1_income_and_portfolio_items()
        self.ws.set_grid("rentals", [{"address": "A", "type": "3", "days": "9", "personal": "20", "3": "10", "5": "100", "22": "40"}])
        self.ws.set_grid("assets", [{"placed": "03/01/2025", "cost": "10", "class": "3", "convention": "HY"}])
        self.assertEqual([d.text() for d in self.ws.diagnostics()], [])

    def test_every_grid_takes_500_rows(self):
        for key, grid in eg.GRIDS.items():
            money = next((c.id for c in grid.columns if getattr(c, "kind", "") == "money" and not c.signed), None)
            start = time.time()
            self.ws.set_grid(key, [{money: "10"} if money else {"amount": "10"} if key == "items" else {"first": "A"}] * 500)
            self.assertLess(time.time() - start, 6, key)
            self.ws.set_grid(key, [])


class Paste(unittest.TestCase):
    def test_excel_cells(self):
        rows = eg.parse_paste("w2", "Acme\t1,000.00\t(5)\nBeta, Inc.\t20\t2\n")
        self.assertEqual(rows, [{"employer": "Acme", "1": "1000.00", "2": "-5.00"}, {"employer": "Beta, Inc.", "1": "20.00", "2": "2.00"}])

    def test_from_the_active_column_and_with_headings(self):
        self.assertEqual(eg.parse_paste("w2", "5\n6", "2"), [{"2": "5.00"}, {"2": "6.00"}])
        rows = eg.parse_paste("8949", "box,description,acquired,sold,proceeds,cost,adjustment,code\nA,X,1/2/2025,1/3/2025,5,4,,\n")
        self.assertEqual(rows[0], {"box": "A", "description": "X", "acquired": "1/2/2025", "sold": "1/3/2025", "proceeds": "5.00",
                                   "cost": "4.00"})

    def test_a_pasted_review_is_not_taken_and_extra_cells_are_refused(self):
        rows = eg.parse_paste("8949", "box\tdescription\treviewed\nA\tX\tX")
        self.assertNotIn("reviewed", rows[0])
        with self.assertRaises(ValueError):
            eg.parse_paste("1099nec", "\t".join("123456789"))


class Screen(Case):
    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.addCleanup(self.root.destroy)
        self.root.geometry("1200x700")
        from taxora.ui.grid_screen import GridScreen
        self.make = lambda key: self._open(GridScreen, key)

    def _open(self, cls, key):
        self.said = []
        g = cls(self.root, self.ws, key, say=lambda t, error=False: self.said.append(t))
        g.pack(fill="both", expand=True)
        self.root.update()
        g.select(0, 0)
        self.root.update()
        return g

    def type(self, g, text):
        g.editor_var.set(text)

    def test_keys_and_sync(self):
        g = self.make("w2")
        self.type(g, "Sample Employer")
        g.move(0, 1)
        self.type(g, "1,234.5")
        g._enter()                                  # last row is filled, so Enter opens a new one
        self.assertEqual((g.row, len(g.rows)), (1, 2))
        g.settle()
        self.assertEqual(self.value("1040", "1a"), "1234.50")
        g.select(0, 1)
        self.assertEqual(g.vars["1"].get(), "1234.50")
        g.vars["1"].set("99")                       # typed in the detail
        self.assertEqual(g.tree.set("0", "1"), "99.00")
        g.flush()
        self.assertEqual(self.value("1040", "1a"), "99.00")

    def test_tab_leaves_the_grid_at_the_end(self):
        g = self.make("w2")
        g.select(0, len(g.columns) - 1)
        g.move(0, 1)
        self.root.update()
        self.assertEqual((g.row, len(g.rows)), (0, 1))
        self.assertIsNot(self.root.focus_get(), g.editor)

    def test_add_duplicate_delete_undo(self):
        g = self.make("8949")
        g.paste_rows("A\tX\t1/2/2025\t1/3/2025\t5\t4\nB\tY\t1/2/2025\t1/3/2025\t7\t4")
        self.assertEqual(len(g.rows), 2)
        self.assertEqual(g.total.set("t", "gain"), "4.00")
        g.mark_reviewed()
        g.select(1, 0)
        g.duplicate_row()
        self.assertEqual([r.get("reviewed", "") for r in g.rows], ["X", "X", ""])
        g.delete_row()
        self.assertEqual(len(g.rows), 2)
        g.undo_delete()
        self.assertEqual(len(g.rows), 3)

    def test_box_12_items(self):
        g = self.make("w2")
        part = g.grid_def.part("box12")
        g._add_item(part)
        g._item_changed(part, 0, part.fields[0], tk.StringVar(value="W"))
        g._item_changed(part, 0, part.fields[1], tk.StringVar(value="5"))
        g.settle()
        self.assertEqual(g.tree.set("0", "box12"), "W 5.00")
        self.assertIn("Form 8889", g.hints["box12"].cget("text"))
        g._remove_item(part, 0)
        self.assertNotIn("box12", g.rows[0])

    def test_500_rows_stay_quick(self):
        self.ws.set_grid("8949", [SALE] * 500)
        start = time.time()
        g = self.make("8949")
        g.select(499, 0)
        self.root.update()
        for col in range(5):
            g.move(-1, 1)
        g.settle()
        self.assertLess(time.time() - start, 6)
        self.assertEqual(g.count.cget("text"), "500 sales")


if __name__ == "__main__":
    unittest.main()
