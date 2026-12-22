"""Recompute ordinary K-1 activity amounts through linked basis and loss limits.

Only boxes 1 and 2, one separately reviewed activity per issuer/owner/box.
Other separately stated income/deductions remain outside this workpaper.
No automatic participation, guaranteed-payment, character, or filing decision.
"""
from .individual_payroll import WorkpaperError,shape,ident,reviewed,cents,usd,digest,rows, guided
from .linked_k1 import calculate as inventory_calculate
from .linked_basis import calculate as basis_calculate
from .loss_limitations import calculate as loss_calculate,ROOT as LOSS_ROOT,ACTIVITY,amount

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

def _bound(q,h):
    if type(q) is not dict or type(h) is not str or digest(q)!=h:
        raise guided("Linked Schedule K-1 losses", "Source digest",
            "Reviewed linked activity source digest mismatch.",
            "Recompute the digest from the reviewed source, or restore the source that matches it.")

def _claims(result,box,activity_id):
    form=result["issuer_form"];detail=result["basis_result"]["outputs"]["loss_items"]
    current=prior=suspended=allowed=0
    for item in detail:
        if form=="1120S":
            if item["line"]!=dict(zip(("1","2","3"),("35","36","37")))[box]:continue
            a,b,e=cents(item["a"]),cents(item["b"]),cents(item["e"])
            d=cents(item["c"])+cents(item["d"])
            if activity_id is not None and item["activity_id"]!=activity_id:
                raise guided("Form 7203", "Activity link",
                    "Shareholder loss activity differs from reviewed link.",
                    "Link the activity_id used on the shareholder's loss item.")
        elif form=="1065":
            if item["box"]!=box:continue
            a,b,e,d=(cents(item[k]) for k in ("current","prior","suspended","basis_reduction"))
            # Current allocation is normalized to the box by the upstream
            # partnership calculator; prior items retain their reviewed activity.
            if b and activity_id is not None and item["activity_id"]!=activity_id:
                raise guided("Outside basis", "Activity link",
                    "Partner prior loss activity differs from reviewed link.",
                    "Link the activity_id used on the partner's prior loss item.")
        else:raise guided("Linked Schedule K-1 losses", "Issuer form",
                 "Unsupported issuer form.",
                 "Link a Form 1065 or 1120-S issuer.")
        if a+b!=d+e:raise guided("Linked Schedule K-1 losses", "Basis loss claim",
                        "Linked basis loss claim does not conserve.",
                        "Recompute basis so allowed plus suspended loss equals current plus prior loss.")
        current+=a;prior+=b;suspended+=e;allowed+=d
    return current,prior,suspended,allowed

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Linked Schedule K-1 losses", "Schema and tax year",
            "Only reviewed 2025 ordinary linked K-1 activity limitations are supported.",
            "Use the linked activity request schema with tax_year 2025.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    source=q["linked_k1"];loss=q["loss_review"]
    _bound(source,q["linked_k1_digest"]);_bound(loss,q["loss_review_digest"])
    for request in (source,loss):
        if any(request.get(k)!=q[k] for k in ("tax_year","client_id","return_id","revision_id")):
            raise guided("Linked Schedule K-1 losses", "Return identity",
                "Linked K-1 and loss return identity or revision mismatch.",
                "Rebuild the K-1 and loss records with this request's year, client, return and revision.")
    if source.get("filing_status")!=loss.get("filing_status"):
        raise guided("Linked Schedule K-1 losses", "Filing status",
            "Linked K-1 and loss filing status differs.",
            "Use the same filing status in the linked K-1 and loss records.")
    inventory=inventory_calculate(source,q["linked_k1_digest"])
    if not inventory["component_reconciled"]:raise guided("Linked Schedule K-1 losses", "K-1 inventory",
                                                 "Reconcile issuer inventory first.",
                                                 "Reconcile the issuer inventory, then rerun.")
    entries={(e["owner_id"],e["issuer_id"]):e for e in inventory["entries"]}
    bases={};basis_receipts=[];prior_sources=set()
    for row in rows(q["basis_reviews"],1000):
        shape(row,BASIS);request=row["request"]
        _bound(request,row["digest"])
        if request.get("linked_k1_digest")!=q["linked_k1_digest"] or request.get("linked_k1")!=source:
            raise guided("Linked Schedule K-1 losses", "Basis receipts",
                "Basis receipt must bind to this exact linked K-1 inventory.",
                "Rebuild the basis record from this exact linked K-1 record and digest.")
        key=(ident(request.get("client_id")),ident(request.get("issuer_id")))
        if key not in entries or key in bases:raise guided("Linked Schedule K-1 losses", "Basis receipts",
                                                  "Unknown or duplicate recipient basis receipt.",
                                                  "Supply one basis record per linked recipient and issuer.")
        result=basis_calculate(request,row["digest"])
        if not result["component_reconciled"] or result["basis_result"] is None:
            raise guided("Linked Schedule K-1 losses", "Basis receipts",
                "Reconcile recipient basis before activity limitations.",
                "Reconcile the recipient basis workpaper before activity limitations.")
        if result["source_fingerprint"]!=entries[key]["source_fingerprint"]:
            raise guided("Linked Schedule K-1 losses", "Basis receipts",
                "Basis source fingerprint differs from linked K-1.",
                "Recompute basis from the current linked K-1 so the fingerprints match.")
        # Each nonzero prior basis claim is an individual reviewed amount,
        # not a reusable balance for the next limitation stage.
        for item in result["basis_result"]["outputs"]["loss_items"]:
            if result["issuer_form"]=="1120S":
                prior=cents(item["b"]);sid=item["prior_source_id"]
            else:
                prior=cents(item["prior"]);sid=item["source_id"]
            if prior:
                ident(sid)
                if sid in prior_sources:raise guided("Linked Schedule K-1 losses", "Prior basis claims",
                                            "Duplicate prior basis claim source.",
                                            "Use each prior claim source_id only once.")
                prior_sources.add(sid)
        bases[key]=result
        basis_receipts.append({"owner_id":key[0],"issuer_id":key[1],"issuer_form":result["issuer_form"],
                               "digest":row["digest"],"source_fingerprint":result["source_fingerprint"]})
    if set(bases)!=set(entries):raise guided("Linked Schedule K-1 losses", "Basis receipts",
                                    "Every linked K-1 requires exactly one reconciled basis receipt.",
                                    "Add a reconciled basis record for every linked K-1.")
    shape(loss,LOSS_ROOT)
    activities={}
    for a in rows(loss["activities"],1000):
        shape(a,ACTIVITY);reviewed(a["reviewed"]);key=ident(a["activity_id"])
        if key in activities:raise guided("Linked Schedule K-1 losses", "Loss activities",
                                 "Duplicate reviewed loss activity.",
                                 "List each activity_id once.")
        for field in ("at_risk_carryin","passive_carryin"):
            if amount(a[field]) and a[field]["source_id"] in prior_sources:
                raise guided("Linked Schedule K-1 losses", "Carryins",
                    "Prior basis claim source reused in a later limitation stage.",
                    "Use a different source for the at-risk or passive carryin than the prior basis claim.")
        activities[key]=a
    links={};used=set()
    for v in rows(q["activity_links"],1000):
        shape(v,LINK);reviewed(v["reviewed"])
        owner,issuer,act=(ident(v[k]) for k in ("owner_id","issuer_id","activity_id"))
        box=v["box"];ident(v["source_id"]);key=(owner,issuer,box)
        if box not in ("1","2") or (owner,issuer) not in entries or key in links or act in used:
            raise guided("Linked Schedule K-1 losses", "Activity links",
                "Unique supported owner/issuer/box activity link required.",
                "Link each owner, issuer, box 1 or 2 and activity only once.")
        a=activities.get(act)
        if a is None or a["issuer_id"]!=issuer or a["reporting"]!=("schedule_e_k1_ordinary" if box=="1" else "schedule_e_k1_rental"):
            raise guided("Linked Schedule K-1 losses", "Activity links",
                "Linked loss activity issuer or reporting category differs.",
                "Link an activity with the same issuer and the reporting category matching the box.")
        links[key]=v;used.add(act)
    controls={};diags=[];reviewed_links=[]
    for key,entry in sorted(entries.items()):
        boxes={v["box"]:cents(v["amount"],signed=True) for v in entry["lines"]}
        base=bases[key]
        for box in ("1","2","3"):
            v=links.get((*key,box));activity_id=None if v is None else v["activity_id"]
            current,prior,suspended,allowed=_claims(base,box,activity_id)
            net=boxes[box]
            if current!=max(0,-net):raise guided("Linked Schedule K-1 losses", "Boxes 1 and 2",
                                        "Ordinary current loss claim differs from linked K-1.",
                                        "Make the basis current loss equal the K-1 loss in this box.")
            if box=="3":
                if net or current or prior:raise guided("Linked Schedule K-1 losses", "Box 3",
                                               "Other rental activities require separate review.",
                                               "Review other rental activity amounts outside this bridge.")
                continue
            if v is None:
                if net or prior:raise guided("Linked Schedule K-1 losses", "Activity links",
                                    "Missing ordinary linked K-1 activity.",
                                    "Add the activity link for this K-1 ordinary or rental amount.")
                continue
            before=net-prior
            if suspended>max(0,-before):
                raise guided("Linked Schedule K-1 losses", "Suspended losses",
                    "Positive income and suspended prior claims require separate activity treatment.",
                    "Treat positive income with suspended prior claims as separate activities outside this bridge.")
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
            if act not in used:raise guided("Linked Schedule K-1 losses", "Loss activities",
                                   "Unlinked K-1 loss activity.",
                                   "Add a K-1 link for this activity, or remove it.")
        elif amount(a["basis_suspended"]):
            raise guided("Linked Schedule K-1 losses", "Basis suspended",
                "Direct activity basis suspension is outside linked K-1 scope.",
                "Remove basis_suspended from the direct activity; only linked K-1 activities carry it here.")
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
