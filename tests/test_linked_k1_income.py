"""Independent reviewed investment and ordinary-loss income bridge controls."""
import copy,unittest
from taxora.individual_payroll import WorkpaperError,digest
from taxora.linked_k1_income import SCHEMA,SCOPE,calculate
from test_linked_k1 import fixture as inventory_fixture,link,refresh as inventory_refresh
from test_linked_k1_nol import fixture as chain_fixture,refresh as chain_refresh
from test_individual_retirement_income import income_fixture,ipins
from test_individual_workpapers import envelope

def m(n,source):return {"amount":str(n),"source_id":source,"reviewed":True}

def income_review(inv,vals,benefits="0",expected_ss="0"):
    t=income_fixture(status=inv["filing_status"],vals=vals,benefits=benefits,expected_ss=expected_ss)
    def remap(x):
        if type(x) is dict:
            for k,v in list(x.items()):
                if k=="client_id":x[k]=inv["client_id"]
                elif k=="revision_id" and v=="r1":x[k]=inv["revision_id"]
                elif k=="owner_id" and v in ("p1","p2"):x[k]=inv["owner_ids"][int(v[-1])-1]
                else:remap(v)
        elif type(x) is list:
            for v in x:remap(v)
    for x in t:remap(x)
    # Upstream roster-specific prior revision is unchanged.
    return envelope("income",dict(zip(("income","retirement","retirement_prior","payroll"),t)),ipins(t))

def bind(inv,inc,external,chain=None):
    return {"schema":SCHEMA,"tax_year":2025,**{k:inv[k] for k in ("client_id","return_id","revision_id","filing_status")},
        "scope":dict.fromkeys(SCOPE,True),"linked_k1":inv,"linked_k1_digest":digest(inv),
        "income_workpaper":inc,"income_workpaper_digest":digest(inc),
        "non_k1_portfolio":{k:m(v,"nonlinked-"+k) for k,v in external.items()},
        "loss_nol_chain":chain,"loss_nol_chain_digest":None if chain is None else digest(chain),
        "schedule1_review":None if chain is None else {"other_schedule1_income":m("0","non461-schedule1"),
           "complete_schedule1_inventory_reviewed":True,"non461_income_excludes_all_linked_and_461_items_reviewed":True,
           "no_other_form461_line8_adjustments_reviewed":True}}

def portfolio():
    inv=inventory_fixture(link("1065"))
    vals={"2a":"500","2b":"20600","3a":"1000","3b":"1600"}
    inc=income_review(inv,vals,benefits="20000",expected_ss="3850")
    return bind(inv,inc,{"2a":"200","2b":"20000","3a":"100","3b":"400"})

def ordinary():
    chain=chain_fixture();inv=chain["linked_loss"]["linked_k1"]
    return bind(inv,income_review(inv,{"8":"-313000"}),dict.fromkeys(("2a","2b","3a","3b"),"0"),chain)

def repin(q):
    q["linked_k1_digest"]=digest(q["linked_k1"])
    inc=q["income_workpaper"];inc["trusted"]={k:digest(v) for k,v in inc["records"].items()}
    q["income_workpaper_digest"]=digest(inc)
    if q["loss_nol_chain"] is not None:q["loss_nol_chain_digest"]=digest(q["loss_nol_chain"])
    return q

def run(q=None):
    q=portfolio() if q is None else q
    return calculate(q,digest(q))

