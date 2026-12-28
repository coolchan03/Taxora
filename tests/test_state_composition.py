"""Synthetic whole-return transfers, workspace isolation and registry behavior."""
import os
import tempfile
import unittest
from decimal import Decimal as D
from unittest.mock import patch

from taxora import entry_states as states
from taxora.workspace import Workspace
from taxora.state_ms_form80_320 import compute_80_320


def case(nonresident=False, withheld=0):
    key = "MS Form 80-205" if nonresident else "MS Form 80-105"
    fields = {"filing_status":"single", "reviewed":"1", "withholding":str(withheld)}
    if nonresident:
        fields.update({"income.39.all":"50000","income.39.ms":"50000"})
    else:
        fields["income.38.taxpayer"]="50000"
    options={"ordinary":"yes", "prior":"1000", "withdrawal":"500",
             "estimates":"no", "filing":"0", "payment":"0"}
    for col,months in zip("ABCD","2343"):
        options["paid_"+col]=str(withheld if col=="A" else 0)
        options["months_"+col]=months
    fields.update({"worksheet_320."+k:v for k,v in options.items()})
    return key,fields


@patch.dict(os.environ, {"TAXORA_STATES":"1"})
class StateComposition(unittest.TestCase):
    def test_due(self):
        for nr in (False,True):
            r=states.compute(*case(nr))
            s=r["worksheet_320"]
            self.assertIn("(nonresident" if nr else "(resident", s["form"])
            self.assertEqual(s["line1"],r["22" if nr else "20"])
            self.assertEqual(s["line13"],r["36" if nr else "35"])
            self.assertEqual(s["line11"],D("40.00"))
            self.assertEqual(s["line12"],50)
            self.assertEqual(r["37" if nr else "36"],90)
            self.assertEqual(r["38" if nr else "37"],s["line13"]+90)

    def test_overpayment(self):
        for nr in (False,True):
            r=states.compute(*case(nr,2500))
            self.assertEqual(r["32" if nr else "30"],50)
            self.assertEqual(r["37" if nr else "36"],0)
            self.assertEqual(r["35" if nr else "34"],r["31" if nr else "29"]-50)

    def test_conflicts(self):
        for edit in ({"interest_and_penalty":"80"},{"worksheet_320.ordinary":"no"},
                     {"worksheet_320.paid_D":"100"},{"worksheet_320.prior":""}):
            key, fields=case()
            with self.assertRaises(ValueError):
                states.compute(key,{**fields,**edit})

    def test_minimum_vs_cap(self):
        args=dict(liability_2025="500",liability_2024="0",no_estimates_paid=True,
                  late_filing_months=1, late_payment_months=0,
                  installments={k:dict(withheld_or_paid="0",months=0) for k in "ABCD"})
        for balance in ("400","1000","2000"):
            r=compute_80_320(**args,balance_due=balance)
            self.assertEqual(r["line4"],400)
            self.assertEqual(r["line14"],100)
        with self.assertRaises(ValueError):
            compute_80_320(**args,balance_due="399.99")

    def test_default_flags_and_zero(self):
        key="DE PIT-RES"
        raw={"federal_agi":0,"filing_status":"1","reviewed":True,"eitc":"90","eitc_refundable":"1"}
        kept=states.entered(key,raw)
        self.assertEqual(kept["federal_agi"],"0")
        self.assertNotIn("eitc_refundable",kept)
        self.assertEqual(states.compute(key,raw),states.compute(key,kept))
        self.assertEqual(states.compute(key,kept)["34"],90)
        self.assertEqual(states.compute(key,dict(kept,eitc_refundable=""))["34"],0)

    def test_batch_after_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            ws=Workspace(folder)
            path=ws.create_client(number="100",code="S",name="Fictional",entity="1040")
            ws.open_client(path)
            key,fields=case()
            ws.set_state_entries(key,fields)
            ws.set_state_entries("DE PIT-RES",{"filing_status":"1","reviewed":"1"})
            ws.save()
            ws.close()
            ws.open_client(path)
            self.assertFalse(ws.dirty)
            rows=ws.state_workpapers()
            self.assertEqual(rows[key]["result"]["36"],90)
            self.assertEqual(rows["DE PIT-RES"]["status"],"blocked")
            self.assertTrue(any(d.form=="DE PIT-RES" and d.severity=="blocker" for d in ws.diagnostics()))
            self.assertEqual(ws.diagnostics(include_states=False),[])
            self.assertFalse(ws.dirty)
            ws.set_state_entries(key,{**fields,"worksheet_320.withdrawal":"0"})
            self.assertEqual(ws.state_workpapers()[key]["result"]["36"],40)
            ws.close()

    def test_all_form_switches(self):
        drafts={key:{} for key in states.FORMS}
        with patch.dict(os.environ,{"TAXORA_STATES":"0"}):
            rows=states.review_saved(drafts,2025)
            self.assertEqual(len(rows),len(drafts))
            for r in rows.values():
                self.assertEqual(r["status"],"blocked")
                self.assertFalse(r["can_file"] or r["can_efile"])
                self.assertIn("not active",r["diagnostics"][0].message)
        self.assertTrue(all(r["status"]=="blocked" for r in states.review_saved(drafts,2026).values()))

    def test_all_saved_default_flags(self):
        for key in states.FORMS:
            for f in states.fields(key):
                if f.kind=="bool" and f.default=="1":
                    with self.subTest(form=key,flag=f.name):
                        self.assertEqual(states.entered(key,{f.name:"1"}),{})
                        self.assertEqual(states.entered(key,{f.name:""}),{f.name:""})
