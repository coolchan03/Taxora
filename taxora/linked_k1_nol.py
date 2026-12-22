"""Review-only end-to-end 2025 linked K-1 ordinary loss, Form 461 and Form 172.

Recompute each workpaper from its reviewed source and require exact request
and digest continuity. The independently reviewed individual capital,
nonbusiness and AGI inputs remain required; this is not a complete Form 1040.
"""
from .individual_payroll import WorkpaperError,shape,ident,reviewed,digest, guided
from .linked_k1_loss import calculate as linked_calculate
from .excess_business_loss import calculate as ebl_calculate
from .individual_nol import calculate as nol_calculate

VERSION="2025.US.K1.individual-loss-nol-chain.1"
SCHEMA="taxora/reviewed-linked-k1-nol-chain/1"
RESULT_SCHEMA="taxora/linked-k1-nol-chain-workpaper/1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","scope",
      "linked_loss","linked_loss_digest","nol_review","nol_review_digest")
SCOPE=("complete_reviewed_linked_ordinary_activity_inventory",
       "all_separately_stated_k1_items_independently_reviewed",
       "individual_capital_nonbusiness_and_agi_controls_independently_reviewed",
       "basis_at_risk_passive_excess_business_and_nol_carryforwards_distinct")
SOURCES={"partner":"https://www.irs.gov/instructions/i1065sk1",
         "shareholder":"https://www.irs.gov/instructions/i1120ssk",
         "461":"https://www.irs.gov/instructions/i461",
         "172":"https://www.irs.gov/instructions/i172"}

def _bound(q,h):
    if type(q) is not dict or type(h) is not str or digest(q)!=h:
        raise guided("Form 172", "Source digest",
            "Reviewed linked loss/NOL source digest mismatch.",
            "Recompute the digest from the reviewed source, or restore the source that matches it.")

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Form 172", "Schema and tax year",
            "Only reviewed 2025 ordinary linked K-1 loss/NOL continuity is supported.",
            "Use the linked loss and NOL request schema with tax_year 2025.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    linked=q["linked_loss"];nol=q["nol_review"]
    _bound(linked,q["linked_loss_digest"]);_bound(nol,q["nol_review_digest"])
    for request in (linked,nol):
        if any(request.get(k)!=q[k] for k in ("tax_year","client_id","return_id","revision_id")):
            raise guided("Form 172", "Return identity",
                "Linked loss and NOL return identity or revision mismatch.",
                "Rebuild the loss and NOL records with this year, client, return and revision.")
    ebl=nol.get("form461")
    if type(ebl) is not dict:raise guided("Form 461", "Request",
                                 "Reviewed Form 461 request is required.",
                                 "Include the reviewed Form 461 request in the NOL record.")
    _bound(ebl,nol.get("form461_digest"))
    loss=linked.get("loss_review");inventory=linked.get("linked_k1")
    if type(loss) is not dict or type(inventory) is not dict:
        raise guided("Form 172", "Linked requests",
            "Reviewed linked inventory and activity requests are required.",
            "Include both the loss_review and linked_k1 requests in the linked loss record.")
    _bound(loss,linked.get("loss_review_digest"))
    if ebl.get("loss_workpaper")!=loss or ebl.get("loss_digest")!=linked.get("loss_review_digest"):
        raise guided("Form 461", "Loss workpaper",
            "Form 461 must use the exact linked activity workpaper and digest.",
            "Build Form 461 from the same activity workpaper and digest as the linked loss record.")
    status=nol.get("filing_status")
    if any(r.get("filing_status")!=status for r in (inventory,loss,ebl)):
        raise guided("Form 172", "Filing status",
            "Linked inventory, activities, Form 461 and Form 172 filing status differs.",
            "Use one filing status in the K-1, activity, Form 461 and Form 172 records.")
    prior=linked_calculate(linked,q["linked_loss_digest"])
    ebl_result=nol_result=None;diags=[];summary=None
    stages={"linked_activity":prior["component_reconciled"],"form461":False,"form172":False}
    if not prior["component_reconciled"]:
        diags.append({"code":"K1.NOL_ACTIVITY_REVIEW","severity":"critical",
                     "message":"Resolve linked issuer, basis and activity differences before Form 461."})
    else:
        ebl_result=ebl_calculate(ebl,nol["form461_digest"])
        stages["form461"]=ebl_result["component_reconciled"]
        if not stages["form461"]:
            diags.append({"code":"K1.NOL_461_REVIEW","severity":"critical",
                         "message":"Resolve independent Form 461 controls before Form 172."})
        else:
            expected={k:prior["loss_result"]["summary"][k] for k in
                      ("basis_suspended","at_risk_suspended","passive_suspended")}
            eo=ebl_result["outputs"]
            if eo["prior_stage_suspensions"]!=expected:
                raise guided("Form 461", "Suspensions",
                    "Form 461 prior-stage suspensions differ from linked loss calculation.",
                    "Rebuild Form 461 from the current linked loss calculation.")
            nol_result=nol_calculate(nol,q["nol_review_digest"])
            stages["form172"]=nol_result["component_reconciled"]
            if not stages["form172"]:
                diags.append({"code":"K1.NOL_172_REVIEW","severity":"critical",
                              "message":"Resolve independent NOL formation and carryover controls."})
            else:
                no=nol_result["outputs"]
                if no["excess_business_loss_carryover"]!=eo["excess_business_loss"] or no["schedule1_line8p_candidate"]!=eo["schedule1_line8p_candidate"]:
                    raise guided("Form 172", "Excess business loss",
                        "Form 172 and Form 461 excess business loss carryover differs.",
                        "Rebuild Form 172 from the current Form 461 result.")
                summary={**expected,
                         "activity_net_reportable_candidate":prior["loss_result"]["summary"]["net_reportable_candidate"],
                         "excess_business_loss":eo["excess_business_loss"],
                         "ordinary_new_nol":no["ordinary_new_nol"],
                         "total_carryout_candidate":no["total_carryout_candidate"]}
    diags.append({"code":"K1.NOL_CHAIN_REVIEW_ONLY","severity":"critical",
                  "message":"Ordinary linked loss/NOL workpaper only; separate return classification, review, posting and filing remain required."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id")},
            "input_digest":h,"linked_loss_digest":q["linked_loss_digest"],
            "form461_digest":nol["form461_digest"],"nol_review_digest":q["nol_review_digest"],
            "stage_reconciliation":stages,"component_reconciled":all(stages.values()),"summary":summary,
            "linked_loss_result":prior,"form461_result":ebl_result,"form172_result":nol_result,
            "diagnostics":diags,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}
