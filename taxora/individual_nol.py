"""Reviewed 2025 individual NOL continuity using the recovered tax-loss nodes.

Recompute current Form 461 and Schedule D sources; use reviewed prior
vintages only. Ordinary resident individual, nonfarm, same-base absorption
and unchanged taxpayer identity. No posting, carryback, or special tax rules.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from ._corporate_nodes.common import InputError, Unsupported
from ._corporate_nodes.tax_loss_continuity import (
    capital_net, nol_prior, form172_part1, individual_nol_carryout,
)
from ._corporate_nodes.exchange import canonical_digest
from .excess_business_loss import calculate as ebl_calculate

VERSION="2025.US.172.linked-individual.1"
SCHEMA="taxora/reviewed-individual-nol/1"
RESULT_SCHEMA="taxora/individual-nol-workpaper/1"
SOURCES={"form":"https://www.irs.gov/pub/irs-pdf/f172.pdf",
         "instructions":"https://www.irs.gov/instructions/i172",
         "ebl":"https://www.irs.gov/instructions/i461"}
ROOT=("schema","tax_year","client_id","return_id","revision_id","filing_status","scope",
      "form461","form461_digest","capital","capital_digest","prior_vintages","prior_vintages_digest",
      "current_vintages","current_vintages_digest","formation","formation_digest","controls")
SCOPE=("resident_individual_nonfarm","unchanged_filing_status_and_ownership",
       "complete_prior_carryback_and_vintage_history","same_base_absorption_reviewed",
       "no_special_deductions_or_agi_refiguring","no_1202_schedule1a_or_special_capital",
       "complete_business_nonbusiness_classification","agi_includes_461_and_prior_nol_once")
FORM_FIELDS=("agi","standard_or_itemized","nonbusiness_capital_losses","nonbusiness_capital_gains",
             "nonbusiness_deductions","nonbusiness_income","business_capital_losses","business_capital_gains")
CAP_FIELDS=("short_current","long_current","short_carryin","long_carryin","source_document_id","source_revision_id","scope_reviewed","client_id","filing_status")
CONTROLS=("schedule_d_net","form1040_line7a","schedule1_line8a","schedule1_line8p",
          "taxable_before_nol","agi_after_nol_and_461")
AMOUNT=("amount","source_id","reviewed")
STATUSES=("single","mfj","mfs","hoh","qss")

def _amount(v,signed=False):
    shape(v,AMOUNT);reviewed(v["reviewed"]);ident(v["source_id"])
    return cents(v["amount"],signed=signed)

def _bound(v,h):
    if type(h) is not str or digest(v)!=h:raise guided("Form 172", "Source digest",
                                              "Reviewed source digest mismatch.",
                                              "Recompute the digest from the reviewed source, or restore the source that matches the trusted digest.")

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Form 172", "Schema and tax year",
            "Only reviewed 2025 individual NOL continuity is supported.",
            "Use the NOL continuity request schema with tax_year 2025.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    status=q["filing_status"]
    if type(status) is not str or status not in STATUSES:raise guided("Form 172", "Filing status",
                                                             "Reviewed filing status required.",
                                                             "Enter a supported reviewed filing status in filing_status.")
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    e=q["form461"]
    if type(e) is not dict or any(e.get(k)!=q[k] for k in ("client_id","return_id","revision_id","tax_year","filing_status")):
        raise guided("Form 172", "Form 461 identity",
            "Form 461 identity, year, status or revision mismatch.",
            "Rebuild the Form 461 record with the same client, return, revision, tax year and filing status as this request.")
    ebl=ebl_calculate(e,q["form461_digest"])
    if not ebl["component_reconciled"] or ebl["outputs"] is None:
        raise guided("Form 172", "Form 461 link",
            "Reconcile linked Form 461 before NOL continuity.",
            "Resolve the Form 461 reconciliation until it has outputs, then rerun NOL continuity.")
    capital=q["capital"];_bound(capital,q["capital_digest"]);shape(capital,CAP_FIELDS)
    if capital["client_id"]!=q["client_id"] or capital["filing_status"]!=status or capital["source_revision_id"]!=q["revision_id"]:
        raise guided("Form 172", "Schedule D identity",
            "Schedule D identity or revision mismatch.",
            "Rebuild the capital record with this request's client, filing status and revision.")
    prior=q["prior_vintages"];current=q["current_vintages"]
    _bound(prior,q["prior_vintages_digest"]);_bound(current,q["current_vintages_digest"])
    if type(current) is not dict or current.get("client_id")!=q["client_id"] or current.get("source_revision_id")!=q["revision_id"] or current.get("taxpayer_kind")!="individual":
        raise guided("Form 172", "Current NOL vintages",
            "NOL vintage source belongs to another taxpayer or revision.",
            "Rebuild the current vintages with this client_id, this revision and taxpayer_kind individual.")
    # Prior-year data can have a different revision; the recovered node
    # verifies opening-year identity, complete balances and source IDs.
    f=q["formation"];_bound(f,q["formation_digest"]);shape(f,FORM_FIELDS)
    fields={k:usd(_amount(f[k],k=="agi")) for k in FORM_FIELDS}
    try:
        cap=capital_net(2025,capital)
        use=nol_prior(2025,current,prior,canonical_digest(prior))
    except (InputError,Unsupported) as exc:raise guided("Form 172", "NOL and capital sources",
                                               str(exc),
                                               "Correct the capital or prior and current NOL vintage item this message names.") from None
    c=cap["outputs"];u=use["outputs"]
    sched=cents(c["schedule_d_line16"],signed=True)
    line7a=cents(c["form1040_line7a_candidate"],signed=True)
    deduction=cents(u["total_nol_deduction"])
    addback=cents(ebl["outputs"]["schedule1_line8p_candidate"])
    # Gross classified capital inputs must agree with Schedule D and
    # with the business-only capital subset used in Form 461.
    business_net=cents(fields["business_capital_gains"])-cents(fields["business_capital_losses"])
    if cents(e["capital"]["overall_net_capital_gain_loss"]["amount"],signed=True)!=sched or cents(e["capital"]["business_net_capital_gain_loss"]["amount"],signed=True)!=business_net:
        raise guided("Form 172", "Capital classification",
            "Form 461 and Form 172 capital classifications differ.",
            "Make the Form 461 capital amounts agree with the Schedule D business and nonbusiness capital classifications.")
    if cents(ebl["line_candidates"]["3"],signed=True)!=line7a:
        raise guided("Form 172", "Form 461 line 3",
            "Form 461 and Schedule D reportable capital amounts differ.",
            "Make Form 461 line 3 agree with the Schedule D line 7a reportable capital amount.")
    agi=cents(fields["agi"],signed=True);std=cents(fields["standard_or_itemized"])
    taxable_before=agi-std+deduction
    expected={"schedule_d_net":sched,"form1040_line7a":line7a,"schedule1_line8a":-deduction,
              "schedule1_line8p":addback,"taxable_before_nol":taxable_before,"agi_after_nol_and_461":agi}
    controls={};diags=[]
    shape(q["controls"],CONTROLS)
    for k,n in expected.items():
        record=q["controls"][k];target=_amount(record,True);delta=n-target
        controls[k]={"calculated":usd(n),"reviewed":usd(target),"difference":usd(delta),"source_id":record["source_id"]}
        if delta:diags.append({"code":"172.SOURCE_MISMATCH","severity":"critical","field":k,
            "difference":usd(delta),"message":"Resolve independent source control before carryover."})
    base=cents(current["taxable_before_nol"],signed=True)
    if base!=taxable_before:
        diags.append({"code":"172.BASE_MISMATCH","severity":"critical","field":"taxable_before_nol",
            "difference":usd(taxable_before-base),"message":"AGI and prior-vintage deduction base differ."})
    matched=not diags;result=None;lines=None
    if matched:
        inputs={**fields,"client_id":q["client_id"],"filing_status":status,
                "schedule_d_net":usd(sched),"prior_nol_deduction":usd(deduction),
                "schedule1_ebl_addback":usd(addback),"source_revision_id":q["revision_id"],"scope_reviewed":True}
        try:
            formed=form172_part1(2025,inputs)
            use_digest=canonical_digest(use)
            formed["trace"]["review_bindings"]={"prior_nol_digest":use_digest,
                "form461_digest":q["form461_digest"],"capital_digest":q["capital_digest"]}
            carry=individual_nol_carryout(2025,use,use_digest,formed,canonical_digest(formed))
        except (InputError,Unsupported) as exc:raise guided("Form 172", "Carryout",
                                                   str(exc),
                                                   "Correct the current-year loss item this message names, then rerun.") from None
        o=formed["outputs"];lines=o["form172_part1_lines"]
        ordinary=cents(o["ordinary_new_nol"]);new=cents(o["total_current_origin_nol_candidate"])
        if new!=ordinary+addback:raise guided("Form 172", "Carryout conservation",
                                     "Current NOL and EBL carryout do not conserve.",
                                     "Check the current loss and excess business loss addback sources so the new NOL equals their total.")
        result={"ordinary_new_nol":usd(ordinary),"excess_business_loss_carryover":usd(addback),
                "current_origin_nol_candidate":usd(new),"prior_nol_deduction":usd(deduction),
                "schedule1_line8a_candidate":usd(-deduction),"schedule1_line8p_candidate":usd(addback),
                "total_carryout_candidate":carry["outputs"]["total_nol_carryout_candidate"],
                "next_year_candidate":carry["outputs"]["next_year_candidate"],
                "used_by_vintage":u["used_by_vintage"],"prior_remaining_vintages":u["remaining_vintages"],
                "carryover_worksheet":{"1":usd(-ordinary),"2":"0.00","3":usd(-addback),"4":usd(-new)},
                "first_carryover_year":2026,"taxable_after_prior_nol_unfloored":u["taxable_after_nol_unfloored"]}
    diags.append({"code":"172.REVIEW_ONLY","severity":"critical","message":"Carryout is a proposal; no filing, carryback, automatic posting or approval."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id","filing_status")},
            "input_digest":h,"component_reconciled":matched,"controls":controls,
            "source_digests":{k:q[k] for k in ("form461_digest","capital_digest","prior_vintages_digest","current_vintages_digest","formation_digest")},
            "line_candidates":lines,"outputs":result,"diagnostics":diags,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}

