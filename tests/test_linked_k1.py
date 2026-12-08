import copy
import unittest
from taxora.individual_payroll import WorkpaperError, digest, cents, usd
from taxora.linked_k1 import SCHEMA, SCOPE, INCOME_KEYS, BOX_MAP, calculate
from taxora.diagnostics import DiagnosticError
from test_partnership_workpapers import fixture as partnership_fixture
from test_scorp_allocation import fixture as scorp_fixture
from taxora.partnership_workpapers import allocate
from taxora.scorp_allocation import calculate as scorp

def normalized(form):
    q=(partnership_fixture if form=="1065" else scorp_fixture)()
    q["client_id"]="issuer-partner" if form=="1065" else "issuer-scorp"
    q["return_id"]="return-partner" if form=="1065" else "return-scorp"
    if form=="1065":
        for owner in q["owners"]:owner["owner_id"]="owner-"+owner["owner_id"].lower()
        for payment in q["payments"]:payment["owner_id"]="owner-"+payment["owner_id"].lower()
    else:
        q["owner_ids"]=["owner-"+o.lower() for o in q["owner_ids"]]
        for p in q["ownership_periods"]:p["holdings"]={"owner-"+o.lower():n for o,n in p["holdings"].items()}
        for payment in q["actual_payments"]:payment["owner_id"]="owner-"+payment["owner_id"].lower()
    return q

def link(form,owner="owner-a"):
    q=normalized(form)
    return {"form":form,"allocation":q,"allocation_digest":digest(q),"owner_id":owner,
            "document_id":"doc-"+form.lower()+"-"+owner,"issuer_sequence":1,
            "statement_refs":[],"reviewed":True}

def refresh(q):
    totals=dict.fromkeys(INCOME_KEYS,0)
    for l in q["sources"]:
        source=l["allocation"];l["allocation_digest"]=digest(source)
        r=(allocate if l["form"]=="1065" else scorp)(source,l["allocation_digest"])
        b=r["owners"][l["owner_id"]]["box_candidates"]
        for k,box in BOX_MAP[l["form"]].items():totals[k]+=cents(b[box])
    q["income_controls"]={k:{"amount":usd(n),"source_id":"independent-"+k.replace("_","-"),"reviewed":True} for k,n in totals.items()}
    return q

