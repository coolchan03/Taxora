"""Independent reviewed activity controls for linked ordinary basis/loss flow."""
import copy,unittest
from taxora.individual_payroll import digest,cents,usd,WorkpaperError
from taxora.linked_k1_loss import SCHEMA,SCOPE,calculate
from taxora.diagnostics import DiagnosticError
from taxora.linked_basis import calculate as basis_calculate
from test_linked_basis import stock,partner
from test_loss_limitations import activity,with_activities,refresh as refresh_loss
from test_linked_basis import refresh as refresh_basis

def fixture(kind="stock"):
    b=stock() if kind=="stock" else partner()
    inv=b["linked_k1"];owner,issuer=b["client_id"],b["issuer_id"]
    br=basis_calculate(b,digest(b))
    assert br["component_reconciled"]
    # Use actual linked basis cents as independently copied review inputs
    # for this synthetic fixture; tests additionally check exact source values.
    detail=br["basis_result"]["outputs"]["loss_items"]
    if kind=="stock":
        items=[v for v in detail if v["line"]=="35"]
        prior=sum(cents(v["b"]) for v in items);susp=sum(cents(v["e"]) for v in items)
        before=-400000-prior
        a=activity("business","schedule_e_k1_ordinary","other_passive",0,0,0,0,capacity=500)
        a["net_before_basis"]["amount"]=usd(before);a["basis_suspended"]["amount"]=usd(susp)
        a["issuer_id"]=issuer
        acts=[a];links=[{"owner_id":owner,"issuer_id":issuer,"box":"1","activity_id":"business",
                        "source_id":"ordinary-activity-review","reviewed":True}]
    else:
        items=[v for v in detail if v["box"]=="2"]
        prior=sum(cents(v["prior"]) for v in items);susp=sum(cents(v["suspended"]) for v in items)
        a=activity("business","schedule_e_k1_ordinary","nonpassive",24000,0,0,0)
        rent=activity("rent","schedule_e_k1_rental","active_rental",0,0,0,0)
        rent["net_before_basis"]["amount"]=usd(-600000-prior);rent["basis_suspended"]["amount"]=usd(susp)
        for v in (a,rent):v["issuer_id"]=issuer
        acts=[a,rent];links=[{"owner_id":owner,"issuer_id":issuer,"box":box,"activity_id":v["activity_id"],
                             "source_id":"reviewed-"+box,"reviewed":True} for box,v in (("1",a),("2",rent))]
    loss=with_activities(*acts,magi=0)
    loss.update(client_id=inv["client_id"],return_id=inv["return_id"],revision_id=inv["revision_id"])
    refresh_loss(loss)
    return {"schema":SCHEMA,"tax_year":2025,**{k:inv[k] for k in ("client_id","return_id","revision_id")},
        "scope":dict.fromkeys(SCOPE,True),"linked_k1":inv,"linked_k1_digest":digest(inv),
        "basis_reviews":[{"request":b,"digest":digest(b)}],"activity_links":links,
        "loss_review":loss,"loss_review_digest":digest(loss)}

