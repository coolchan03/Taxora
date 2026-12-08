"""Recompute ordinary K-1 activity amounts through linked basis and loss limits.

Only boxes 1 and 2, one separately reviewed activity per issuer/owner/box.
Other separately stated income/deductions remain outside this workpaper.
No automatic participation, guaranteed-payment, character, or filing decision.
"""
from .individual_payroll import WorkpaperError,shape,ident,reviewed,cents,usd,digest,rows
from .linked_k1 import calculate as inventory_calculate
from .linked_basis import calculate as basis_calculate
from .loss_limitations import calculate as loss_calculate,ROOT as LOSS_ROOT,ACTIVITY,amount
from .diagnostics import DiagnosticError, make

VERSION="2025.US.K1.ordinary-activity-limit-link.1"
SCHEMA="taxora/reviewed-linked-k1-loss/1"
RESULT_SCHEMA="taxora/linked-k1-loss-workpaper/1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","scope",
      "linked_k1","linked_k1_digest","basis_reviews","activity_links","loss_review","loss_review_digest")
SCOPE=("all_linked_issuer_basis_reviews_present","one_ordinary_activity_per_linked_box_reviewed",
       "separately_stated_items_not_netted_into_activity","complete_loss_activity_inventory_reviewed",
       "distinct_prior_basis_at_risk_and_passive_claims_reviewed")
BASIS=("request","digest")
LINK=("owner_id","issuer_id","box","activity_id","source_id","reviewed")
SOURCES={"partner":"https://www.irs.gov/instructions/i1065sk1",
         "shareholder":"https://www.irs.gov/instructions/i1120ssk",
         "6198":"https://www.irs.gov/instructions/i6198",
         "8582":"https://www.irs.gov/instructions/i8582"}


class LinkedK1LossError(DiagnosticError, WorkpaperError):
    """Linked K-1 loss refusal with legacy workpaper compatibility."""


def _refused(line, message):
    raise LinkedK1LossError(make("blocker", "Schedule K-1", line, message,
                                  "Correct the reviewed linked K-1 loss input and recalculate."))

def _bound(q,h):
    if type(q) is not dict or type(h) is not str or digest(q)!=h:
        _refused("source digest", "Reviewed linked activity source digest mismatch.")

