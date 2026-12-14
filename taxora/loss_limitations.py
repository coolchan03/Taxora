"""Reviewed ordinary 2025 loss limitation sequence: basis, section 465, section 469.

Inputs are preparer-reviewed activity-level amounts, not automatic K-1 imports.
Single net ordinary reporting category per activity; no portfolio, PTP,
dispositions, recapture, former passive activities, credits, mixed character,
or automatic participation, financing, grouping or MAGI determinations.
"""
from fractions import Fraction
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .scorp_allocation import _allocate

VERSION="2025.US.ordinary-loss-limitations.1"
SCHEMA="taxora/reviewed-ordinary-loss-limitations/1"
RESULT_SCHEMA="taxora/ordinary-loss-limitations-workpaper/1"
SOURCES={"6198":"https://www.irs.gov/instructions/i6198",
         "8582":"https://www.irs.gov/instructions/i8582",
         "925":"https://www.irs.gov/publications/p925"}
ROOT=("schema","tax_year","client_id","return_id","revision_id","scope","filing_status",
      "mfs_lived_apart_all_year","passive_magi","activities","controls")
SCOPE=("individual_calendar_year_reviewed","complete_activity_inventory_reviewed",
       "one_ordinary_reporting_category_per_activity","basis_first_reviewed",
       "same_activity_grouping_for_at_risk_and_passive_reviewed",
       "distinct_basis_at_risk_passive_carryins_reviewed",
       "no_dispositions_former_passive_ptp_recharacterization_or_portfolio",
       "no_recapture_special_financing_or_detailed_at_risk_computation_needed",
       "no_crd_credits_special_allowance_interactions_or_other_exceptions",
       "participation_and_magi_independently_reviewed")
AMOUNT=("amount","source_id","reviewed")
ACTIVITY=("activity_id","issuer_id","reporting","passive_class","prior_active_participation",
          "classification_source_id","reviewed","net_before_basis","basis_suspended",
          "net_after_basis_control","at_risk_carryin","passive_carryin","at_risk")
RISK=("method","source_id","reviewed","opening_adjusted_basis","increases","decreases","capacity_control")
CONTROLS=("net_before_basis","basis_suspended","net_after_basis","at_risk_carryin","passive_carryin")
REPORTING=("schedule_c","schedule_f","schedule_e_rental","schedule_e_k1_ordinary","schedule_e_k1_rental")
RENTAL=("schedule_e_rental","schedule_e_k1_rental")
CLASSES=("active_rental","other_passive","nonpassive")
STATUSES=("single","mfj","mfs","hoh","qss")

def amount(v,signed=False):
    shape(v,AMOUNT);reviewed(v["reviewed"]);ident(v["source_id"])
    return cents(v["amount"],signed=signed)

def _ctrl(controls,diags,key,actual,v,signed=False):
    target=amount(v,signed);diff=actual-target
    controls[key]={"calculated":usd(actual),"reviewed":usd(target),"difference":usd(diff),"source_id":v["source_id"]}
    if diff:diags.append({"code":"LOSS.SOURCE_MISMATCH","severity":"critical","field":key,
        "difference":usd(diff),"message":"Independent reviewed source amounts do not reconcile."})

def _share(total,weights):
    capacity=sum(weights.values())
    if not 0<=total<=capacity:raise WorkpaperError("Loss allocation exceeds claims.")
    if total==capacity:return dict(weights)
    if not total:return dict.fromkeys(weights,0)
    return _allocate(total,{k:Fraction(v,capacity) for k,v in weights.items() if v}) | {
        k:0 for k,v in weights.items() if not v}

