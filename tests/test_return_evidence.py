"""Return evidence inventory, metadata-only lineage and CLI file operations."""
import contextlib,copy,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from taxora import return_store
from taxora.__main__ import main
from taxora.individual_payroll import digest
from taxora.reviewed_return_binding import (
    KEY,preview,attach,replay,inspect_store,inspect_file,operate_file,ReviewBindingError,
)
from test_reviewed_return_binding import memory_store,create,identity,args,request

class EvidenceInventoryTests(unittest.TestCase):
    def setUp(self):
        self.store=memory_store(return_store);self.addCleanup(self.store.close)
        self.s=create(self.store)
    def test_inspection_only_eligible_returns_and_no_draft_or_request(self):
        create(self.store,identity=identity(jurisdiction="US-TX"))
        create(self.store,identity=identity(confirmed=False))
        create(self.store,data={"inputs":{"unreviewed":"1"}})
        r=inspect_store(self.store);self.assertEqual(len(r["returns"]),1)
        h=r["returns"][0]
        self.assertEqual(h["return_id"],self.s["return_id"])
        self.assertEqual(h["snapshot_digest"],self.s["digest"])
        self.assertEqual(h["revision"],1);self.assertEqual(h["records"],[])
        self.assertNotIn("data",h);self.assertNotIn("notes",json.dumps(r))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
        self.assertEqual(self.store.history(self.s["return_id"]),[self.s])
    def test_metadata_and_staleness_after_attachment_and_edit(self):
        x=attach(self.store,*args(self.s))
        h=inspect_store(self.store)["returns"][0];self.assertEqual(h["revision"],2)
        row=h["records"][0]
        self.assertEqual(row["record_id"],x["record_id"]);self.assertEqual(row["receipt"],x["receipt"])
        self.assertNotIn("request",row);self.assertTrue(row["head_substantive_payload_matches_source"])
        self.assertTrue(row["requires_current_revision_review"])
        current=self.store.get_return(self.s["return_id"]);current["data"]["inputs"]["wages"]="9999.00"
        self.store.save_return(self.s["return_id"],current["data"],expected_revision=2)
        h=inspect_store(self.store)["returns"][0]
        self.assertEqual(h["revision"],3);self.assertFalse(h["records"][0]["head_substantive_payload_matches_source"])
    def test_rehashed_forged_receipt_blocks_inspection_and_new_attachment(self):
        x=attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        row=h["data"][KEY][0];row["receipt"]["result_digest"]="0"*64
        row["record_id"]=digest({"receipt":row["receipt"],"request":row["request"]})
        h=self.store.save_return(self.s["return_id"],h["data"],expected_revision=2)
        with self.assertRaisesRegex(ReviewBindingError,"metadata-only"):inspect_store(self.store)
        with self.assertRaisesRegex(ReviewBindingError,"metadata-only"):attach(self.store,*args(h))
        self.assertEqual(self.store.get_return(self.s["return_id"]),h)
    def test_request_body_tamper_with_rehashed_row_rejected(self):
        x=attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        row=h["data"][KEY][0];row["request"]["income_controls"]["interest"]["amount"]="0"
        row["record_id"]=digest({"receipt":row["receipt"],"request":row["request"]})
        self.store.save_return(self.s["return_id"],h["data"],expected_revision=2)
        with self.assertRaisesRegex(ReviewBindingError,"digests"):inspect_store(self.store)
    def test_malformed_receipt_schema_is_safe_validation_error(self):
        attach(self.store,*args(self.s));h=self.store.get_return(self.s["return_id"])
        row=h["data"][KEY][0];row["receipt"]["request_schema"]=[]
        row["record_id"]=digest({"receipt":row["receipt"],"request":row["request"]})
        self.store.save_return(self.s["return_id"],h["data"],expected_revision=2)
        with self.assertRaises(ReviewBindingError):inspect_store(self.store)
    def test_inspection_is_detached(self):
        attach(self.store,*args(self.s))
        r=inspect_store(self.store);r["returns"][0]["records"][0]["receipt"]["result_digest"]="x"
        self.assertNotEqual(inspect_store(self.store)["returns"][0]["records"][0]["receipt"]["result_digest"],"x")

class EvidenceFileTests(unittest.TestCase):
    def cli(self,a):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):c=main(a)
        return c,o.getvalue(),e.getvalue()
    def test_cli_list_and_unrelated_options(self):
        with patch("taxora.reviewed_return_binding.inspect_file",return_value={"returns":[]}) as f:
            c,o,e=self.cli(["--list-reviewed-returns","--return-db","synthetic.taxora"])
            self.assertEqual(c,0,e);self.assertEqual(json.loads(o),{"returns":[]})
            f.assert_called_once_with(Path("synthetic.taxora"))
        for a in ([],["--return-db","x.taxora","--return-id","x"],
                  ["--return-db","x.taxora","--review-digest","0"*64],
                  ["--return-db","x.taxora","--expected-revision","1"]):
            c,o,e=self.cli(["--list-reviewed-returns",*a]);self.assertEqual(c,1);self.assertFalse(o)
    def test_missing_database_and_non_taxora_rejected(self):
        for path in (None,{},Path.cwd(),Path.cwd()/"missing-evidence.taxora"):
            with self.subTest(path=path),self.assertRaises(ReviewBindingError):inspect_file(path)
    def test_actual_file_inventory_preview_attach_and_replay(self):
        with tempfile.TemporaryDirectory(prefix="taxora-evidence-adapter-",dir=Path.cwd()) as d:
            db=Path(d)/"synthetic.taxora";file=Path(d)/"review.json"
            with return_store.ReturnStore.create(db,client_number="SYN-EVIDENCE",client_code="SYN",display_name="Synthetic",entity_type="individual") as store:
                s=create(store);q=request(s)
            file.write_text(json.dumps(q),encoding="utf-8")
            head=inspect_file(db)["returns"][0];self.assertEqual(head["snapshot_digest"],s["digest"])
            options=dict(request_path=file,expected_revision=head["revision"],snapshot_digest=head["snapshot_digest"],review_digest=digest(q))
            prev=operate_file("preview",db,s["return_id"],**options);self.assertFalse(prev["attachment_saved"])
            saved=operate_file("attach",db,s["return_id"],**options);self.assertTrue(saved["attachment_saved"])
            replayed=operate_file("replay",db,s["return_id"],record_id=saved["record_id"])
            self.assertEqual(replayed["result"],prev["result"])
            self.assertEqual(inspect_file(db)["returns"][0]["records"][0]["record_id"],saved["record_id"])