def fixture(*links):
    return refresh({"schema":SCHEMA,"tax_year":2025,"client_id":"owner-a","return_id":"recipient-return",
        "revision_id":"recipient-rev1","destination_sequence":1,"filing_status":"single",
        "owner_ids":["owner-a"],"reviewer_id":"reviewer-one","scope":dict.fromkeys(SCOPE,True),
        "sources":list(links) if links else [link("1065")]})

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class LinkedK1Tests(unittest.TestCase):
    def test_actual_partnership_calculation(self):
        r=run();self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["source_income_totals"],{"interest":"600.00","ordinary_dividends":"1200.00",
                         "qualified_dividends":"900.00","tax_exempt_interest":"300.00"})
        e=r["entries"][0];lines={x["box"]:x for x in e["lines"]}
        self.assertEqual(lines["1"]["amount"],"24000.00")
        self.assertEqual(lines["2"]["amount"],"-6000.00")
        self.assertEqual(lines["4c"]["amount"],"18000.00")
        self.assertEqual(lines["19:D"]["amount"],"6000.00")
        self.assertEqual(e["provenance"]["cash_contributions"],"1000.00")
        self.assertTrue(all(x["requires_tax_treatment"] for x in e["lines"]))
    def test_scorp_normalized_codes_and_unhandled_items(self):
        r=run(fixture(link("1120S")));self.assertTrue(r["component_reconciled"])
        e=r["entries"][0];b={x["box"]:x["amount"] for x in e["lines"]}
        self.assertEqual(b["1"],"108600.00");self.assertEqual(b["16:D"],"1000.00")
        self.assertEqual(r["source_income_totals"]["interest"],"108.60")
        self.assertTrue(e["provenance"]["unhandled_issuer_items"])
        self.assertIn("K1.STATEMENTS_REQUIRE_REVIEW",{d["code"] for d in r["diagnostics"]})
    def test_two_issuer_inventory(self):
        q=fixture(link("1065"),link("1120S"));r=run(q)
        self.assertEqual(len(r["entries"]),2)
        self.assertEqual(r["source_income_totals"]["interest"],"708.60")
        self.assertEqual(r["destination_sequence_candidate"],3)
        self.assertEqual(len({e["source_fingerprint"] for e in r["entries"]}),2)
    def test_joint_return_two_distinct_owners(self):
        a=link("1065");b=link("1065","owner-b")
        q=fixture(a,b);q.update(filing_status="mfj",owner_ids=["owner-a","owner-b"])
        r=run(q);self.assertEqual(len(r["entries"]),2)
        self.assertEqual(r["source_income_totals"]["interest"],"1000.00")
        self.assertEqual(r["source_income_totals"]["ordinary_dividends"],"2000.00")
    def test_same_economic_source_rejected_even_new_doc_id(self):
        q=fixture();d=copy.deepcopy(q["sources"][0]);d["document_id"]="different-doc";q["sources"].append(d)
        with self.assertRaises(WorkpaperError):run(q)
    def test_duplicate_document_across_issuers(self):
        q=fixture(link("1065"),link("1120S"));q["sources"][1]["document_id"]=q["sources"][0]["document_id"]
        with self.assertRaises(WorkpaperError):run(q)
    def test_mixed_issuer_revisions_rejected(self):
        q=fixture(link("1065"),link("1065","owner-b"));q.update(filing_status="mfj",owner_ids=["owner-a","owner-b"])
        l=q["sources"][1];l["allocation"]["revision_id"]="new-revision";l["allocation_digest"]=digest(l["allocation"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_stale_source_digest_rejected(self):
        q=fixture();q["sources"][0]["allocation"]["revision_id"]="new-revision"
        with self.assertRaises(WorkpaperError):run(q)
    def test_unreconciled_issuer_rejected(self):
        q=fixture();l=q["sources"][0];l["allocation"]["page1_line23"]["amount"]="39999";l["allocation_digest"]=digest(l["allocation"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_recipient_and_self_return(self):
        q=fixture();q["sources"][0]["owner_id"]="owner-b"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["return_id"]="return-partner"
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_source_identity(self):
        q=fixture();l=q["sources"][0];l["allocation"]["client_id"]="owner-a";l["allocation_digest"]=digest(l["allocation"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_control_mismatch_suppresses_totals(self):
        q=fixture();q["income_controls"]["interest"]["amount"]="599.99";r=run(q)
        self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["source_income_totals"])
        self.assertEqual(r["controls"]["interest"]["difference"],"0.01")
    def test_opaque_refs_and_statement_review(self):
        q=fixture();q["sources"][0]["statement_refs"]=["stmt-qbi"];r=run(q)
        self.assertEqual(r["entries"][0]["statement_refs"],["stmt-qbi"])
        self.assertIn("K1.STATEMENTS_REQUIRE_REVIEW",{d["code"] for d in r["diagnostics"]})
        q["sources"][0]["statement_refs"]=["stmt-qbi","stmt-qbi"]
        with self.assertRaises(WorkpaperError):run(q)
    def test_filing_status_scope_and_missing_review(self):
        q=fixture();q["filing_status"]="mfj"
        with self.assertRaises(WorkpaperError):run(q)

    def test_link_refusal_has_schedule_k1_diagnostic(self):
        q=fixture();q["filing_status"]="unsupported"
        with self.assertRaises(DiagnosticError) as ctx:run(q)
        self.assertEqual(ctx.exception.diagnostic.form,"Schedule K-1")
        q=fixture();q["scope"][SCOPE[0]]=False
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["sources"][0]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(q)
    def test_no_mutation_or_posting(self):
        q=fixture();before=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,before);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
        self.assertTrue(r["entries"][0]["requires_recipient_tax_treatment"])