def _claims(result,box,activity_id):
    form=result["issuer_form"];detail=result["basis_result"]["outputs"]["loss_items"]
    current=prior=suspended=allowed=0
    for item in detail:
        if form=="1120S":
            if item["line"]!=dict(zip(("1","2","3"),("35","36","37")))[box]:continue
            a,b,e=cents(item["a"]),cents(item["b"]),cents(item["e"])
            d=cents(item["c"])+cents(item["d"])
            if activity_id is not None and item["activity_id"]!=activity_id:
                raise WorkpaperError("Shareholder loss activity differs from reviewed link.")
        elif form=="1065":
            if item["box"]!=box:continue
            a,b,e,d=(cents(item[k]) for k in ("current","prior","suspended","basis_reduction"))
            # Current allocation is normalized to the box by the upstream
            # partnership calculator; prior items retain their reviewed activity.
            if b and activity_id is not None and item["activity_id"]!=activity_id:
                raise WorkpaperError("Partner prior loss activity differs from reviewed link.")
        else:raise WorkpaperError("Unsupported issuer form.")
        if a+b!=d+e:raise WorkpaperError("Linked basis loss claim does not conserve.")
        current+=a;prior+=b;suspended+=e;allowed+=d
    return current,prior,suspended,allowed

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        _refused("header", "Only reviewed 2025 ordinary linked K-1 activity limitations are supported.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    source=q["linked_k1"];loss=q["loss_review"]
    _bound(source,q["linked_k1_digest"]);_bound(loss,q["loss_review_digest"])
    for request in (source,loss):
        if any(request.get(k)!=q[k] for k in ("tax_year","client_id","return_id","revision_id")):
            _refused("return identity", "Linked K-1 and loss return identity or revision mismatch.")
    if source.get("filing_status")!=loss.get("filing_status"):
        _refused("filing status", "Linked K-1 and loss filing status differs.")
    inventory=inventory_calculate(source,q["linked_k1_digest"])
    if not inventory["component_reconciled"]:_refused("issuer inventory", "Reconcile issuer inventory first.")
    entries={(e["owner_id"],e["issuer_id"]):e for e in inventory["entries"]}
    bases={};basis_receipts=[];prior_sources=set()
    for row in rows(q["basis_reviews"],1000):
        shape(row,BASIS);request=row["request"]
        _bound(request,row["digest"])
        if request.get("linked_k1_digest")!=q["linked_k1_digest"] or request.get("linked_k1")!=source:
            raise WorkpaperError("Basis receipt must bind to this exact linked K-1 inventory.")
        key=(ident(request.get("client_id")),ident(request.get("issuer_id")))
        if key not in entries or key in bases:raise WorkpaperError("Unknown or duplicate recipient basis receipt.")
        result=basis_calculate(request,row["digest"])
        if not result["component_reconciled"] or result["basis_result"] is None:
            raise WorkpaperError("Reconcile recipient basis before activity limitations.")
        if result["source_fingerprint"]!=entries[key]["source_fingerprint"]:
            raise WorkpaperError("Basis source fingerprint differs from linked K-1.")
        # Each nonzero prior basis claim is an individual reviewed amount,
        # not a reusable balance for the next limitation stage.
        for item in result["basis_result"]["outputs"]["loss_items"]:
            if result["issuer_form"]=="1120S":
                prior=cents(item["b"]);sid=item["prior_source_id"]
            else:
                prior=cents(item["prior"]);sid=item["source_id"]
            if prior:
                ident(sid)
                if sid in prior_sources:raise WorkpaperError("Duplicate prior basis claim source.")
                prior_sources.add(sid)
        bases[key]=result
        basis_receipts.append({"owner_id":key[0],"issuer_id":key[1],"issuer_form":result["issuer_form"],
                               "digest":row["digest"],"source_fingerprint":result["source_fingerprint"]})
    if set(bases)!=set(entries):raise WorkpaperError("Every linked K-1 requires exactly one reconciled basis receipt.")
    shape(loss,LOSS_ROOT)
    activities={}
    for a in rows(loss["activities"],1000):
        shape(a,ACTIVITY);reviewed(a["reviewed"]);key=ident(a["activity_id"])
        if key in activities:raise WorkpaperError("Duplicate reviewed loss activity.")
        for field in ("at_risk_carryin","passive_carryin"):
            if amount(a[field]) and a[field]["source_id"] in prior_sources:
                raise WorkpaperError("Prior basis claim source reused in a later limitation stage.")
        activities[key]=a
    links={};used=set()
    for v in rows(q["activity_links"],1000):
        shape(v,LINK);reviewed(v["reviewed"])
        owner,issuer,act=(ident(v[k]) for k in ("owner_id","issuer_id","activity_id"))
        box=v["box"];ident(v["source_id"]);key=(owner,issuer,box)
        if box not in ("1","2") or (owner,issuer) not in entries or key in links or act in used:
            raise WorkpaperError("Unique supported owner/issuer/box activity link required.")
        a=activities.get(act)
        if a is None or a["issuer_id"]!=issuer or a["reporting"]!=("schedule_e_k1_ordinary" if box=="1" else "schedule_e_k1_rental"):
            raise WorkpaperError("Linked loss activity issuer or reporting category differs.")
        links[key]=v;used.add(act)
    controls={};diags=[];reviewed_links=[]
    for key,entry in sorted(entries.items()):
        boxes={v["box"]:cents(v["amount"],signed=True) for v in entry["lines"]}
        base=bases[key]
        for box in ("1","2","3"):
            v=links.get((*key,box));activity_id=None if v is None else v["activity_id"]
            current,prior,suspended,allowed=_claims(base,box,activity_id)
            net=boxes[box]
            if current!=max(0,-net):raise WorkpaperError("Ordinary current loss claim differs from linked K-1.")
            if box=="3":
                if net or current or prior:raise WorkpaperError("Other rental activities require separate review.")
                continue
            if v is None:
                if net or prior:raise WorkpaperError("Missing ordinary linked K-1 activity.")
                continue
            before=net-prior
            if suspended>max(0,-before):
                raise WorkpaperError("Positive income and suspended prior claims require separate activity treatment.")
            after=before+suspended
            a=activities[activity_id]
            # Match independently reviewed inputs; do not replace or infer them.
            for field,n,signed in (("net_before_basis",before,True),("basis_suspended",suspended,False),
                                   ("net_after_basis_control",after,True)):
                record=a[field];actual=amount(record,signed);diff=n-actual
                c=activity_id+"."+field
                controls[c]={"calculated":usd(n),"reviewed":usd(actual),"difference":usd(diff),
                             "source_id":record["source_id"]}
                if diff:diags.append({"code":"K1.ACTIVITY_SOURCE_MISMATCH","severity":"critical",
                    "field":c,"difference":usd(diff),"message":"Reviewed loss activity differs from linked issuer and basis."})
            reviewed_links.append({"owner_id":key[0],"issuer_id":key[1],"box":box,"activity_id":activity_id,
                "source_id":v["source_id"],"source_fingerprint":entry["source_fingerprint"],
                "current_net":usd(net),"prior_basis_loss":usd(prior),"basis_suspended":usd(suspended),
                "basis_allowed_loss":usd(allowed),"net_before_basis":usd(before),"net_after_basis":usd(after)})
    for act,a in activities.items():
        if a["reporting"] in ("schedule_e_k1_ordinary","schedule_e_k1_rental"):
            if act not in used:raise WorkpaperError("Unlinked K-1 loss activity.")
        elif amount(a["basis_suspended"]):
            raise WorkpaperError("Direct activity basis suspension is outside linked K-1 scope.")
    result=None;loss_controls={}
    if not diags:
        candidate=loss_calculate(loss,q["loss_review_digest"])
        loss_controls=candidate["controls"]
        if candidate["component_reconciled"]:result=candidate
        else:diags.extend(candidate["diagnostics"])
    matched=result is not None
    diags.append({"code":"K1.ACTIVITY_REVIEW_ONLY","severity":"critical",
        "message":"Only ordinary box 1 and real-estate box 2 activity limitations; separately stated items and other return limitations remain."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id")},
            "input_digest":h,"linked_k1_digest":q["linked_k1_digest"],"loss_review_digest":q["loss_review_digest"],
            "basis_receipts":basis_receipts,"activity_links":reviewed_links,
            "controls":controls,"loss_source_controls":loss_controls,"component_reconciled":matched,"loss_result":result,
            "diagnostics":diags,"sources":dict(SOURCES),"can_finalize":False,"can_file":False,"can_efile":False}
