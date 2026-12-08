"""Integrated linked tax workpapers and explicit immutable-return evidence operations."""
import contextlib,copy,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.individual_payroll import digest
from taxora.reviewed_package import calculate_bytes,ReviewedPackageError
from taxora.reviewed_return_binding import preview,attach,replay,operate_file,ReviewBindingError,KEY
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,calculate_reviewed_display,ExampleError
from taxora import return_store
from test_linked_k1_tax import fixture,portfolio_only,tax_env,repin,run
from test_linked_k1_income import bind,income_review
from test_linked_k1 import refresh as refresh_inventory
from test_reviewed_return_binding import memory_store,create,args,request
BASE=Path(__file__).resolve().parents[1]/"examples"
PORT="linked-k1-tax-portfolio";CHILD="linked-k1-tax-child";NOL="linked-k1-tax-nol"

def tax_request(s):
    q=fixture(route="credits");inv=portfolio_only()["linked_k1"];old=inv["client_id"];cid=s["client_id"]
    def remap(v):
        if type(v) is str:return cid if v==old else v
        if type(v) is list:return [remap(x) for x in v]
        if type(v) is dict:return {remap(k):remap(x) for k,x in v.items()}
        return v
    inv=remap(inv);inv.update(client_id=cid,return_id=s["return_id"],revision_id=s["digest"])
    refresh_inventory(inv)
    link=bind(inv,income_review(inv,{"2a":"500","2b":"20600","3a":"1000","3b":"1600"},benefits="20000",expected_ss="3850"),
              {"2a":"200","2b":"20000","3a":"100","3b":"400"})
    q.update({k:link[k] for k in ("client_id","return_id","revision_id","filing_status")})
    q["linked_income"]=link;q["individual_tax"]=tax_env(link,settle=True,credit=True)
    return repin(q)

class LinkedTaxIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_tax_cli_and_generic_import(self):
        for key,refund in ((PORT,"67.00"),(CHILD,"1000.00"),(NOL,"1000.00")):
            x=EXAMPLES[key]
            for flag in ("--linked-k1-tax","--reviewed-package"):
                with self.subTest(key=key,flag=flag):
                    c,o,e=self.cli([flag,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
                    self.assertEqual(c,0,e);self.assertFalse(e)
                    r=json.loads(o);self.assertTrue(r["component_reconciled"])
                    self.assertEqual(r["1040_line_candidates"]["35a"],refund)
                    self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_tax_cli_requires_digest(self):
        for flag in ("--linked-k1-tax","--reviewed-package"):
            for tail in ([],["--review-digest","0"*64]):
                c,o,e=self.cli([flag,str(BASE/EXAMPLES[PORT]["file"]),*tail])
                self.assertEqual(c,1);self.assertFalse(o);self.assertIn("digest",e.lower())
    def test_tax_viewer(self):
        for key,tax,refund in ((PORT,"$933.00","$67.00"),(CHILD,"$0.00","$1,000.00"),(NOL,"$0.00","$1,000.00")):
            with self.subTest(key=key):
                d=calculate_example(BASE,key);s=dict(d.summary)
                self.assertEqual(s["Reconciled component"],"Yes")
                self.assertEqual(s["Total tax"],tax);self.assertEqual(s["Refund"],refund)
                self.assertTrue(filter_groups(d.groups,"Linked tax reviewed stages"))
                self.assertTrue(filter_groups(d.groups,"Form 1040 - Tax, payments and settlement"))
        d=calculate_example(BASE,NOL)
        self.assertEqual(dict(d.summary)["Total NOL carryout candidate"],"$350,000.00")
        self.assertTrue(filter_groups(d.groups,"Schedule 1 - Linked loss and NOL components"))
        self.assertTrue(filter_groups(calculate_example(BASE,CHILD).groups,"Schedule 8812"))
    def test_mismatch_hides_tax_and_refund(self):
        q=fixture(route="settlement");q["linked_income"]["non_k1_portfolio"]["2b"]["amount"]="19999.99"
        d=build_display(run(repin(q)));s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"No");self.assertNotIn("Refund",s)
        self.assertFalse(filter_groups(d.groups,"Form 1040 - Tax, payments and settlement"))
        self.assertTrue(any(c=="K1.1040_SOURCE_MISMATCH" for c,_,_ in d.diagnostics))
    def test_nol_cross_control_difference_visible(self):
        q=fixture("ordinary");d=q["individual_tax"]["records"]["income_chain"]["records"]["deductions"]
        d["people"][0]["birth_date"]="1950-01-01";t=q["individual_tax"]["records"]["tax"]
        t["selected_deduction"]="17750";t["schedule1a"]="6000";t["controls"]["income_before_qbi"]="-336750"
        view=build_display(run(repin(q)))
        self.assertEqual(dict(view.summary)["Reconciled component"],"No")
        self.assertNotIn("Total NOL carryout candidate",dict(view.summary))
        self.assertTrue(any(c=="K1.TAX_CROSS_MISMATCH" and "$2,000.00" in m for c,_,m in view.diagnostics))
    def test_nested_tax_filing_admission_blocked(self):
        q=fixture(route="credits")
        for route in ("linked_income_result","individual_tax_result"):
            r=run(q);r[route]["can_efile"]=True
            with self.subTest(route=route),self.assertRaises(ExampleError):build_display(r)
            with patch("taxora.reviewed_package._dispatch",return_value=r),self.assertRaises(ReviewedPackageError):
                calculate_bytes(json.dumps(q).encode(),digest(q))
        r=run(q);r["individual_tax_result"]["tax_settlement"]["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
        with patch("taxora.reviewed_package._dispatch",return_value=r),self.assertRaises(ReviewedPackageError):
            calculate_bytes(json.dumps(q).encode(),digest(q))
    def test_external_reviewed_display(self):
        x=EXAMPLES[CHILD];d=calculate_reviewed_display(BASE/x["file"],x["review_digest"])
        self.assertEqual(dict(d.summary)["Refund"],"$1,000.00")
        self.assertIn(("Imported canonical request SHA-256",x["review_digest"]),d.sources)
    def test_scoped_coverage(self):
        n="linked-k1-tax-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),61)
    def test_bind_tax_request_to_native_return(self):
        with memory_store(return_store) as store:
            s=create(store);q=tax_request(s)
            x=preview(store,*args(s,q));self.assertFalse(x["attachment_saved"])
            self.assertEqual(x["result"]["1040_line_candidates"]["35a"],"1000.00")
            y=attach(store,*args(s,q));z=replay(store,s["return_id"],y["record_id"])
            self.assertEqual(y["result"],z["result"])
            self.assertEqual(store.get_return(s["return_id"],1),s)
            self.assertEqual(store.get_return(s["return_id"])["data"]["inputs"],s["data"]["inputs"])
    def test_cli_binding_modes_and_argument_forwarding(self):
        flags={"--bind-reviewed-workpaper":"preview","--attach-reviewed-workpaper":"attach","--replay-reviewed-workpaper":"replay"}
        for flag,mode in flags.items():
            a=[flag,"0"*64 if mode=="replay" else "review.json","--return-db","existing.taxora","--return-id","return-id"]
            if mode!="replay":a+=["--expected-revision","1","--snapshot-digest","1"*64,"--review-digest","2"*64]
            with patch("taxora.reviewed_return_binding.operate_file",return_value={"attachment_saved":mode!="preview"}) as f:
                c,o,e=self.cli(a);self.assertEqual(c,0,e)
                self.assertEqual(f.call_args.args[0],mode)
                self.assertEqual(f.call_args.args[1],Path("existing.taxora"))
                self.assertEqual(f.call_args.args[2],"return-id")
                self.assertEqual(f.call_args.kwargs["expected_revision"],None if mode=="replay" else 1)
                self.assertEqual(f.call_args.kwargs["record_id"],"0"*64 if mode=="replay" else None)
    def test_cli_binding_rejects_unrelated_or_missing_options(self):
        for a in (["--coverage","--return-db","unused.taxora"],["--coverage","--return-id","x"],
                  ["--bind-reviewed-workpaper","request.json"],["--attach-reviewed-workpaper","request.json"],
                  ["--replay-reviewed-workpaper","0"*64]):
            c,o,e=self.cli(a);self.assertEqual(c,1);self.assertFalse(o);self.assertTrue(e)
    def test_file_adapter_requires_existing_database(self):
        for operation in ("preview","attach","replay"):
            with self.subTest(operation=operation),self.assertRaises(ReviewBindingError):
                operate_file(operation,BASE/"missing.taxora","wrong")
    def test_binding_options_not_used_to_create_or_modify_other_files(self):
        p=BASE/EXAMPLES[PORT]["file"];before=p.read_bytes()
        c,o,e=self.cli(["--attach-reviewed-workpaper",str(p),"--return-db",str(p),"--return-id","x",
                         "--expected-revision","1","--snapshot-digest","1"*64,"--review-digest","2"*64])
        self.assertEqual(c,1);self.assertFalse(o);self.assertEqual(p.read_bytes(),before)