def _money(d):return {k:usd(v) if v is not None else None for k,v in d.items()}

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise WorkpaperError("Only reviewed 2025 individual loss limitations are supported.")
    if type(h) is not str or digest(q)!=h:raise WorkpaperError("Reviewed loss limitation digest mismatch.")
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    status=q["filing_status"];apart=q["mfs_lived_apart_all_year"]
    if type(status) is not str or status not in STATUSES or type(apart) is not bool or (status!="mfs" and apart):
        raise WorkpaperError("Explicit consistent filing status and MFS living arrangement required.")
    magi=max(0,amount(q["passive_magi"],True))
    controls={};diags=[];data={};claims=set()
    totals=dict.fromkeys(CONTROLS,0)
    for a in rows(q["activities"],1000):
        shape(a,ACTIVITY);reviewed(a["reviewed"])
        key=ident(a["activity_id"]);issuer=ident(a["issuer_id"]);ident(a["classification_source_id"])
        if key in data:raise WorkpaperError("Duplicate reviewed activity.")
        report,cls=a["reporting"],a["passive_class"]
        if type(report) is not str or report not in REPORTING or type(cls) is not str or cls not in CLASSES:
            raise WorkpaperError("Unsupported activity reporting or passive classification.")
        if cls=="active_rental" and report not in RENTAL:raise WorkpaperError("Only rental real estate can qualify for this special allowance.")
        active_prior=a["prior_active_participation"]
        if type(active_prior) is not bool or (active_prior and cls!="active_rental"):
            raise WorkpaperError("Explicit consistent prior participation required.")
        # Source IDs identify individual reviewed amounts, not an entire document.
        for field in ("net_before_basis","basis_suspended","at_risk_carryin","passive_carryin"):
            v=a[field];n=amount(v,field=="net_before_basis")
            if n:
                if v["source_id"] in claims:raise WorkpaperError("Duplicate nonzero claim source across loss stages.")
                claims.add(v["source_id"])
        before=amount(a["net_before_basis"],True);bs=amount(a["basis_suspended"])
        ar=amount(a["at_risk_carryin"]);pal=amount(a["passive_carryin"])
        if bs>max(0,-before):raise WorkpaperError("Basis suspension exceeds the reviewed net loss.")
        if cls=="nonpassive" and pal:raise WorkpaperError("Former passive activity requires separate treatment.")
        if cls=="active_rental" and pal and not active_prior and not (status=="mfs" and not apart):
            raise WorkpaperError("Prior passive losses with different active-participation status require split treatment.")
        effective_cls="other_passive" if cls=="active_rental" and status=="mfs" and not apart else cls
        after=before+bs
        _ctrl(controls,diags,key+".net_after_basis",after,a["net_after_basis_control"],True)
        for field,n in (("net_before_basis",before),("basis_suspended",bs),("net_after_basis",after),
                        ("at_risk_carryin",ar),("passive_carryin",pal)):totals[field]+=n
        risk=a["at_risk"];shape(risk,RISK);reviewed(risk["reviewed"]);ident(risk["source_id"])
        method=risk["method"];net=after-ar;form=None
        if method=="not_required":
            if ar or any(risk[k] is not None for k in RISK[3:]):
                raise WorkpaperError("At-risk bypass cannot contain at-risk carryins or computation amounts.")
            risk_suspended=0;eligible=net
        elif method=="simplified":
            opening=amount(risk["opening_adjusted_basis"]);inc=amount(risk["increases"]);dec=amount(risk["decreases"])
            capacity=opening+inc-dec
            _ctrl(controls,diags,key+".6198.10a",capacity,risk["capacity_control"],True)
            if capacity<0:raise WorkpaperError("Negative amount at risk requires recapture and separate review.")
            admitted=min(max(0,-net),capacity);risk_suspended=max(0,-net)-admitted
            eligible=net+risk_suspended
            form=_money({"5":net,"6":opening,"7":inc,"8":opening+inc,"9":dec,
                         "10a":capacity,"10b":capacity,"20":capacity if net<0 else None,
                         "21":-admitted if net<0 else None})
        else:raise WorkpaperError("Reviewed simplified calculation or explicit not-required method only.")
        data[key]={"issuer_id":issuer,"reporting":report,"class":effective_cls,
                   "reviewed_class":cls,"classification_source_id":a["classification_source_id"],
                   "before":before,"basis_suspended":bs,"after":after,"at_risk_carryin":ar,
                   "at_risk_suspended":risk_suspended,"at_risk_net":eligible,"passive_carryin":pal,
                   "form6198":form,"at_risk_source_id":risk["source_id"],
                   "source_ids":{k:a[k]["source_id"] for k in ("net_before_basis","basis_suspended",
                        "net_after_basis_control","at_risk_carryin","passive_carryin")}}
    if not data:raise WorkpaperError("At least one reviewed activity required.")
    shape(q["controls"],CONTROLS)
    for k,n in totals.items():_ctrl(controls,diags,"total."+k,n,q["controls"][k],k in ("net_before_basis","net_after_basis"))
    matched=not diags
    output={};passive=None;summary=None
    if matched:
        groups={"1":dict.fromkeys("abc",0),"2":dict.fromkeys("abc",0)}
        overall_losses={};rental_losses={}
        iv={};v={}
        for key,a in sorted(data.items()):
            cls=a["class"];n=a["at_risk_net"];prior=a["passive_carryin"]
            if cls=="nonpassive":continue
            g="1" if cls=="active_rental" else "2"
            cols={"a":max(0,n),"b":min(0,n),"c":-prior,"d":max(0,n-prior),"e":min(0,n-prior)}
            for k in "abc":groups[g][k]+=cols[k]
            (iv if g=="1" else v)[key]=_money(cols)
            if cols["e"]:
                overall_losses[key]=-cols["e"]
                if g=="1":rental_losses[key]=-cols["e"]
        lines={}
        for g,cols in groups.items():
            lines.update({g+k:n for k,n in cols.items()});lines[g+"d"]=sum(cols.values())
        lines["3"]=lines["1d"]+lines["2d"]
        net_loss=max(0,-lines["3"]);eligible_rent=max(0,-lines["1d"])
        cap=1250000 if status=="mfs" else 2500000
        threshold=7500000 if status=="mfs" else 15000000
        phaseout=min(cap,max(0,threshold-magi)//2) if not (status=="mfs" and not apart) else 0
        special=min(net_loss,eligible_rent,phaseout)
        use_part_ii=bool(net_loss and eligible_rent and not (status=="mfs" and not apart))
        lines.update({"4":min(net_loss,eligible_rent) if use_part_ii else None,
                      "5":threshold if use_part_ii else None,"6":magi if use_part_ii else None,
                      "7":max(0,threshold-magi) if use_part_ii and magi<threshold else None,
                      "8":phaseout if use_part_ii and magi<threshold else None,"9":special,
                      "10":lines["1a"]+lines["2a"] if net_loss else None,
                      "11":lines["1a"]+lines["2a"]+special if net_loss else None})
        sa=_share(special,rental_losses)
        residual={k:n-sa.get(k,0) for k,n in overall_losses.items()}
        suspended=_share(net_loss-special,residual)
        for key,a in sorted(data.items()):
            n=a["at_risk_net"];prior=a["passive_carryin"]
            carry=suspended.get(key,0)
            loss_claim=max(0,-n)+prior
            reportable=n-prior+carry
            if not 0<=carry<=loss_claim:raise WorkpaperError("Passive carryout conservation failed.")
            if a["before"]-a["at_risk_carryin"]-prior+a["basis_suspended"]+a["at_risk_suspended"]+carry!=reportable:
                raise WorkpaperError("Loss-stage conservation failed.")
            output[key]={k:a[k] for k in ("issuer_id","reporting","class","reviewed_class",
                "classification_source_id","source_ids","at_risk_source_id","form6198")}
            output[key].update(_money({"net_before_basis":a["before"],"basis_suspended":a["basis_suspended"],
                "net_after_basis":a["after"],"at_risk_carryin":a["at_risk_carryin"],
                "at_risk_suspended":a["at_risk_suspended"],"net_after_at_risk":n,
                "passive_carryin":prior,"passive_suspended":carry,
                "loss_allowed_after_passive":loss_claim-carry,"net_reportable_candidate":reportable,
                "special_allowance_allocated":sa.get(key,0)}))
        passive={"line_candidates":_money(lines),"part_iv":iv,"part_v":v,
                 "part_vi":{k:_money({"overall_loss":n,"special_allowance":sa[k],"remaining":n-sa[k]}) for k,n in rental_losses.items()} if special else {},
                 "part_vii":{k:_money({"remaining_loss":n,"suspended":suspended[k]}) for k,n in residual.items()} if net_loss>special else {},
                 "part_viii":{k:_money({"claimed":max(0,-data[k]["at_risk_net"])+data[k]["passive_carryin"],
                              "suspended":n,"allowed":max(0,-data[k]["at_risk_net"])+data[k]["passive_carryin"]-n})
                              for k,n in suspended.items() if n},
                 "passive_activity_present":bool(iv or v)}
        summary={k:usd(sum(cents(a[k],signed=True) for a in output.values())) for k in (
            "basis_suspended","at_risk_suspended","passive_suspended","net_reportable_candidate")}
        summary.update(_money({"passive_net_loss_before_special":net_loss,"special_rental_allowance":special,
                              "passive_losses_allowed":sum(max(0,-a["at_risk_net"])+a["passive_carryin"]-suspended.get(k,0)
                                                           for k,a in data.items() if a["class"]!="nonpassive")}))
    diags.extend([{"code":"LOSS.FURTHER_LIMITATIONS","severity":"critical",
                  "message":"Review excess business loss and other item-specific limitations before any return posting."},
                  {"code":"LOSS.REVIEW_ONLY","severity":"critical",
                  "message":"Reviewed ordinary activities only; no final forms, automatic K-1 admission, or filing."}])
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id")},
            "input_digest":h,"component_reconciled":matched,"controls":controls,
            "activities":output,"form8582":passive,"summary":summary,"diagnostics":diags,
            "sources":dict(SOURCES),"rounding_policy":"Exact conserved internal cents; half-cent special allowance rounded down; government rounding not implemented.",
            "can_finalize":False,"can_file":False,"can_efile":False}

