"""Synthetic controls for the input adapter. These do not validate state tax law."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from taxora import entry_states as states, entry_state_tables as tables
from taxora.review_return import review
from taxora.state_transfers import RESIDENT
from taxora.workspace import Workspace

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
CASES = json.loads((EXAMPLES / "resident-controls-2025.json").read_text())
FED = json.loads((EXAMPLES / "review-2025-synthetic.json").read_text())["federal"]
CONTROLS = {"federal_agi":"50000", "federal_total_income":"50000", "federal_taxable_income":"34250"}


def request(key, **extra):
    return {"tax_year":2025, "federal":FED, "resident_links":{key:CASES[key]["links"]},
            "state_returns":{key:{**CASES[key]["inputs"], **extra}}}


@patch.dict(os.environ, {"TAXORA_STATES":"1"})
class Guards(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(set(CASES), RESIDENT)
        self.assertEqual(len(CASES), 27)

    def test_registry_paths(self):
        for key in states.FORMS:
            for field in states.fields(key):
                if field.kind == "table":
                    for path, box in tables.leaves(field.table, field.name):
                        self.assertEqual(tables.lookup(field.table, field.name, path), box, (key, path))

    def test_conflicts(self):
        key = "IA IA 1040"
        for bad in ({"federal_agi":"49999"}, {"filing_status":"mfj"}, {"residency":"part-year"},
                    {"federal_taxable_income":"NaN"}, {"reviewed":"0"}):
            with self.assertRaises(ValueError):
                review(request(key, **bad))
        with self.assertRaises(ValueError):
            review(request("MD Form 502", part_year="1"))
        for links in (["federal_agi"]*2, ["other_credits"], [], ["federal_eitc"]):
            with self.assertRaises(ValueError):
                review({**request(key), "resident_links":{key:links}})

    def test_missing_source_isolated(self):
        original = states.compute
        def run(key, values):
            if key == "WI Form 1":
                raise FileNotFoundError("Missing Wisconsin source")
            return original(key, values)
        with patch.object(states, "compute", run):
            rows = states.review_saved({"WI Form 1":{}, "DE PIT-RES":{
                "filing_status":"1", "reviewed":"1", "federal_agi":"50000"}}, 2025)
        self.assertEqual(rows["WI Form 1"]["status"], "blocked")
        self.assertEqual(rows["DE PIT-RES"]["result"]["1"], 50000)

    def test_nested_limits(self):
        sub = tables.rows(tables.Box("flag","Flag","bool",default="1"), limit=3)
        t = tables.rows(("detail","Detail",sub),limit=2)
        self.assertTrue(tables.owns(t,"r","r.2.detail.3.flag"))
        self.assertEqual(tables.build(t,"r",{"r.2.detail.3.flag":""}),
                         [{"detail":[{"flag":False}]}])
        for path in ("r.3.detail.1.flag","r.1.detail.4.flag","r.01.detail.1.flag"):
            self.assertFalse(tables.owns(t,"r",path))
        with self.assertRaises(ValueError):
            tables.build(t,"r",{"r.2.detail.3.flag":"yes"})

    def test_reject_before_saving(self):
        for bad in ({"federal_agi":True}, {"reviewed":"yes"},
                    {"addition_lines":"{}", "addition_lines.2":"15"}):
            with self.assertRaises(ValueError):
                states.entered("DE PIT-RES", bad)


class TransferControls(unittest.TestCase):
    pass


def make_case(key):
    @patch.dict(os.environ, {"TAXORA_STATES":"1"})
    def check(self):
        inputs, links = CASES[key]["inputs"], CASES[key]["links"]
        manual = states.compute(key, {**inputs, **{n:CONTROLS[n] for n in links}})
        with tempfile.TemporaryDirectory() as folder:
            ws = Workspace(folder)
            path = ws.create_client(number="100",code="S",name="Fictional",entity="1040")
            ws.open_client(path)
            try:
                ws.set_state_entries(key, inputs)
                first = ws.review_resident(key, FED, links)
                ws.save()
                ws.close()
                ws.open_client(path)
                result = ws.review_resident(key, FED, links)
                self.assertFalse(ws.dirty)
                self.assertEqual(result, first)
                self.assertEqual(result["states"][key]["result"], manual)
                self.assertEqual(len(result["transfers"]), len(links))
                self.assertFalse(result["can_file"] or result["can_finalize"] or result["can_efile"])
                self.assertFalse(set(links).intersection(ws.state_entries(key)))
            finally:
                ws.close()
    return check


for form in CASES:
    setattr(TransferControls, "test_" + form[:2], make_case(form))
