"""Digest-bound K-1 to individual tax, credits and settlement review.

Only the portfolio-only (no unhandled recipient items) and previously
supported ordinary-loss/NOL modes are admitted. QBI, SE classification,
credit eligibility and other special taxes are independently reviewed,
not inferred here. Recompute both upstream workpapers; never post a return.
"""
from .individual_payroll import WorkpaperError,shape,ident,reviewed,cents,usd,digest, guided
from .individual_regular_tax import ALLOWED_INCOME_ROUTES
from .individual_workpapers import run as individual_run,INCOME_KEYS
from .linked_k1_income import calculate as income_calculate
from .linked_k1 import calculate as inventory_calculate
from ._corporate_nodes.tax_loss_continuity import capital_net

VERSION="2025.US.K1.individual-tax-chain.1"
SCHEMA="taxora/reviewed-linked-k1-tax/1"
RESULT_SCHEMA="taxora/linked-k1-tax-workpaper/1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","filing_status","scope",
      "linked_income","linked_income_digest","individual_tax","individual_tax_digest")
SCOPE=("same_return_revision_and_income_sources_reviewed",
       "all_nonlinked_income_and_adjustments_independently_reviewed",
       "qbi_earned_income_se_and_other_recipient_treatment_independently_reviewed",
       "other_taxes_payments_credits_and_eligibility_independently_reviewed")
ROUTES=("income-regular-tax","income-tax-settlement","child-credits-settlement")
PORTFOLIO_ONLY={"1065":frozenset(("5","6a","6b","18:A","18:B","18:C")),
                "1120S":frozenset(("4","5a","5b","16:A","16:B","16:C"))}
SOURCES={"1040":"https://www.irs.gov/instructions/i1040gi","8995":"https://www.irs.gov/instructions/i8995",
         "8812":"https://www.irs.gov/instructions/i1040s8","172":"https://www.irs.gov/instructions/i172"}

def need(ok,message):
    if not ok:raise guided("Form 1040", "Linked K-1 tax inputs",
                  message,
                  "Correct the linked K-1 tax input this message names, then recompute.")

def _bound(q,h):
    need(type(q) is dict and type(h) is str and digest(q)==h,"Reviewed linked individual tax source digest mismatch.")

def _sources(env,linked):
    route=env.get("workpaper")
    need(route in ROUTES,"Reviewed individual tax, settlement or child-credit chain required.")
    records=env.get("records")
    need(type(records) is dict,"Missing individual tax records.")
    if route=="child-credits-settlement":
        inner=records.get("tax_settlement")
        need(type(inner) is dict and inner.get("workpaper")=="income-tax-settlement",
             "Child-credit route requires a reviewed tax and settlement chain.")
        env=inner
    rec=env.get("records")
    need(type(rec) is dict,"Missing individual income/deduction chain.")
    chain=rec.get("income_chain")
    need(type(chain) is dict and chain.get("workpaper") in ALLOWED_INCOME_ROUTES,
         "Supported individual income and deduction route required.")
    inc=linked["income_workpaper"]
    cr,ct=chain.get("records"),chain.get("trusted")
    need(type(cr) is dict and type(ct) is dict and all(
         k in cr and k in ct and cr[k]==inc["records"][k] and ct[k]==inc["trusted"][k] for k in INCOME_KEYS),
         "Tax chain must use the exact linked income records and reviewed digests.")
    return route,rec,chain

def _inventory_scope(linked):
    inventory=linked["linked_k1"]
    r=inventory_calculate(inventory,linked["linked_k1_digest"])
    need(r["component_reconciled"],"Reconcile linked K-1 inventory first.")
    for e in r["entries"]:
        need(not e["statement_refs"] and not e["provenance"]["unhandled_issuer_items"],
             "Unresolved issuer statements or items require separate tax treatment.")
        if linked["loss_nol_chain"] is None:
            need(not any(x["box"] not in PORTFOLIO_ONLY[e["form"]] and
                         (x["amount"] is None or cents(x["amount"],signed=True)) for x in e["lines"]),
                 "Portfolio-only tax chain cannot omit ordinary activity or separately stated K-1 amounts.")

