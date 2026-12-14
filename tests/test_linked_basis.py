import copy
import unittest
from taxora.individual_payroll import WorkpaperError,digest,cents,usd
from taxora.linked_basis import SCHEMA,SCOPE,calculate
from test_linked_k1 import fixture as inventory_fixture,link,refresh as refresh_inventory
from test_shareholder_basis import fixture as stock_fixture,refresh as refresh_stock,amount
from test_partnership_workpapers import basis_fixture as partner_fixture

def bind(inv,b):
    return {"schema":SCHEMA,"tax_year":2025,"client_id":b["client_id"],
            "return_id":inv["return_id"],"revision_id":inv["revision_id"],"issuer_id":b["issuer_id"],
            "scope":dict.fromkeys(SCOPE,True),"linked_k1":inv,"linked_k1_digest":digest(inv),
            "basis":b,"basis_digest":digest(b)}

def stock():
    l=link("1120S","owner-b");s=l["allocation"]
    s["unhandled_items"]=[]
    s["schedule_k"]["1"]["amount"]="-10000.00"
    s["page1_line22"]["amount"]="-10000.00"
    # Zero dividends/interest so independently specified expected basis
    # reductions are not obscured by cent apportionment of unrelated income.
    for k in ("4","5a","5b"):s["schedule_k"][k]["amount"]="0.00"
    inv=inventory_fixture(l)
    inv.update(client_id="owner-b",owner_ids=["owner-b"])
    b=stock_fixture()
    b.update(client_id="owner-b",issuer_id="issuer-scorp",return_id=inv["return_id"],revision_id=inv["revision_id"])
    for v in b["income"].values():v["amount"]="0.00"
    b["distributions"]["amount"]="0.00";b["nondeductible_expenses"]["amount"]="438.00"
    b["loan"]["principal_repayments"]["amount"]="400.00";b["loan"]["closing_principal"]["amount"]="600.00"
    b["loss_items"]=[
        {"loss_id":"ordinary","line":"35","activity_id":"business","character_id":"ordinary",
         "current":amount("4000.00","linked-ordinary"),"carryin":amount("500.00","prior-ordinary")},
        {"loss_id":"capital","line":"38","activity_id":"portfolio","character_id":"short-capital",
         "current":amount("146.00","linked-capital"),"carryin":amount("0.00","prior-capital")},
        {"loss_id":"section179","line":"41","activity_id":"business","character_id":"179",
         "current":amount("292.00","linked-179"),"carryin":amount("0.00","prior-179")}]
    return bind(inv,refresh_stock(b))

def partner():
    inv=inventory_fixture(link("1065"))
    src=inv["sources"][0]["allocation"]
    b=partner_fixture(source=src)
    b.update(client_id="owner-a",return_id=inv["return_id"],revision_id=inv["revision_id"],
             issuer_id="issuer-partner",issuer_return_id=src["return_id"],issuer_revision_id=src["revision_id"])
    return bind(inv,b)

def run(q=None):
    q=stock() if q is None else q
    return calculate(q,digest(q))

def refresh(q):
    q["linked_k1_digest"]=digest(q["linked_k1"]);q["basis_digest"]=digest(q["basis"])
    return q

