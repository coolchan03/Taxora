"""Review-only 2025 Form 461, linked to the ordinary loss-limitations engine.

Scope: calendar-year resident individual 1040/1040-SR, nonfarm, complete
reviewed business inventory, ordinary net activities and capital-net controls.
No trust, nonresident, farming carryback allocation, automatic classification,
Form 172 calculation, or tax posting. All amounts are exact integer cents.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .loss_limitations import calculate as loss_calculate

VERSION="2025.US.461.linked-nonfarm.1"
SCHEMA="taxora/reviewed-excess-business-loss/1"
RESULT_SCHEMA="taxora/excess-business-loss-workpaper/1"
SOURCES={"form":"https://www.irs.gov/pub/irs-prior/f461--2025.pdf",
         "instructions":"https://www.irs.gov/instructions/i461",
         "threshold":"https://www.irs.gov/irb/2024-45_IRB",
         "carryover":"https://www.irs.gov/instructions/i172"}
SCOPE=("resident_calendar_individual_reviewed","nonfarm_only_reviewed",
       "all_spouses_business_items_reviewed","complete_source_inventory_reviewed",
       "prior_limitations_applied_first","trade_business_classification_reviewed_at_entity_level",
       "no_employee_income_or_employee_expenses_included","no_section172_or199a_deductions_included",
       "capital_net_income_and_reported_line7a_reviewed","no_special_capital_or_other_adjustments")
ROOT=("schema","tax_year","client_id","return_id","revision_id","filing_status","scope",
      "loss_workpaper","loss_digest","activity_classifications","capital","additional_items",
      "line_controls","nonbusiness_gain_control","nonbusiness_loss_control")
AMOUNT=("amount","source_id","reviewed")
CLASSIFICATION=("activity_id","trade_or_business","source_id","reviewed")
CAPITAL=("overall_net_capital_gain_loss","business_net_capital_gain_loss")
ADDITIONAL=("item_id","source_id","kind","amount","trade_or_business","reviewed")
PART_I=("2","3","4","5","6","8")
KIND_LINES={"ordinary_form4797":"4","supplemental_other":"5",
            "other_business_income":"8","other_business_deduction":"8"}
ACTIVITY_LINES={"schedule_c":"2","schedule_e_rental":"5","schedule_e_k1_ordinary":"5",
                "schedule_e_k1_rental":"5"}
STATUSES=("single","mfj","mfs","hoh","qss")
THRESHOLD=31300000
FILING_LINE_TRIGGER=15650000

def _amount(v,signed=False):
    shape(v,AMOUNT);reviewed(v["reviewed"]);ident(v["source_id"])
    return cents(v["amount"],signed=signed)

def _ctrl(controls,diags,key,actual,record,signed=False):
    expected=_amount(record,signed);delta=actual-expected
    controls[key]={"calculated":usd(actual),"reviewed":usd(expected),"difference":usd(delta),"source_id":record["source_id"]}
    if delta:
        diags.append({"code":"461.SOURCE_MISMATCH","severity":"critical","field":key,
                      "difference":usd(delta),"message":"Resolve the independent return-source control."})

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Form 461", "Schema and tax year",
            "Only the reviewed 2025 nonfarm individual Form 461 scope is supported.",
            "Use the Form 461 request schema with tax_year 2025 for a nonfarm individual.")
    if type(h) is not str or digest(q)!=h:raise guided("Form 461", "Source digest",
                                              "Reviewed Form 461 source digest mismatch.",
                                              "Recompute the digest from the reviewed request, or restore the request that matches the trusted digest.")
    for key in ("client_id","return_id","revision_id"):ident(q[key])
    status=q["filing_status"]
    if type(status) is not str or status not in STATUSES:raise guided("Form 461", "Filing status",
                                                             "Reviewed filing status required.",
                                                             "Enter a supported reviewed filing status in filing_status.")
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    source=q["loss_workpaper"]
    if type(source) is not dict or any(source.get(k)!=q[k] for k in ("client_id","return_id","revision_id","tax_year","filing_status")):
        raise guided("Form 461", "Loss workpaper identity",
            "Loss workpaper identity, year, revision or filing status mismatch.",
            "Rebuild the loss workpaper with this request's client, return, revision, tax year and filing status.")
    prior=loss_calculate(source,q["loss_digest"])
    if not prior["component_reconciled"] or prior["summary"] is None:
        raise guided("Form 461", "Loss workpaper link",
            "Recompute and reconcile prior loss limitations before Form 461.",
            "Recompute the loss limitation workpaper until it reconciles, then rerun Form 461.")
    classes={}
    for c in rows(q["activity_classifications"]):
        shape(c,CLASSIFICATION);reviewed(c["reviewed"])
        key=ident(c["activity_id"]);ident(c["source_id"])
        if key in classes or type(c["trade_or_business"]) is not bool:
            raise guided("Form 461", "Activity classification",
                "Unique reviewed business classification required.",
                "Give each activity_id one classification with trade_or_business set to true or false.")
        classes[key]=c
    if set(classes)!=set(prior["activities"]):
        raise guided("Form 461", "Activity classification",
            "All and only linked activities require explicit business classification.",
            "Classify every linked activity and no others.")
    lines=dict.fromkeys(PART_I,0)
    exclusions_gain=exclusions_loss=0
    evidence=[];used_sources=set()
    def add(key,line,n,business,source_id,origin):
        nonlocal exclusions_gain,exclusions_loss
        lines[line]+=n
        if not business:
            exclusions_gain+=max(0,n);exclusions_loss+=max(0,-n)
        evidence.append({"item_id":key,"line":line,"amount":usd(n),"trade_or_business":business,
                         "source_id":source_id,"origin":origin})
    for key,a in sorted(prior["activities"].items()):
        line=ACTIVITY_LINES.get(a["reporting"])
        if line is None:raise guided("Form 461", "Lines 2 to 8",
                            "Farming and unsupported reporting require separate treatment.",
                            "Remove the farm or unsupported activity; this workpaper does not compute it.")
        c=classes[key]
        for source_id in a["source_ids"].values():used_sources.add(source_id)
        add(key,line,cents(a["net_reportable_candidate"],signed=True),c["trade_or_business"],c["source_id"],"linked_activity")
    seen=set()
    for item in rows(q["additional_items"],10000):
        shape(item,ADDITIONAL);reviewed(item["reviewed"])
        key,source_id=ident(item["item_id"]),ident(item["source_id"])
        kind=item["kind"];business=item["trade_or_business"]
        if key in seen or key in classes or source_id in used_sources:
            raise guided("Form 461", "Additional items",
                "Duplicate reviewed amount or linked source.",
                "Give each additional item a unique id and a source_id not already linked.")
        if type(kind) is not str or kind not in KIND_LINES or type(business) is not bool:
            raise guided("Form 461", "Additional items",
                "Unsupported additional source or missing business classification.",
                "Use a supported item kind and set trade_or_business to true or false.")
        line=KIND_LINES[kind];n=cents(item["amount"],signed=True)
        if not n or (line=="8" and not business) or (kind=="other_business_income" and n<0) or (kind=="other_business_deduction" and n>0):
            raise guided("Form 461", "Line 8",
                "Other business income/deductions need correct sign and reviewed classification.",
                "Check the amount's sign: income positive, deductions negative; line 8 items must be business items.")
        seen.add(key);used_sources.add(source_id)
        add(key,line,n,business,source_id,"additional_reviewed_item")
    shape(q["capital"],CAPITAL)
    overall=_amount(q["capital"]["overall_net_capital_gain_loss"],True)
    business_cap=_amount(q["capital"]["business_net_capital_gain_loss"],True)
    # Ordinary reviewed capital netting only. Capital losses never increase
    # EBL; business capital gains cannot exceed overall capital gain net income.
    reported=max(overall,-150000 if status=="mfs" else -300000)
    included_cap=max(0,min(overall,business_cap))
    lines["3"]=reported
    exclusions_gain+=max(0,reported)-included_cap
    exclusions_loss+=max(0,-reported)
    evidence.append({"item_id":"capital-net","line":"3","amount":usd(reported),
                     "included_business_gain":usd(included_cap),"overall_net":usd(overall),
                     "business_net":usd(business_cap),"overall_source_id":q["capital"]["overall_net_capital_gain_loss"]["source_id"],
                     "business_source_id":q["capital"]["business_net_capital_gain_loss"]["source_id"],"origin":"capital_net_controls"})
    shape(q["line_controls"],PART_I)
    controls={};diags=[]
    for line in PART_I:_ctrl(controls,diags,"461."+line,lines[line],q["line_controls"][line],True)
    _ctrl(controls,diags,"461.10",exclusions_gain,q["nonbusiness_gain_control"])
    _ctrl(controls,diags,"461.11",exclusions_loss,q["nonbusiness_loss_control"])
    matched=not diags;output=None;line_candidates=None
    if matched:
        l={"1":None,**lines,"7":None,"9":sum(lines.values()),"10":exclusions_gain,"11":exclusions_loss}
        l["12"]=l["10"]-l["11"];l["13"]=-l["12"];l["14"]=l["9"]+l["13"]
        l["15"]=THRESHOLD*(2 if status=="mfj" else 1);l["16"]=l["14"]+l["15"]
        excess=max(0,-l["16"])
        triggers=[]
        if excess:triggers.append("aggregate_business_loss_exceeds_threshold")
        triggers.extend("part_i_line_"+n+"_loss_exceeds_156500" for n in PART_I if lines[n]<-FILING_LINE_TRIGGER)
        line_candidates={k:None if n is None else usd(n) for k,n in l.items()}
        output={"net_business_income_loss_before_461":usd(l["14"]),
                "threshold":usd(l["15"]),"excess_business_loss":usd(excess),
                "net_business_income_loss_after_461":usd(l["14"]+excess),
                "schedule1_line8p_candidate":usd(excess),
                "nol_carryover_candidate":{"origin_tax_year":2025,"first_carryover_tax_year":2026,
                    "amount":usd(excess),"current_year_deduction_authorized":False,
                    "form172_calculation_required":True},
                "form461_required_candidate":bool(triggers),"filing_triggers":triggers,
                "capital_gain_included":usd(included_cap),
                "prior_stage_suspensions":{k:prior["summary"][k] for k in ("basis_suspended","at_risk_suspended","passive_suspended")}}
    diags.extend([{"code":"461.NOL_REVIEW_REQUIRED","severity":"critical",
                   "message":"Review subsequent-year NOL calculations and other deductions; no Form 172 computation or carryover posting."},
                  {"code":"461.REVIEW_ONLY","severity":"critical",
                   "message":"Reviewed nonfarm Form 461 component; no automatic return posting, print or filing."}])
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id","filing_status")},
            "input_digest":h,"linked_loss_digest":q["loss_digest"],"component_reconciled":matched,
            "controls":controls,"source_evidence":evidence,"line_candidates":line_candidates,
            "outputs":output,"diagnostics":diags,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}