def calculate(q,h):
    shape(q,ROOT)
    need(q["schema"]==SCHEMA and type(q["tax_year"]) is int and q["tax_year"]==2025,
         "Only reviewed 2025 linked K-1 individual tax is supported.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    linked=q["linked_income"];env=q["individual_tax"]
    _bound(linked,q["linked_income_digest"]);_bound(env,q["individual_tax_digest"])
    need(all(linked.get(k)==q[k] for k in ("tax_year","client_id","return_id","revision_id","filing_status")),
         "Linked income and tax return identity, year, status or revision mismatch.")
    prior=income_calculate(linked,q["linked_income_digest"])
    route,rec,income_chain=_sources(env,linked)
    _inventory_scope(linked)
    diags=[];controls={};out=None
    stages={"linked_income":prior["component_reconciled"],"individual_tax":False,"cross_controls":False}
    if not stages["linked_income"]:
        diags.append({"code":"K1.TAX_INCOME_UNRECONCILED","severity":"critical",
                      "message":"Resolve linked income controls before recomputing the tax chain."})
    else:
        candidate=individual_run(env)
        underlying=candidate["tax_settlement"] if route=="child-credits-settlement" else candidate
        inc=underlying["income_chain"]["income"]
        need(all(inc[k]==q[k] for k in ("tax_year","client_id","revision_id","filing_status")),
             "Recomputed tax chain identity mismatch.")
        need(inc==prior["income_result"],"Recomputed tax income differs from the linked income result.")
        stages["individual_tax"]=True
        def compare(field,a,b):
            a=cents(a,signed=True);b=cents(b,signed=True);delta=a-b
            controls[field]={"linked_amount":usd(a),"tax_chain_amount":usd(b),"difference":usd(delta)}
            if delta:diags.append({"code":"K1.TAX_CROSS_MISMATCH","severity":"critical","field":field,
                "difference":usd(delta),"message":"Independent linked calculation and tax chain differ."})
        lines=underlying["1040_line_candidates"];r=underlying["regular_tax"]
        for k in ("2a","2b","3a","3b","7a","8","11a"):
            compare("1040."+k,prior["income_result"]["1040_line_candidates"][k],lines[k])
        if prior["mode"]=="ordinary_loss_nol":
            n=linked["loss_nol_chain"]["nol_review"];nr=prior["loss_nol_result"]["form172_result"]
            compare("172.standard_or_itemized",n["formation"]["standard_or_itemized"]["amount"],lines["12e"])
            compare("172.no_schedule1a","0",lines["13b"])
            compare("172.taxable_after_prior_nol",nr["outputs"]["taxable_after_prior_nol_unfloored"],usd(cents(lines["11a"],True)-cents(lines["12e"])))
            cap=capital_net(2025,n["capital"])["outputs"];taxcap=rec["tax"]["capital"]
            compare("ScheduleD.1040_7a",cap["form1040_line7a_candidate"],r["capital"]["form1040_7a"])
            compare("ScheduleD.net_capital_gain",cap["qbi_net_capital_gain"],r["capital"]["net_capital_gain"])
            if taxcap["mode"]=="schedule_d":
                for k,nm in (("7","short"),("15","long"),("16","net")):
                    compare("ScheduleD."+k,cap["schedule_d_line"+k],taxcap["schedule_d_"+k])
            elif taxcap["mode"]=="none":
                for k in ("7","15","16"):compare("ScheduleD."+k,cap["schedule_d_line"+k],"0")
            else:
                # This NOL workpaper does not contain distribution-source
                # evidence to distinguish positive LT gains from distributions.
                raise guided("Schedule D", "Capital activity",
                    "NOL-linked tax requires reviewed Schedule D or zero capital activity.",
                    "Supply a reviewed Schedule D, or use this route only with zero capital activity.")
        stages["cross_controls"]=not diags
        if stages["cross_controls"]:out=candidate
    matched=all(stages.values())
    diags.append({"code":"K1.TAX_REVIEW_ONLY","severity":"critical",
                  "message":"Scoped linked review only. Other tax treatments, approval, posting, forms and filing remain separate."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
        **{k:q[k] for k in ("client_id","return_id","revision_id","filing_status")},
        "input_digest":h,"linked_income_digest":q["linked_income_digest"],"individual_tax_digest":q["individual_tax_digest"],
        "route":route,"stage_reconciliation":stages,"component_reconciled":matched,"controls":controls,
        "linked_income_result":prior,"individual_tax_result":out,
        "1040_line_candidates":dict(out["1040_line_candidates"]) if matched else None,
        "diagnostics":diags,"sources":dict(SOURCES),"can_finalize":False,"can_file":False,"can_efile":False}
