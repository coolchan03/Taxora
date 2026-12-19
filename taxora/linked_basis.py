"""Bind reviewed recipient basis to recomputed 2025 issuer K-1 source inventory.

No automatic basis history, tax treatment, persistence or posting. The
S-corporation bridge requires a fixed, uniform stock holding throughout
the year and supported income/deduction classifications. Partnership
outside basis is recomputed by the existing linked-basis workpaper.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .linked_k1 import calculate as inventory_calculate
from .shareholder_basis import calculate as stock_calculate, INCOME, LOSS, SCHEMA as STOCK_SCHEMA
from .partnership_workpapers import basis as partner_calculate, BASIS_SCHEMA as PARTNER_SCHEMA

VERSION="2025.US.K1.recipient-basis-link.1"
SCHEMA="taxora/reviewed-linked-k1-basis/1"
RESULT_SCHEMA="taxora/linked-k1-basis-workpaper/1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","issuer_id","scope",
      "linked_k1","linked_k1_digest","basis","basis_digest")
SCOPE=("recipient_identity_and_issuer_revision_reviewed",
       "complete_basis_affecting_source_inventory_reviewed",
       "prior_basis_and_carryins_independently_reviewed",
       "single_uniform_stock_or_ordinary_partnership_scope_reviewed")
AMOUNT=("amount","source_id","reviewed")
SOURCES={"shareholder":"https://www.irs.gov/instructions/i1120ssk",
         "7203":"https://www.irs.gov/instructions/i7203",
         "partner":"https://www.irs.gov/instructions/i1065sk1"}

def _amount(record):
    shape(record,AMOUNT);reviewed(record["reviewed"]);ident(record["source_id"])
    return cents(record["amount"])

def _bound(record,expected):
    if type(record) is not dict or type(expected) is not str or digest(record)!=expected:
        raise WorkpaperError("Reviewed linked basis source digest mismatch.")

def _stock_controls(request,source,entry):
    boxes={v["box"]:cents(v["amount"],signed=True) for v in entry["lines"]}
    expected={"1","2","3","4","5a","5b","6","7","8a","9","11",
              "16:A","16:B","16:C","16:D","16:E"}
    if not expected <= set(boxes):
        raise WorkpaperError("Unsupported or incomplete shareholder basis source boxes.")
    # The reviewed allocation now carries the other Schedule K-1 boxes too (8b, 8c, 10,
    # 12a-12e, 13a-13g, 15a-15f, 16F, 17a, 17b). They are outside this stock-basis bridge;
    # a zero amount is accepted, a nonzero one is refused rather than silently ignored.
    extra=sorted(k for k,v in boxes.items() if k not in expected and v)
    if extra:
        raise WorkpaperError("Unsupported shareholder basis source box with a nonzero amount: " + ", ".join(extra) + ".")
    # Mixed capital signs require character-specific handling outside the
    # recovered single-normalized-net-category workpaper.
    if boxes["7"]*boxes["8a"]<0:
        raise WorkpaperError("Mixed short- and long-term capital signs require separate basis review.")
    owner=request["client_id"]
    holdings=[period["holdings"].get(owner,0) for period in source["ownership_periods"]]
    if not holdings or min(holdings)<=0 or len(set(holdings))!=1:
        raise WorkpaperError("Shareholder basis bridge requires unchanged positive shares all year.")
    inc=dict.fromkeys(INCOME,0);loss=dict.fromkeys(LOSS,0)
    for amount,i,l in ((boxes["1"],"3a","35"),(boxes["2"],"3b","36"),(boxes["3"],"3c","37"),
                       (boxes["7"]+boxes["8a"],"3g","38"),(boxes["9"],"3h","39")):
        inc[i]=max(0,amount);loss[l]=max(0,-amount)
    inc.update({"3d":boxes["4"],"3e":boxes["5a"],"3f":boxes["6"],
                "3k":boxes["16:A"]+boxes["16:B"]})
    # These printed increase lines are not derivable from the K-1 boxes
    # currently normalized here; the recipient workpaper carries reviewed
    # evidence and the source comparison remains explicit.
    inc.update({"3j":0,"3l":0,"3m":0})
    loss["41"]=boxes["11"]
    # Qualified dividends are informational subsets, not extra income.
    controls={};diags=[]
    def compare(key,n,record,source_boxes):
        value=_amount(record);delta=n-value
        controls[key]={"issuer_amount":usd(n),"reviewed_basis_amount":usd(value),
                       "difference":usd(delta),"reviewed_source_id":record["source_id"],
                       "issuer_boxes":list(source_boxes)}
        if delta:diags.append({"code":"K1.BASIS_SOURCE_MISMATCH","severity":"critical",
            "field":key,"difference":usd(delta),"message":"Reconcile recipient basis input to the linked K-1."})
    shape(request["income"],INCOME)
    shape(request["controls"]["current_by_line"],LOSS)
    income_boxes={"3a":("1",),"3b":("2",),"3c":("3",),"3d":("4",),"3e":("5a",),
                  "3f":("6",),"3g":("7","8a"),"3h":("9",),"3i":(),
                  "3j":(),"3k":("16:A","16:B"),"3l":(),"3m":()}
    loss_boxes={"35":("1",),"36":("2",),"37":("3",),"38":("7","8a"),"39":("9",),"41":("11",)}
    for line,n in inc.items():
        compare("7203.income."+line,n,request["income"][line],income_boxes[line])
    for line,n in loss.items():
        compare("7203.current_loss."+line,n,request["controls"]["current_by_line"][line],loss_boxes.get(line,()))
    compare("7203.distributions",boxes["16:D"],request["distributions"],("16:D",))
    compare("7203.nondeductibles",boxes["16:C"],request["nondeductible_expenses"],("16:C",))
    if request["loan"] is None:
        compare("7203.loan_repayments",boxes["16:E"],request["controls"]["principal_repayments"],("16:E",))
        if boxes["16:E"]:raise WorkpaperError("Linked loan repayment requires a reviewed formal note.")
    else:
        compare("7203.loan_repayments",boxes["16:E"],request["loan"]["principal_repayments"],("16:E",))
    return controls,diags

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise WorkpaperError("Only reviewed 2025 linked K-1 basis is supported.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id","issuer_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    source=q["linked_k1"];request=q["basis"]
    _bound(source,q["linked_k1_digest"]);_bound(request,q["basis_digest"])
    if any(request.get(k)!=q[k] for k in ("client_id","return_id","revision_id","issuer_id","tax_year")):
        raise WorkpaperError("Recipient basis identity, issuer, year or revision mismatch.")
    if any(source.get(k)!=q[k] for k in ("return_id","revision_id","tax_year")):
        raise WorkpaperError("Linked K-1 return identity or revision mismatch.")
    inventory=inventory_calculate(source,q["linked_k1_digest"])
    if not inventory["component_reconciled"]:
        raise WorkpaperError("Reconcile linked K-1 inventory before basis calculation.")
    matches=[e for e in inventory["entries"] if (e["issuer_id"],e["owner_id"])==(q["issuer_id"],q["client_id"])]
    if len(matches)!=1:
        raise WorkpaperError("Exactly one linked K-1 for this issuer and recipient required.")
    entry=matches[0];provenance=entry["provenance"];form=entry["form"]
    if entry["statement_refs"] or provenance["unhandled_issuer_items"]:
        raise WorkpaperError("Unresolved issuer items or statements require separate basis treatment.")
    links=[v for v in source["sources"] if v["allocation_digest"]==provenance["allocation_digest"]
           and v["owner_id"]==q["client_id"] and v["form"]==form]
    if len(links)!=1:raise WorkpaperError("Linked allocation source is ambiguous.")
    issuer=links[0]["allocation"]
    controls={};diags=[];result=None
    if form=="1120S":
        if request.get("schema")!=STOCK_SCHEMA:
            raise WorkpaperError("S-corporation source requires Form 7203 basis workpaper.")
        # Validate the full standalone basis request before source comparison.
        candidate=stock_calculate(request,q["basis_digest"])
        controls,diags=_stock_controls(request,issuer,entry)
    elif form=="1065":
        if request.get("schema")!=PARTNER_SCHEMA:
            raise WorkpaperError("Partnership source requires outside-basis workpaper.")
        if (request.get("allocation_digest")!=provenance["allocation_digest"] or
            request.get("allocation")!=issuer or
            request.get("issuer_return_id")!=entry["issuer_return_id"] or
            request.get("issuer_revision_id")!=provenance["issuer_revision_id"]):
            raise WorkpaperError("Outside basis allocation differs from linked issuer revision.")
        candidate=partner_calculate(request,q["basis_digest"])
    else:raise WorkpaperError("Unsupported linked issuer.")
    if not candidate["component_reconciled"]:
        diags.append({"code":"K1.BASIS_WORKPAPER_MISMATCH","severity":"critical",
            "message":"Resolve independent basis workpaper controls before using these results."})
    matched=not diags
    if matched:result=candidate
    diags.append({"code":"K1.BASIS_LATER_LIMITS","severity":"critical",
        "message":"Basis calculation only. At-risk, passive and other recipient limitations remain; no posting or filing."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id","issuer_id")},
            "input_digest":h,"linked_k1_digest":q["linked_k1_digest"],"basis_digest":q["basis_digest"],
            "issuer_form":form,"issuer_return_id":entry["issuer_return_id"],
            "issuer_revision_id":provenance["issuer_revision_id"],"issuer_allocation_digest":provenance["allocation_digest"],
            "source_fingerprint":entry["source_fingerprint"],"controls":controls,
            "basis_source_controls":candidate["controls"],"component_reconciled":matched,
            "basis_result":result,"diagnostics":diags,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}
