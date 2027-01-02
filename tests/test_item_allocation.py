"""Federal, state and local choice for each item: splits, destinations, duplicates and conflicts."""
import json
import tempfile
import time
import unittest
from pathlib import Path

from taxora import entry_grids as eg, item_allocation as ia, preview


def item(**changes):
    made = {"document": "W-2 Acme", "box": "1", "kind": "Income", "applies": "Federal only", "amount": "1000.00",
            "federal": {"form": "1040", "line": "1a"}, "states": []}
    return {**made, **changes}


def state(code="NY", method="all", value="", **more):
    return {"state": code, "method": method, "value": value, **more}


def messages(result, level):
    return " | ".join(f["message"] for f in result["findings"] if f["level"] == level)


class Engine(unittest.TestCase):
    def test_federal_only_reaches_one_line(self):
        r = ia.allocate([item(), item(document="W-2 Beta", amount="250.50")], 2025)
        self.assertEqual(r["federal"], {"1040": {"1a": "1250.50"}})
        self.assertEqual((r["states"], r["by_jurisdiction"]), ({}, {"Federal": {"Income": "1250.50"}}))
        self.assertEqual(r["trace"][0]["to"], "1040 1a")

    def test_state_only_does_not_touch_the_federal_return(self):
        r = ia.allocate([item(kind="Withholding", box="17", applies="State or local only", federal={}, amount="90.00",
                              states=[state(form="NY IT-203", line="other_taxes")])], 2025)
        self.assertEqual((r["federal"], r["states"]), ({}, {"NY IT-203": {"other_taxes": "90.00"}}))

    def test_both_with_dollars_percent_and_days(self):
        # 62.5% of 1,000 = 625; 100 of 365 days of 1,000 = 273.97 (273.9726...).
        r = ia.allocate([item(applies="Federal and state or local", states=[
            state("NY", "dollars", "300.00"), state("GA", "percent", "62.5"), state("CA", "days", "100")])], 2025)
        self.assertEqual({k: v["Income"] for k, v in r["by_jurisdiction"].items()},
                         {"Federal": "1000.00", "NY": "300.00", "GA": "625.00", "CA": "273.97"})
        self.assertIn("no state line is chosen", messages(r, "check"))

    def test_blank_split_is_an_error_and_nothing_posts(self):
        good = item(document="W-2 Beta")
        for bad in (state(method="percent"), state(method=None), state(method="all", value="5"), state(method="percent", value="101"),
                    state(method="dollars", value="1000.01"), state(method="dollars", value="-1.00"), state(method="days", value="366"),
                    state("ZZ")):
            r = ia.allocate([good, item(applies="Federal and state or local", states=[bad])], 2025)
            self.assertFalse(r["posted"], bad)
            self.assertEqual((r["federal"], r["states"], r["by_jurisdiction"]), ({}, {}, {}))

    def test_missing_amount_is_not_zero(self):
        for amount in (None, "", " ", 5, "1.234"):
            self.assertFalse(ia.allocate([item(amount=amount)], 2025)["posted"])

    def test_the_same_box_cannot_count_twice(self):
        r = ia.allocate([item(), item(document="w-2 acme")], 2025)
        self.assertIn("already used for the federal return by item 1", messages(r, "error"))
        # One box may still be split into a federal item and a state item.
        r = ia.allocate([item(), item(applies="State or local only", federal={}, states=[state()])], 2025)
        self.assertTrue(r["posted"])

    def test_same_amount_on_two_documents_needs_a_look(self):
        self.assertIn("Confirm they are two documents", messages(ia.allocate([item(), item(document="Copy")], 2025), "check"))

    def test_withholding_belongs_to_one_government(self):
        r = ia.allocate([item(kind="Withholding", applies="Federal and state or local", states=[state()])], 2025)
        self.assertIn("can't be both", messages(r, "error"))
        r = ia.allocate([item(kind="Withholding", applies="State or local only", federal={},
                              states=[state("NY", "dollars", "900.00"), state("GA", "dollars", "200.00")])], 2025)
        self.assertIn("1100.00 of withholding", messages(r, "error"))

    def test_residency_conflicts(self):
        split = item(applies="Federal and state or local", states=[state("NY", "dollars", "700.00"), state("GA", "dollars", "700.00")])
        r = ia.allocate([split], 2025, {"NY": "nonresident", "GA": "nonresident"})
        self.assertIn("more than the whole item", messages(r, "error"))
        r = ia.allocate([split], 2025, {"NY": "nonresident", "GA": "resident"})
        self.assertTrue(r["posted"])
        self.assertIn("credit for tax paid to another state", messages(r, "check"))
        r = ia.allocate([split], 2025, {"NY": "resident", "GA": "resident"})
        self.assertIn("both full-year resident", messages(r, "check"))

    def test_destinations_must_exist_and_not_be_totals(self):
        for target in ({"form": "1040", "line": "9"}, {"form": "1040", "line": "zz"}, {"form": "9999", "line": "1"},
                       {"form": "1040", "line": "w14"}, {"form": "1040", "line": "cb1"}, {"form": "1040s2", "line": "18"}, {}):
            self.assertFalse(ia.allocate([item(federal=target)], 2025)["posted"], target)
        self.assertTrue(ia.allocate([item(federal={"form": "1040s2", "line": "18"})], 2026)["posted"])   # Form 5329 in 2026
        for target in ({"form": "GA Form 500", "line": "withholding"}, {"form": "NY IT-203", "line": "nothing"},
                       {"form": "NY IT-203", "line": "payments_and_refundable_credits"}):
            r = ia.allocate([item(applies="State or local only", federal={}, states=[state(**target)])], 2025)
            self.assertFalse(r["posted"], target)

    def test_2026_keeps_state_amounts_without_a_return(self):
        row = item(applies="Federal and state or local", states=[state("NY")])
        r = ia.allocate([row], 2026)
        self.assertEqual(r["by_jurisdiction"]["NY"], {"Income": "1000.00"})
        self.assertIn("no 2026 return is built", messages(r, "check"))
        row["states"][0].update(form="NY IT-203", line="other_taxes")
        self.assertIn("no 2026 state return is built", messages(ia.allocate([row], 2026), "error"))

    def test_loss_keeps_its_sign_and_localities_stay_apart(self):
        r = ia.allocate([item(amount="-1000.00", applies="Federal and state or local", states=[
            state("PA", "percent", "50"), state("PA", "percent", "40", locality="Philadelphia")])], 2025)
        self.assertEqual(r["by_jurisdiction"]["PA"], {"Income": "-500.00"})
        self.assertEqual(r["by_jurisdiction"]["PA Philadelphia"], {"Income": "-400.00"})
        r = ia.allocate([item(applies="Federal and state or local", states=[state("PA"), state("PA")])], 2025)
        self.assertIn("listed twice", messages(r, "error"))

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "items.json"
            path.write_text(json.dumps({"items": [item()]}), encoding="utf-8")
            self.assertEqual(ia.main([str(path), "--year", "2025"]), 0)
            self.assertEqual(ia.main([str(path), "--year", "x"]), 2)


