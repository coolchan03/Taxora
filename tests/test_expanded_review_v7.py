from copy import deepcopy
from decimal import Decimal as D
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfReader
from taxora.expanded_review import progressive, TRUST, TRANSFER, PAIRS
from taxora.reference_files import reference_path
from taxora.rental_draft import render
from taxora.review_return import review
from taxora.supplement_review import review_pdf
from taxora.workspace import Workspace


def load(name):
    path = Path(__file__).resolve().parents[1]/"examples"/"v7"/(name+".json")
    return json.loads(path.read_text(encoding="utf-8"))


def assets(q):
    return q["federal"]["schedule_e_inputs"]["rentals"][0]["assets"]


@patch.dict(os.environ,{"TAXORA_STATES":"1"})
class ExpandedTests(unittest.TestCase):
    def test_examples(self):
        for name in ("1041-ordinary","706-tax","1116-combined","portfolio-1065",
                     "portfolio-1120S","wage-agreements"):
            q = load(name)
            result = review(q)
            self.assertEqual(q,load(name))
            self.assertFalse(any(result[k] for k in ("can_efile","can_file","can_finalize")))
            for page in PdfReader(BytesIO(review_pdf(result))).pages:
                self.assertIn("NOT FOR FILING",page.extract_text())
            for change in ({"reviewed_scope":False},{"tax_year":2026},{"extra":True}):
                with self.assertRaises(ValueError):
                    review({**q,**change})

    def test_ordinary(self):
        r = review(load("1041-ordinary"))["workpaper"]
        self.assertEqual(r["Schedule G"]["1a"],735)
        self.assertEqual(progressive(D(14000),TRUST),D("3199.50"))
        self.assertEqual(progressive(D(16000),TRUST),D("3906.50"))

    def test_estate(self):
        r = review(load("706-tax"))["workpaper"]["II"]
        self.assertEqual(r["8"],357800)
        self.assertEqual(progressive(D(45000),TRANSFER),9400)

    def test_continuity(self):
        for table in (TRUST, TRANSFER):
            for idx,(floor,base,rate) in enumerate(table[1:],1):
                self.assertEqual(progressive(D(floor),table[:idx]),base)
                self.assertEqual(progressive(D(floor+1),table),base+D(rate)/100)

    def test_foreign_credit(self):
        r = review(load("1116-combined"))["workpaper"]
        self.assertEqual(r["passive"]["III"]["14"],850)
        self.assertEqual(r["IV"]["27"],560)
        self.assertEqual(r["IV"]["28"],500)
        self.assertEqual(r["IV"]["35"],1060)

    def test_combined_cap(self):
        q = load("1116-combined")
        q["inputs"].update({"18":5000,"20":600})
        self.assertEqual(review(q)["workpaper"]["IV"]["35"],600)

    def test_foreign_invalid(self):
        for change in (dict(id="C"),dict(country="US"),dict(deductions=4000),dict(tax=-1)):
            q = load("1116-combined")
            q["inputs"]["categories"]["passive"]["sources"][0].update(change)
            with self.assertRaises(ValueError):
                review(q)

    def test_portfolio(self):
        for name in ("portfolio-1065","portfolio-1120S"):
            q = load(name)
            r = review(q)["workpaper"]
            self.assertEqual(r["K3"]["owner-a"]["CA"]["8"],20)
            self.assertEqual(r["remaining K1 controls"]["owner-a"]["7"],
                             D("33.19") if name.endswith("S") else D("296"))
            countries = q["inputs"]["countries"]
            countries["FR"]["K3"]["owner-a"]["7"] += 400
            with self.assertRaises(ValueError):
                review(q)
            countries["FR"]["K2"]["7"] += 400
            with self.assertRaises(ValueError):
                review(q)

    def test_tie(self):
        q = load("portfolio-1120S")
        q["inputs"]["countries"]["CA"]["K2"]["6"] += 1
        with self.assertRaises(ValueError):
            review(q)

    def test_agreements(self):
        q = load("wage-agreements")
        self.assertEqual(review(q)["workpaper"]["total resident wages"],55000)
        self.assertEqual(len(PAIRS),60)
        del q["inputs"]["jobs"]["B"]
        for resident,state in PAIRS:
            q["inputs"]["resident"] = resident
            q["inputs"]["jobs"]["A"]["state"] = state
            r = review(q)["workpaper"]
            self.assertEqual(r["work states"][state]["covered work state wages"],0)

    def test_agreement_limits(self):
        for home,state,days in (("IL","DE",50),("VA","KY",100),("KY","VA",150),("PA","WV",184)):
            q = load("wage-agreements")
            q["inputs"]["resident"] = home
            del q["inputs"]["jobs"]["B"]
            q["inputs"]["jobs"]["A"].update(state=state,days_in_state=days,daily_commute=False)
            with self.assertRaises(ValueError):
                review(q)

    def test_bonus(self):
        for method,expected in (("standard","10000.00"),("out","0.00"),("transition","4000.00")):
            q=load("rental-election")
            assets(q)[1]["bonus_election"]["method"] = method
            trace = review(q)["federal"]["trace"]["schedule_e"]
            self.assertEqual(trace["asset_ledgers"]["Unit"]["totals"]["special_allowance"],expected)
            if method=="out":
                self.assertIn("5-year",trace["bonus_choices"]["5"])
            self.assertNotIn("special_allowance",assets(q)[1])

    def test_acquired_boundary(self):
        q = load("rental-election")
        election = assets(q)[1]["bonus_election"]
        election.update(acquired="2025-01-19")
        with self.assertRaises(ValueError):
            review(q)
        election.update(method="standard")
        result=review(q)["federal"]["trace"]["schedule_e"]
        self.assertEqual(result["asset_ledgers"]["Unit"]["totals"]["special_allowance"],"4000.00")

    def test_no_double_bonus(self):
        q=load("rental-election")
        assets(q)[1]["special_allowance"]=1
        with self.assertRaises(ValueError):
            review(q)

    def test_conflicting_elections(self):
        q=load("rental-election")
        other=deepcopy(assets(q)[1])
        other["asset_id"]="A3"
        other["bonus_election"]["method"]="out"
        assets(q).append(other)
        with self.assertRaises(ValueError):
            review(q)

    def test_saved_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws=Workspace(tmp)
            path=ws.create_client(number="100",code="S",name="Synthetic",entity="1040")
            ws.open_client(path)
            try:
                q=load("rental-election")
                key="DE PIT-RES"
                ws.set_state_entries(key,q["state_returns"][key])
                ws.save()
                status,pdf=ws.state_review_packet([key])
                self.assertTrue(pdf.startswith(b"%PDF"))
                self.assertFalse(ws.dirty)
                with self.assertRaises(ValueError):
                    ws.state_review_packet([key,key])
            finally:
                ws.close()

    def test_template_guard(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"TAXORA_REFERENCES":tmp}):
            path=reference_path("federal","irs","2025","f1040se--2025.pdf")
            path.parent.mkdir(parents=True)
            path.write_bytes(b"wrong template")
            with self.assertRaises(ValueError):
                render(review(load("rental-election")))

    def test_property_limit(self):
        q=review(load("rental-election"))
        inputs=q["federal"]["trace"]["schedule_e"]["property_inputs"]
        inputs.append(inputs[0])
        with self.assertRaises(ValueError):
            render(q)

    @unittest.skipUnless(reference_path("federal","irs","2025","f1040se--2025.pdf").exists(),
                         "Local IRS template unavailable")
    def test_print(self):
        pages=PdfReader(BytesIO(render(review(load("rental-election"))))).pages
        self.assertEqual(len(pages),3)
        for page in pages:
            self.assertIn("NOT FOR FILING",page.extract_text())
        self.assertIn("14783.75",pages[1].extract_text())
        self.assertIn("132600.00",pages[2].extract_text())
