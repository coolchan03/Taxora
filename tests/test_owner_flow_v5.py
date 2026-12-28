"""2025 individual and issuer review regression controls. No taxpayer data."""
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

from taxora import entry_states
from taxora.activity_review import build
from taxora.form8582_allocation import allocate_8582
from taxora.individual_payroll import digest
from taxora.owner_review import statement
from taxora.review_return import review
from taxora.wage_links import DESTINATIONS, wages
from taxora.workspace import Workspace

ROOT = Path(__file__).resolve().parents[1] / "examples"


def sample(name="linked-owner-2025"):
    return json.loads((ROOT / (name+".json")).read_text())


def rental(name,rent,expense,prior="0",active=True):
    return dict(name=name,rents=str(rent),expenses={"12":str(expense)},prior=prior,active_participation=active)


def calc(*rentals, magi="100000", status="single", together=False):
    return build(dict(reviewed=True,magi=magi,lived_with_spouse=together,
                      treatment={},rentals=list(rentals)),status,2025)


class AllocationTests(unittest.TestCase):
    def test_owner_reconciliation(self):
        for name, count in (("1065",23),("1120S",40)):
            q=sample("issuer-"+name)
            r=review(q,expected_digest=digest(q["allocation"]))
            self.assertEqual(len(r["box_controls"]),count)
            for key,control in r["box_controls"].items():
                total=sum(D(line["amount"]) for owner in r["owners"].values()
                          for line in owner["lines"] if line["box"]==key)
                self.assertEqual(total,D(control["schedule_k"]))
            self.assertFalse(r["can_file"] or r["can_efile"] or r["can_finalize"])

    def test_no_cross_owner_statement(self):
        for form in ("1065","1120S"):
            q=sample("issuer-"+form)
            h=digest(q["allocation"])
            pages=PdfReader(BytesIO(statement(q,h,"owner-a"))).pages
            text=" ".join(p.extract_text() for p in pages)
            self.assertIn("Owner owner-a",text)
            self.assertNotIn("owner-b",text)
            self.assertTrue(all("NOT FOR FILING" in p.extract_text() for p in pages))
            with self.assertRaises(ValueError):
                statement(q,h,"unknown-owner")

    def test_stale_digest(self):
        q=sample("issuer-1065")
        h=digest(q["allocation"])
        q["allocation"]["schedule_k"]["1"]["amount"]="999"
        for source in (h,digest(q["allocation"]),None):
            with self.assertRaises(ValueError):
                review(q,expected_digest=source)

    def test_stale_recipient_link(self):
        q=sample()
        s=q["federal"]["schedule_e_inputs"]
        s["inventory"]["sources"][0]["allocation"]["revision_id"]="other"
        with self.assertRaises(ValueError):
            review(q)

    def test_unreviewed_limit(self):
        q=sample()
        s=q["federal"]["schedule_e_inputs"]
        next(iter(s["treatment"].values()))["basis_at_risk_reviewed"]=False
        with self.assertRaises(ValueError):
            review(q)