class ItemsGrid(unittest.TestCase):
    ROW = {"document": "1099-R Fund", "box": "14", "kind": "Withholding", "applies": "State or local only", "amount": "90.00",
           "states": [{"state": "MI", "status": "Nonresident", "split": "Whole amount", "form": "MI MI-1040", "line": "withholding"}]}

    def notes(self, r, kind):
        return " | ".join(n.text for n in r.notes["items"] if n.kind == kind)

    def test_items_reach_federal_and_state_entries(self):
        fed = {"document": "W-2 Acme", "box": "1", "kind": "Income", "applies": "Federal only", "amount": "1000.00",
               "form": "1040", "line": "1a"}
        r = eg.compute({"items": [fed, {}, self.ROW]})
        self.assertEqual(r.values[("1040", "1a")], "1000.00")
        part = eg.GRIDS["items"].part("amount")
        self.assertEqual(preview.entry_target("items", 0, part, r), ("1040", 0, None, "1a"))
        self.assertIsNone(preview.entry_target("items", 2, part, r))
        self.assertEqual(r.state_wages["entries"]["MI MI-1040"], {"withholding": "90.00"})

    def test_items_add_to_the_w2_grid_with_a_note(self):
        w2 = {"employer": "Acme", "1": "1000.00", "states": [{"state": "GA", "wages": "1000.00", "tax": "10.00", "return": "GA Form 500"}]}
        fed = {"document": "Other pay", "box": "1", "kind": "Income", "applies": "Federal only", "amount": "5.00", "form": "1040",
               "line": "1a"}
        pension = dict(self.ROW, states=[dict(self.ROW["states"][0], state="GA", form="GA Form 500")])
        r = eg.compute({"w2": [w2], "items": [pension, fed]})
        self.assertEqual(r.state_wages["entries"]["GA Form 500"]["withholding"], "100.00")
        self.assertEqual(r.values[("1040", "1a")], "1005.00")
        self.assertIn("also has 10.00 from the W-2 grid", self.notes(r, "check"))
        self.assertIn("also filled by another grid", self.notes(r, "check"))

    def test_an_error_holds_back_the_lines_it_names(self):
        bad = {"document": "W-2 Acme", "box": "1", "kind": "Income", "applies": "Federal only", "form": "1040", "line": "1a"}
        r = eg.compute({"w2": [{"employer": "Beta", "1": "10.00"}], "items": [bad, self.ROW]})
        self.assertNotIn(("1040", "1a"), r.values)
        self.assertNotIn("MI MI-1040", r.state_wages.get("entries", {}))
        self.assertIn("Nothing from this grid", self.notes(r, "error"))

    def test_grid_text_names_each_share(self):
        grid, row = eg.GRIDS["items"], {"states": [{"state": "NY", "split": "Percent", "value": "40"},
                                                    {"state": "PA", "locality": "Philadelphia", "split": "Whole amount"}]}
        self.assertEqual(eg.cell(grid.part("states"), row), "NY 40%; PA Philadelphia all")
        self.assertEqual(eg.totals("items", [self.ROW]), {"amount": ""})

    def test_two_statuses_for_one_state_are_refused(self):
        other = dict(self.ROW, document="B", states=[dict(self.ROW["states"][0], status="Full-year resident")])
        self.assertIn("two different filer statuses", self.notes(eg.compute({"items": [self.ROW, other]}), "error"))


