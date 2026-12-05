"""Revision-bound reviewed workpaper storage, synthetic SQLite only."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from taxora import return_store
from taxora.individual_payroll import digest
from taxora.reviewed_return_binding import KEY,preview,attach,replay,ReviewBindingError,LIMIT_RECORDS
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_return_store import memory_store
from test_return_identity import full_identity
from test_linked_k1 import fixture as inventory_fixture,refresh as refresh_inventory

def identity(**changes):
    return full_identity(tax_year=2025,primary_form="1040",period_start="2025-01-01",
                         period_end="2025-12-31",**changes)

def create(store,**kwargs):
    return store.create_return(kwargs.get("identity",identity()),kwargs.get("data",{
        "filing_status":"single","inputs":{"wages":"1000.00"},"notes":["synthetic note"]}),
        provenance={"source":"synthetic-workpaper-test"})

def request(s):
    q=inventory_fixture();old=q["client_id"];new=s["client_id"]
    def remap(v):
        if type(v) is str:return new if v==old else v
        if type(v) is list:return [remap(x) for x in v]
        if type(v) is dict:return {remap(k):remap(x) for k,x in v.items()}
        return v
    q=remap(q)
    q.update(client_id=new,return_id=s["return_id"],revision_id=s["digest"])
    refresh_inventory(q)
    return q

def args(s,q=None):
    q=request(s) if q is None else q
    return (s["return_id"],s["revision"],s["digest"],json.dumps(q).encode(),digest(q))

class ReviewBindingTests(unittest.TestCase):
    def setUp(self):
        self.store=memory_store(return_store);self.addCleanup(self.store.close);self.s=create(self.store)
    def test_preview_is_read_only(self):
        x=preview(self.store,*args(self.s));self.assertFalse(x["attachment_saved"])
        self.assertTrue(x["receipt"]["component_reconciled"])
        self.assertEqual(x["receipt"]["source_snapshot_digest"],self.s["digest"])
        self.assertEqual(self.store.history(self.s["return_id"]),[self.s])
    def test_attach_preserves_draft_and_original_revision(self):
        x=attach(self.store,*args(self.s));self.assertTrue(x["attachment_saved"])
        h=self.store.get_return(self.s["return_id"])
        self.assertEqual(h["revision"],2);self.assertEqual(h["data"]["inputs"],self.s["data"]["inputs"])
        self.assertEqual({k:v for k,v in h["data"].items() if k!=KEY},self.s["data"])
        self.assertEqual(self.store.get_return(self.s["return_id"],1),self.s)
        self.assertEqual(x["receipt"]["attachment_revision"],2)
        y=replay(self.store,self.s["return_id"],x["record_id"])
        self.assertEqual(y["result"],x["result"]);self.assertTrue(y["head_substantive_payload_matches_source"])
        self.assertTrue(y["requires_current_revision_review"])
        self.assertFalse(any(y[k] for k in ("can_finalize","can_file","can_efile")))
    def test_later_edit_marks_payload_different(self):
        x=attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        h["data"]["inputs"]["wages"]="2000.00"
        self.store.save_return(self.s["return_id"],h["data"],expected_revision=2)
        y=replay(self.store,self.s["return_id"],x["record_id"])
        self.assertFalse(y["head_substantive_payload_matches_source"]);self.assertEqual(y["head_revision"],3)
        self.assertEqual(y["result"],x["result"])
    def test_multiple_attachments_preserve_history(self):
        a=attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        b=attach(self.store,*args(h))
        self.assertNotEqual(a["record_id"],b["record_id"])
        self.assertEqual(len(self.store.get_return(self.s["return_id"])["data"][KEY]),2)
        for row in (a,b):
            self.assertEqual(replay(self.store,self.s["return_id"],row["record_id"])["receipt"],row["receipt"])
    def test_stale_head_and_snapshot_digest(self):
        self.store.save_return(self.s["return_id"],self.s["data"],expected_revision=1)
        with self.assertRaisesRegex(ReviewBindingError,"revision or snapshot"):attach(self.store,*args(self.s))
        h=self.store.get_return(self.s["return_id"]);a=list(args(h));a[2]="0"*64
        with self.assertRaises(ReviewBindingError):preview(self.store,*a)
    def test_wrong_request_identity(self):
        for k,v in (("client_id","other"),("return_id","other"),("revision_id","old"),("filing_status","mfj"),("tax_year",2024)):
            q=request(self.s);q[k]=v
            with self.subTest(k=k),self.assertRaises(ReviewBindingError):attach(self.store,*args(self.s,q))
        self.assertEqual(self.store.history(self.s["return_id"]),[self.s])
    def test_separate_request_digest_and_no_result_import(self):
        a=list(args(self.s));a[-1]="0"*64
        with self.assertRaises(ReviewBindingError):attach(self.store,*a)
        r=preview(self.store,*args(self.s))["result"]
        with self.assertRaises(ReviewBindingError):attach(self.store,*args(self.s,r))
    def test_unreconciled_review_retains_diagnostics_only(self):
        q=request(self.s);q["income_controls"]["interest"]["amount"]="0.00"
        x=attach(self.store,*args(self.s,q));self.assertFalse(x["receipt"]["component_reconciled"])
        self.assertIsNone(x["result"]["source_income_totals"])
        y=replay(self.store,self.s["return_id"],x["record_id"]);self.assertEqual(x["result"],y["result"])
    def test_other_form_and_unconfirmed_identity_rejected(self):
        for i in (identity(jurisdiction="US-TX"),identity(confirmed=False)):
            s=create(self.store,identity=i)
            with self.subTest(i=i),self.assertRaises(ReviewBindingError):preview(self.store,*args(s))
        s=create(self.store,data={"inputs":{}})
        with self.assertRaises(ReviewBindingError):preview(self.store,*args(s))
    def test_concurrent_save_preserves_other_edit(self):
        original=self.store.save_return
        def race(rid,data,**kw):
            changed=copy.deepcopy(self.s["data"]);changed["inputs"]["wages"]="1234"
            original(rid,changed,expected_revision=1)
            return original(rid,data,**kw)
        with patch.object(self.store,"save_return",side_effect=race),self.assertRaises(return_store.ReturnVersionConflict):
            attach(self.store,*args(self.s))
        h=self.store.get_return(self.s["return_id"])
        self.assertNotIn(KEY,h["data"]);self.assertEqual(h["data"]["inputs"]["wages"],"1234")
    def test_tampered_or_rewritten_receipt_not_replayed(self):
        x=attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        row=h["data"][KEY][0];row["receipt"]["result_digest"]="0"*64
        row["record_id"]=digest({"receipt":row["receipt"],"request":row["request"]})
        self.store.save_return(self.s["return_id"],h["data"],expected_revision=2)
        with self.assertRaises(ReviewBindingError):replay(self.store,self.s["return_id"],row["record_id"])
        with self.assertRaises(ReviewBindingError):replay(self.store,self.s["return_id"],x["record_id"])
    def test_bad_existing_attachment_inventory(self):
        s=create(self.store,data={"filing_status":"single",KEY:[{"record_id":"0"*64}]})
        with self.assertRaises(ReviewBindingError):attach(self.store,*args(s))
        s=create(self.store,data={"filing_status":"single",KEY:[None]*(LIMIT_RECORDS+1)})
        with self.assertRaises(ReviewBindingError):preview(self.store,*args(s))
    def test_disk_reopen_and_recompute(self):
        with tempfile.TemporaryDirectory(prefix="taxora-binding-test-") as d:
            p=Path(d)/"synthetic.taxora"
            with return_store.ReturnStore.create(p,client_number="SYN-REVIEW",client_code="SYN",display_name="Synthetic",entity_type="individual") as store:
                s=create(store);x=attach(store,*args(s))
            with return_store.ReturnStore(p) as store:
                y=replay(store,s["return_id"],x["record_id"])
                self.assertEqual(y["result"],x["result"])
                self.assertEqual(store.get_return(s["return_id"],1),s)