class PassiveTests(unittest.TestCase):
    def test_ordinary_rental_limit(self):
        for magi,allowed in ((100000,25000),(110000,20000),(150000,0)):
            r=calc(rental("Unit",5000,35000,"1000"),magi=str(magi))
            self.assertEqual(D(r["part1"]["line25"]),allowed)
            self.assertEqual(D(r["carryforward_candidates"]["Unit"]),31000-allowed)
            self.assertEqual(D(r["summary"]["line41"]),-allowed)

    def test_mfs(self):
        for together,amount in ((True,0),(False,12500)):
            r=calc(rental("Flat",0,15000),status="mfs",magi="40000",together=together)
            self.assertEqual(D(r["part1"]["line25"]),amount)

    def test_prior_loss_absorbed_by_same_activity(self):
        r=calc(rental("A",2000,0,"500"),rental("B",0,3000),magi="160000")
        self.assertEqual(r["part1"]["properties"][0]["line22"],"500.00")
        self.assertEqual(r["carryforward_candidates"],{"B":"1500.00"})
        self.assertEqual(D(r["summary"]["line41"]),0)

    def test_allowance_rounding(self):
        r=calc(*(rental(k,0,10000) for k in "ABC"))
        self.assertEqual(sum(D(x["col_c"]) for x in r["form8582"]["part6"]),25000)
        self.assertEqual(sum(map(D,r["carryforward_candidates"].values())),5000)

    def test_residual_rounding(self):
        for n in range(2,12):
            acts=[rental(str(i),0,10,active=False) for i in range(n)]
            r=calc(*acts,rental("income","1.01",0,active=False))
            self.assertEqual(sum(map(D,r["carryforward_candidates"].values())),n*10-D("1.01"))
            self.assertEqual(D(r["summary"]["line41"]),0)

    def test_multi_form_rounding(self):
        rows=[dict(name="A",kind="other",current="-0.04",
                   forms=[dict(form=f"f{i}",loss_and_prior="0.01") for i in range(4)]),
              dict(name="B",kind="other",current="0.02")]
        r=allocate_8582(filing_status="single",magi="0",activities=rows)
        amounts=[D(x["col_d"]) for x in r["part9"][0]["lines"]]
        self.assertEqual(sum(amounts),D("0.02"))
        self.assertGreaterEqual(min(amounts),0)

    def test_duplicate_activity(self):
        with self.assertRaises(ValueError):
            calc(rental("A",0,50),rental("A",0,100))

    def test_portfolio_duplicate(self):
        q=sample()
        q["federal"]["lines"]["3b"]="800"
        with self.assertRaises(ValueError):
            review(q)

    def test_schedule1_duplicate(self):
        q=sample()
        q["federal"]["schedule1"]={"part1":{"5":"0"}}
        with self.assertRaises(ValueError):
            review(q)


def wage(state,form,n="137",name="job"):
    return {"year":2025,"id":name,"reviewed":True,"box1":"50000","box2":"5000",
            "states":[{"box15":state,"box16":"50000","box17":n,"return":form}]}


FED={"lines":{},"filing_status":"single"}