class LinkedBasisTests(unittest.TestCase):
    def test_stock_basis_from_exact_issuer(self):
        r=run();self.assertTrue(r["component_reconciled"]);o=r["basis_result"]["outputs"]
        self.assertEqual(o["stock_basis_end"],"0.00")
        self.assertEqual(o["debt_basis_end"],"0.00")
        self.assertEqual(o["basis_allowed_losses"],"1042.00")
        self.assertEqual(o["basis_suspended_losses"],"3896.00")
        self.assertEqual(o["formal_note_repayment_capital_gain_candidate"],"80.00")
        self.assertEqual(r["controls"]["7203.current_loss.35"]["issuer_amount"],"4000.00")
    def test_partner_basis_bound_to_same_inventory(self):
        r=run(partner());self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["basis_result"]["outputs"]["basis_allowed_losses"],"4400.00")
        self.assertEqual(r["basis_result"]["outputs"]["basis_suspended_losses"],"10300.00")
        self.assertEqual(r["issuer_form"],"1065")
    def test_qualified_dividends_not_added_twice(self):
        q=stock();l=q["linked_k1"]["sources"][0]
        l["allocation"]["schedule_k"]["5a"]["amount"]="100.00"
        l["allocation"]["schedule_k"]["5b"]["amount"]="90.00"
        refresh_inventory(q["linked_k1"])
        q["basis"]["income"]["3e"]["amount"]="40.00";refresh_stock(q["basis"])
        r=run(refresh(q));self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["controls"]["7203.income.3e"]["issuer_amount"],"40.00")
    def test_source_mismatch_suppresses_outputs(self):
        q=stock();q["basis"]["loss_items"][0]["current"]["amount"]="3999.99";refresh_stock(q["basis"])
        r=run(refresh(q));self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["basis_result"])
        self.assertEqual(r["controls"]["7203.current_loss.35"]["difference"],"0.01")
    def test_actual_distribution_nondeductible_and_note_controls(self):
        for name,v in (("distributions","1.00"),("nondeductible_expenses","437.99")):
            q=stock();q["basis"][name]["amount"]=v;refresh_stock(q["basis"])
            with self.subTest(name=name):
                r=run(refresh(q));self.assertFalse(r["component_reconciled"])
        q=stock();q["basis"]["loan"]["principal_repayments"]["amount"]="399.99"
        q["basis"]["loan"]["closing_principal"]["amount"]="600.01";refresh_stock(q["basis"])
        self.assertFalse(run(refresh(q))["component_reconciled"])
    def test_same_issuer_revision_required_for_partnership(self):
        q=partner();q["basis"]["issuer_revision_id"]="other"
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=partner();q["basis"]["allocation"]["revision_id"]="new"
        q["basis"]["allocation_digest"]=digest(q["basis"]["allocation"])
        q["basis"]["issuer_revision_id"]="new"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_wrong_recipient_revision_and_issuer(self):
        for k in ("client_id","revision_id","issuer_id"):
            q=stock();q["basis"][k]="different"
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(refresh(q))
    def test_unhandled_items_and_statements_block_basis(self):
        q=stock();l=q["linked_k1"]["sources"][0]
        l["allocation"]["unhandled_items"]=[{"item_id":"other-item","source_id":"issuer-extra","reviewed":True}]
        refresh_inventory(q["linked_k1"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=stock();q["linked_k1"]["sources"][0]["statement_refs"]=["statement-ref"]
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_mixed_capital_signs_require_review(self):
        q=stock();l=q["linked_k1"]["sources"][0];l["allocation"]["schedule_k"]["8a"]["amount"]="10.00"
        refresh_inventory(q["linked_k1"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_ownership_change_requires_separate_basis(self):
        q=stock();l=q["linked_k1"]["sources"][0]
        l["allocation"]["ownership_periods"][1]["holdings"]["owner-b"]=41
        l["allocation"]["ownership_periods"][1]["holdings"]["owner-c"]=59
        refresh_inventory(q["linked_k1"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_unreconciled_inventory_and_basis_controls(self):
        q=stock();q["linked_k1"]["income_controls"]["interest"]["amount"]="1.00"
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=stock();q["basis"]["controls"]["prior_by_line"]["35"]["amount"]="499.99"
        r=run(refresh(q));self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["basis_result"])
    def test_scope_digest_and_filing_gates(self):
        q=stock();q["scope"][SCOPE[0]]=False
        with self.assertRaises(WorkpaperError):run(q)
        q=stock();q["basis"]["opening_stock_basis"]["amount"]="999.00"
        with self.assertRaises(WorkpaperError):run(q)
        q=stock();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