def refresh(q):
    q["loss_review_digest"]=digest(q["loss_review"])
    for b in q["basis_reviews"]:b["digest"]=digest(b["request"])
    q["linked_k1_digest"]=digest(q["linked_k1"])
    return q

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class LinkedActivityTests(unittest.TestCase):
    def test_top_level_refusal_has_schedule_k1_diagnostic(self):
        q=fixture();q["loss_review"]["filing_status"]="mfs"
        with self.assertRaises(DiagnosticError) as ctx:run(refresh(q))
        self.assertEqual(ctx.exception.diagnostic.form,"Schedule K-1")
    def test_stock_loss_sequence(self):
        q=fixture();r=run(q);self.assertTrue(r["component_reconciled"])
        link=r["activity_links"][0];a=r["loss_result"]["activities"]["business"]
        self.assertEqual(link["current_net"],"-4000.00")
        self.assertEqual(link["prior_basis_loss"],"500.00")
        self.assertEqual(link["net_before_basis"],"-4500.00")
        self.assertEqual(link["basis_suspended"],a["basis_suspended"])
        self.assertEqual(link["basis_allowed_loss"],usd(-cents(a["net_after_basis"],signed=True)))
        self.assertEqual(a["net_after_at_risk"],"-500.00")
        self.assertEqual(a["passive_suspended"],"500.00")
        self.assertEqual(a["net_reportable_candidate"],"0.00")
    def test_partner_ordinary_and_rental_are_distinct(self):
        r=run(fixture("partner"));self.assertTrue(r["component_reconciled"])
        self.assertEqual(len(r["activity_links"]),2)
        a=r["loss_result"]["activities"]
        self.assertEqual(a["business"]["net_reportable_candidate"],"24000.00")
        self.assertEqual(a["rent"]["net_before_basis"],"-6500.00")
        self.assertEqual(a["rent"]["net_after_basis"],a["rent"]["net_reportable_candidate"])
    def test_mismatch_blocks_results(self):
        q=fixture();q["loss_review"]["activities"][0]["basis_suspended"]["amount"]="0.00"
        refresh_loss(q["loss_review"]);r=run(refresh(q))
        self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["loss_result"])
        self.assertIn("K1.ACTIVITY_SOURCE_MISMATCH",{d["code"] for d in r["diagnostics"]})
    def test_missing_or_duplicate_link(self):
        q=fixture();q["activity_links"]=[]
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activity_links"].append(copy.deepcopy(q["activity_links"][0]))
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_issuer_activity_and_category(self):
        for k,v in (("issuer_id","other"),("reporting","schedule_e_k1_rental")):
            q=fixture();q["loss_review"]["activities"][0][k]=v
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(refresh(q))
    def test_missing_and_duplicate_basis(self):
        q=fixture();q["basis_reviews"]=[]
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["basis_reviews"].append(copy.deepcopy(q["basis_reviews"][0]))
        with self.assertRaises(WorkpaperError):run(q)
    def test_filing_status_mismatch(self):
        q=fixture();q["loss_review"]["filing_status"]="mfs"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_activity_identity_and_revision(self):
        q=fixture();q["loss_review"]["revision_id"]="other"
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=fixture();q["activity_links"][0]["activity_id"]="different"
        with self.assertRaises(WorkpaperError):run(q)
    def test_unlinked_activity_rejected(self):
        q=fixture();q["loss_review"]["activities"].append(activity("extra","schedule_e_k1_ordinary","nonpassive",5,0,0,0))
        refresh_loss(q["loss_review"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_basis_and_inventory_digest_guards(self):
        q=fixture();q["basis_reviews"][0]["digest"]="0"*64
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["linked_k1_digest"]="0"*64
        with self.assertRaises(WorkpaperError):run(q)
    def test_prior_at_risk_and_passive_claims_not_basis_claims(self):
        q=fixture();a=q["loss_review"]["activities"][0]
        a["at_risk_carryin"]["amount"]="100.00";a["passive_carryin"]["amount"]="200.00"
        refresh_loss(q["loss_review"]);r=run(refresh(q));x=r["loss_result"]["activities"]["business"]
        self.assertEqual(x["at_risk_carryin"],"100.00")
        self.assertEqual(x["passive_carryin"],"200.00")
        self.assertEqual(x["net_reportable_candidate"],"0.00")
        self.assertEqual(x["passive_suspended"],"700.00")
    def test_reused_prior_basis_source_rejected_at_later_stages(self):
        for field in ("at_risk_carryin","passive_carryin"):
            q=fixture();a=q["loss_review"]["activities"][0]
            a[field].update(amount="100.00",source_id="prior-ordinary")
            refresh_loss(q["loss_review"])
            with self.subTest(field=field),self.assertRaises(WorkpaperError):run(refresh(q))
        q=fixture("partner");a=q["loss_review"]["activities"][1]
        a["passive_carryin"].update(amount="10.00",source_id="prior-rent-source")
        refresh_loss(q["loss_review"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_independent_loss_controls_preserved_on_failure(self):
        q=fixture();q["loss_review"]["controls"]["net_before_basis"]["amount"]="-4499.99"
        r=run(refresh(q));self.assertFalse(r["component_reconciled"])
        self.assertIsNone(r["loss_result"])
        self.assertEqual(r["loss_source_controls"]["total.net_before_basis"]["difference"],"-0.01")
    def test_no_mutation_and_review_only(self):
        q=fixture();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
        q["scope"][SCOPE[0]]=False
        with self.assertRaises(WorkpaperError):run(q)