class LinkedIncomeTests(unittest.TestCase):
    def test_portfolio_interest_dividends_and_ss(self):
        r=run();self.assertTrue(r["component_reconciled"]);l=r["income_result"]["1040_line_candidates"]
        self.assertEqual({k:l[k] for k in ("2a","2b","3a","3b","6b","9","11a")},
          {"2a":"500.00","2b":"20600.00","3a":"1000.00","3b":"1600.00","6b":"3850.00","9":"26050.00","11a":"26050.00"})
        self.assertEqual(r["controls"]["1040.2b"]["linked_amount"],"600.00")
        self.assertEqual(r["mode"],"portfolio");self.assertIsNone(r["schedule1_components"])
    def test_joint_two_recipients(self):
        inv=inventory_fixture(link("1065"),link("1065","owner-b"))
        inv.update(filing_status="mfj",owner_ids=["owner-a","owner-b"])
        inc=income_review(inv,{"2a":"500","2b":"1000","3a":"1500","3b":"2000"})
        r=run(bind(inv,inc,dict.fromkeys(("2a","2b","3a","3b"),"0")))
        self.assertTrue(r["component_reconciled"]);self.assertEqual(r["linked_source_count"],2)
        self.assertEqual(r["income_result"]["1040_line_candidates"]["9"],"3000.00")
    def test_independent_portfolio_mismatch_hides_income(self):
        q=portfolio();q["non_k1_portfolio"]["2b"]["amount"]="19999.99"
        r=run(q);self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["income_result"])
        self.assertEqual(r["controls"]["1040.2b"]["difference"],"-0.01")
    def test_qualified_dividend_subset(self):
        q=portfolio();q["non_k1_portfolio"]["3a"]["amount"]="401"
        with self.assertRaises(WorkpaperError):run(q)
    def test_stale_and_wrong_identity(self):
        q=portfolio();q["income_workpaper"]["records"]["income"]["revision_id"]="changed"
        with self.assertRaises(WorkpaperError):run(q)
        with self.assertRaises(WorkpaperError):run(repin(q))
        q=portfolio();q["return_id"]="different"
        with self.assertRaises(WorkpaperError):run(q)
    def test_roster_mismatch(self):
        q=portfolio();inc=income_review(q["linked_k1"],{"2a":"500","2b":"20600","3a":"1000","3b":"1600"},benefits="20000",expected_ss="3850")
        def rename(x):
            if type(x) is dict:
                for k,v in x.items():
                    if k=="owner_id":x[k]="unrelated"
                    else:rename(v)
            elif type(x) is list:
                for v in x:rename(v)
        rename(inc["records"]);q["income_workpaper"]=inc
        with self.assertRaises(WorkpaperError):run(repin(q))
    def test_duplicate_or_circular_nonlinked_sources(self):
        for sid in ("nonlinked-2a","doc-1065-owner-a","income:2b","k-5"):
            q=portfolio();q["non_k1_portfolio"]["2b"]["source_id"]=sid
            with self.subTest(sid=sid),self.assertRaises(WorkpaperError):run(q)
    def test_issuer_and_income_evidence_must_be_distinct(self):
        for doc in ("ss1","income-control"):
            q=portfolio();q["linked_k1"]["sources"][0]["document_id"]=doc
            with self.subTest(doc=doc),self.assertRaisesRegex(WorkpaperError,"evidence overlap"):
                run(repin(q))
    def test_nonlinked_portfolio_cannot_reuse_loss_chain_source(self):
        q=ordinary();q["non_k1_portfolio"]["2b"]["source_id"]="prior-ordinary"
        with self.assertRaisesRegex(WorkpaperError,"also appears"):run(q)
    def test_unreconciled_inventory_rejected(self):
        q=portfolio();q["linked_k1"]["income_controls"]["interest"]["amount"]="599.99"
        with self.assertRaises(WorkpaperError):run(repin(q))
    def test_full_ordinary_loss_and_nol_schedule1(self):
        r=run(ordinary());self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["mode"],"ordinary_loss_nol")
        s=r["schedule1_components"];self.assertEqual(s["supplemental_income"],"-350000.00")
        self.assertEqual(s["excess_business_loss_addback"],"37000.00")
        self.assertEqual(s["schedule1_total_candidate"],"-313000.00")
        self.assertEqual(r["income_result"]["1040_line_candidates"]["11a"],"-313000.00")
    def test_schedule1_omission_or_duplicate_blocks_output(self):
        q=ordinary();q["schedule1_review"]["other_schedule1_income"]["amount"]="0.01"
        r=run(q);self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["income_result"])
        self.assertIsNone(r["schedule1_components"])
        self.assertEqual(r["controls"]["1040.8"]["difference"],"0.01")
        q=ordinary();q["schedule1_review"]["other_schedule1_income"]["source_id"]="prior-ordinary"
        with self.assertRaises(WorkpaperError):run(q)
    def test_exact_inventory_and_chain_scope(self):
        q=ordinary();q["loss_nol_chain"]["linked_loss"]["linked_k1"]=copy.deepcopy(q["linked_k1"])
        q["loss_nol_chain"]["linked_loss"]["linked_k1"]["reviewer_id"]="other-reviewer"
        with self.assertRaises(WorkpaperError):run(repin(q))
        q=ordinary();q["schedule1_review"]["complete_schedule1_inventory_reviewed"]=False
        with self.assertRaises(WorkpaperError):run(q)
    def test_agi_mismatch_even_when_schedule1_matches(self):
        q=ordinary()
        q["income_workpaper"]=income_review(q["linked_k1"],{"8":"-313000","1z":"1"})
        r=run(repin(q));self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["1040.11a"]["difference"],"-1.00")
    def test_capital_line_mismatch(self):
        q=ordinary()
        q["income_workpaper"]=income_review(q["linked_k1"],{"8":"-313000","7a":"1"})
        r=run(repin(q));self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["1040.7a"]["difference"],"-1.00")
    def test_portfolio_only_no_unmatched_chain_controls(self):
        q=portfolio();q["loss_nol_chain_digest"]="0"*64
        with self.assertRaises(WorkpaperError):run(q)
    def test_unsupported_separate_items_in_ordinary_mode(self):
        q=ordinary();src=q["linked_k1"]["sources"][0]
        src["allocation"]["schedule_k"]["11"]["amount"]="1.00"
        inventory_refresh(q["linked_k1"])
        q["linked_k1_digest"]=digest(q["linked_k1"])
        chain=q["loss_nol_chain"]
        chain["linked_loss"]["linked_k1"]=q["linked_k1"]
        chain["linked_loss"]["linked_k1_digest"]=q["linked_k1_digest"]
        with self.assertRaisesRegex(WorkpaperError,"Separately stated"):run(repin(q))
    def test_scope_no_mutation_and_filing_gates(self):
        q=portfolio();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
        for k in SCOPE:
            q=portfolio();q["scope"][k]=False
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)