@patch.dict(os.environ,{"TAXORA_STATES":"1"})
class StateTests(unittest.TestCase):
    def test_all_destinations(self):
        for key, field in DESTINATIONS.items():
            with self.subTest(key=key):
                _,s,_=wages(FED,{key:{}},[wage(key[:2],key)],2025)
                self.assertEqual(s[key][field],"137.00")
                self.assertEqual(D(entry_states.entered(key,s[key])[field]),137)

    def test_full_path(self):
        q=sample()
        initial=deepcopy(q)
        r=review(q)
        self.assertEqual(initial,q)
        self.assertEqual(r["status"],"review")
        self.assertEqual(r["federal"]["schedule1"]["5"],"132600.00")
        self.assertEqual(r["federal"]["form1040"]["11a"],"184906.14")
        self.assertEqual(r["federal"]["form1040"]["25d"],"5000.00")
        de=r["states"]["DE PIT-RES"]["result"]
        self.assertEqual((de["1"],de["4"],de["35"]),(184906,185506,1500))
        self.assertEqual(sum(map(D,r["federal"]["trace"]["schedule_e"]["carryforward_candidates"].values())),37000)

    def test_two_states_one_w2(self):
        q=sample()
        q["state_returns"]["NY IT-201"]={"filing_status":"single","reviewed":"1","federal_agi":"184906.14"}
        row=wage("NY","NY IT-201")["states"][0]
        row["local"]={"NYC":"91","Yonkers":"23"}
        q["w2_only"][0]["states"].append(row)
        r=review(q)
        self.assertEqual(r["federal"]["form1040"]["1z"],"50000.00")
        ny=r["states"]["NY IT-201"]["result"]
        self.assertEqual([ny[str(i)] for i in (72,73,74)],[137,91,23])

    def test_ms_107(self):
        for key,line in (("MS Form 80-105","24"),("MS Form 80-205","26")):
            d={"filing_status":"single","reviewed":"1"}
            if line=="24":
                d["income.38.taxpayer"]="50000"
            else:
                d.update({"income.39.all":"50000","income.39.ms":"25000"})
            _,s,_=wages(FED,{key:d},[wage("MS",key),wage("MS",key,"40","B")],2025)
            self.assertEqual(entry_states.compute(key,s[key])[line],177)
            self.assertEqual(s[key]["statements_107.2.statement_id"],"B")
            with self.assertRaises(ValueError):
                wages(FED,s,[wage("MS",key)],2025)

    def test_conflicting_wages(self):
        key="DE PIT-RES"
        w=wage("DE",key)
        for docs in ([w,w],[dict(w,year=2026)],[dict(w,reviewed=False)],
                     [dict(w,states=w["states"]*2)],[wage("NY",key)],[wage("DE",key,"-1")]):
            with self.assertRaises(ValueError):
                wages(FED,{key:{}},docs,2025)
        with self.assertRaises(ValueError):
            wages(FED,{key:{"withholding":"0"}},[w],2025)

    def test_disabled_states(self):
        with patch.dict(os.environ,{"TAXORA_STATES":"0"}):
            self.assertEqual(review(sample())["status"],"blocked")

    def test_saved_draft_review(self):
        q=sample()
        with tempfile.TemporaryDirectory() as d:
            ws=Workspace(d)
            path=ws.create_client(number="100",code="S",name="Fictional",entity="1040")
            ws.open_client(path)
            try:
                key="DE PIT-RES"
                ws.set_state_entries(key,q["state_returns"][key])
                ws.save()
                ws.close()
                ws.open_client(path)
                result=ws.review_linked_individual(q["federal"],state_keys=[key],
                            resident_links={key:["federal_agi"]},w2_only=q["w2_only"])
                self.assertEqual(result["states"][key]["result"]["35"],1500)
                self.assertFalse(ws.dirty)
                self.assertNotIn("withholding",ws.state_entries(key))
            finally:
                ws.close()


LINES=dict(AZ="53",CA="71",CO="24",CT="18",DC="31",DE="35",GA="24",IA="28",
           ID="46",IL="25",KS="19",KY="31a",MA="38",MD="41",ME="25a",MN="20",
           MO="37",MT="11a",ND="26",NE="36",NY="72",OH="14",OR="33",UT="33",VT="26a",WI="28")


def state_case(key,case):
    def test(self):
        q=sample("review-2025-synthetic")
        q.pop("transfer_de_agi")
        q["state_returns"]={key:case["inputs"]}
        q["resident_links"]={key:case["links"]}
        q["w2_only"]=[wage(key[:2],key)]
        q["federal"]["lines"]["25d"]="5000"
        record=review(q)["states"][key]
        self.assertIsNotNone(record["result"],record["diagnostics"])
        self.assertEqual(D(record["result"][LINES[key[:2]]]),137)
    return test


for form, case in sample("resident-controls-2025").items():
    if form in DESTINATIONS:
        setattr(StateTests,"test_resident_"+form[:2],patch.dict(os.environ,{"TAXORA_STATES":"1"})(state_case(form,case)))

class AllocationPrintTests(unittest.TestCase):
    def test_unused_schedule_rows(self):
        from taxora.k1_print import scorp_k1_instance
        from taxora.scorp_allocation import ALL_LINES
        amounts = dict.fromkeys(ALL_LINES, '0.00')
        amounts['1'] = '145'
        self.assertEqual(set(scorp_k1_instance(amounts)), {(1, '1')})
        for key, value in [('17b', '1'), ('typo', '0')]:
            with self.assertRaises(ValueError):
                scorp_k1_instance({**amounts, key:value})