class ManyRows(unittest.TestCase):
    def test_500_good_rows_stay_quick(self):
        rows = [dict(ItemsGrid.ROW, document=f"Payer {n}", kind="Income", applies="Federal and state or local", form="1040",
                     line="1a", amount=f"{n + 1}.00") for n in range(500)]
        start = time.time()
        r = eg.compute({"items": rows})
        self.assertLess(time.time() - start, 6)
        self.assertEqual(r.values[("1040", "1a")], "125250.00")


class SavedInTheClientFile(unittest.TestCase):
    def test_typed_state_entry_is_kept_and_cleared_grid_is_removed(self):
        from taxora.workspace import Workspace
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(tmp)
            self.addCleanup(ws.close)
            ws.open_client(ws.create_client(number="1", code="S1", name="Pat Sample", entity="1040"))
            ws.set_grid("items", [ItemsGrid.ROW])
            self.assertEqual(ws.state_entries("MI MI-1040"), {"withholding": "90.00"})
            ws.set_grid("items", [])
            self.assertEqual(ws.state_entries("MI MI-1040"), {})
            ws.set_state_entries("MI MI-1040", {"withholding": "55.00"})
            r = ws.set_grid("items", [ItemsGrid.ROW])
            self.assertEqual(ws.state_entries("MI MI-1040"), {"withholding": "55.00"})
            self.assertIn("The typed entry was kept", " ".join(n.text for n in r.notes["w2"]))


if __name__ == "__main__":
    unittest.main()
