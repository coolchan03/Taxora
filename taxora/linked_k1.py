"""2025 reviewed issuer K-1 source inventory, not recipient tax posting."""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .scorp_allocation import calculate as scorp
from .partnership_workpapers import allocate as partnership
from ._k1_links import Key, Source, Destination, LinkError, approve, transfer, check_current
from .diagnostics import DiagnosticError, make

SCHEMA="taxora/reviewed-linked-k1/1"
RESULT_SCHEMA="taxora/linked-k1-workpaper/1"
VERSION="2025.US.K1.issuer-source-review.1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","destination_sequence",
      "filing_status","owner_ids","reviewer_id","scope","sources","income_controls")
SCOPE=("calendar_individual_return_reviewed","opaque_identity_mapping_reviewed",
       "complete_linked_issuer_inventory_reviewed","no_external_manual_duplicates_reviewed",
       "current_issuer_revisions_independently_reviewed","source_statement_inventory_reviewed")
LINK=("form","allocation","allocation_digest","owner_id","document_id","issuer_sequence",
      "statement_refs","reviewed")
AMOUNT=("amount","source_id","reviewed")
INCOME_KEYS=("interest","ordinary_dividends","qualified_dividends","tax_exempt_interest")
BOX_MAP={"1065":dict(zip(INCOME_KEYS,("5","6a","6b","18A"))),
         "1120S":dict(zip(INCOME_KEYS,("4","5a","5b","16a")))}
SOURCES={"partner":"https://www.irs.gov/instructions/i1065sk1",
         "shareholder":"https://www.irs.gov/instructions/i1120ssk"}


class LinkedK1Error(DiagnosticError, WorkpaperError):
    """Linked K-1 inventory refusal with legacy workpaper compatibility."""


def _refused(line, message, fix="Correct the reviewed linked K-1 source and recalculate."):
    raise LinkedK1Error(make("blocker", "Schedule K-1", line, message, fix))

def _box(form,key):
    if form=="1065" and key in ("13A","13B","13H","18A","18B","18C","19A","19D"):
        return key[:-1]+":"+key[-1]
    if form=="1120S" and key.startswith("16"):
        return "16:"+key[-1].upper()
    return key

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        _refused("header", "Only reviewed 2025 individual K-1 linking is supported.")
    if type(h) is not str or digest(q)!=h:_refused("header", "Reviewed linked K-1 digest mismatch.")
    for k in ("client_id","return_id","revision_id","reviewer_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    status=q["filing_status"]
    if status not in ("single","mfj","mfs","hoh","qss"):_refused("filing status", "Unsupported filing status.")
    owners=tuple(rows(q["owner_ids"],2))
    if len(owners)!=(2 if status=="mfj" else 1) or q["client_id"]!=owners[0]:
        _refused("owner IDs", "Explicit primary taxpayer and applicable spouse IDs required.")
    try:
        dest=Destination(q["return_id"],owners,2025,q["destination_sequence"])
    except LinkError as exc:_refused("destination", str(exc))
    used_keys=set();used_documents=set();issuer_versions={};source_list=[];provenance={}
    totals=dict.fromkeys(INCOME_KEYS,0)
    for link in rows(q["sources"],1000):
        shape(link,LINK);reviewed(link["reviewed"])
        form=link["form"];request=link["allocation"];source_digest=link["allocation_digest"]
        if type(form) is not str or form not in BOX_MAP or type(request) is not dict:
            _refused("issuer form", "Unsupported issuer form or missing reviewed allocation.")
        if type(source_digest) is not str or digest(request)!=source_digest:
            _refused("allocation", "Issuer allocation digest mismatch.")
        result=(partnership if form=="1065" else scorp)(request,source_digest)
        if not result["component_reconciled"]:
            _refused("allocation", "Issuer allocation must reconcile before linking.")
        owner=ident(link["owner_id"]);doc=ident(link["document_id"]);issuer=result["client_id"]
        if owner not in owners or owner not in result["owners"]:
            _refused("owner ID", "Wrong reviewed recipient for issuer allocation.")
        try:
            key=Key(issuer,owner,form,2025)
            if key in used_keys or doc in used_documents:_refused("source inventory", "Duplicate linked K-1 source.")
            identity=(form,result["return_id"],result["revision_id"],link["issuer_sequence"],source_digest)
            if issuer in issuer_versions and issuer_versions[issuer]!=identity:
                _refused("source inventory", "Mixed issuer form, revision, or allocation digest.")
            issuer_versions[issuer]=identity
            record=result["owners"][owner];boxes=record["box_candidates"]
            evidence={k:"k1-"+digest([source_digest,owner,k]) for k in boxes}
            fields=tuple((_box(form,k),cents(v,signed=True),evidence[k]) for k,v in sorted(boxes.items()))
            refs=tuple(rows(link["statement_refs"],1000))
            source=Source(key,result["return_id"],doc,link["issuer_sequence"],fields,refs)
            approval=approve(dest,source,q["reviewer_id"])
            dest=transfer(dest,source,approval,current_source_fingerprint=source.fingerprint)
        except LinkError as exc:_refused("source inventory", str(exc))
        used_keys.add(key);used_documents.add(doc);source_list.append(source)
        for k,box in BOX_MAP[form].items():totals[k]+=cents(boxes[box])
        provenance[key]={"issuer_revision_id":result["revision_id"],"allocation_digest":source_digest,
                         "allocation_fraction":record["allocation_fraction"],
                         "schedule_k_source_ids":{_box(form,k):request["schedule_k"][k]["source_id"] for k in boxes},
                         "evidence_ids":{_box(form,k):v for k,v in evidence.items()},
                         "actual_payment_evidence":record.get("actual_payment_evidence",record.get("payment_evidence",[])),
                         "unhandled_issuer_items":result["unhandled_items"],
                         "liability_shares":record.get("liability_shares"),
                         "cash_contributions":record.get("cash_contributions")}
    if not source_list:_refused("sources", "Explicit linked K-1 sources required.")
    try:
        if check_current(dest,tuple(source_list)):_refused("source roster", "Current source roster did not reconcile.")
    except LinkError as exc:_refused("source roster", str(exc))
    shape(q["income_controls"],INCOME_KEYS)
    controls={};diags=[]
    for k,n in totals.items():
        v=q["income_controls"][k];shape(v,AMOUNT);reviewed(v["reviewed"]);ident(v["source_id"])
        target=cents(v["amount"]);delta=n-target
        controls[k]={"calculated":usd(n),"reviewed":usd(target),"difference":usd(delta),"source_id":v["source_id"]}
        if delta:diags.append({"code":"K1.SOURCE_MISMATCH","severity":"critical","field":k,
            "difference":usd(delta),"message":"Independent recipient source totals differ."})
    matched=not diags;entries=[]
    for e in sorted(dest.entries,key=lambda e:e.source.key.serial()):
        s=e.source
        entries.append({"issuer_id":s.key.issuer,"owner_id":s.key.owner,"form":s.key.form,"tax_year":s.key.year,
             "issuer_return_id":s.return_id,"document_id":s.document_id,"issuer_sequence":s.revision,
             "source_fingerprint":s.fingerprint,"statement_refs":list(s.statements),
             "disposition":e.disposition,"requires_recipient_tax_treatment":True,
             "lines":[{"box":l.box,"category":l.category,"amount":None if l.amount_cents is None else usd(l.amount_cents),
                       "evidence_id":l.evidence,"requires_tax_treatment":l.requires_tax_treatment} for l in e.lines],
             "provenance":provenance[s.key]})
    diags.append({"code":"K1.RECIPIENT_TREATMENT_REQUIRED","severity":"critical",
                  "message":"Linked source inventory only. Basis, activity limits, capital, self-employment, QBI and other tax treatment remain required."})
    if any(e["provenance"]["unhandled_issuer_items"] or e["statement_refs"] for e in entries):
        diags.append({"code":"K1.STATEMENTS_REQUIRE_REVIEW","severity":"critical",
                      "message":"Issuer-level unresolved items and statements must be reviewed for this recipient."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","return_id","revision_id","filing_status")},
            "input_digest":h,"component_reconciled":matched,"controls":controls,"entries":entries,
            "source_income_totals":{k:usd(n) for k,n in totals.items()} if matched else None,
            "destination_sequence_candidate":dest.revision,"reviewer_id":q["reviewer_id"],
            "diagnostics":diags,"sources":dict(SOURCES),
            "can_finalize":False,"can_file":False,"can_efile":False}
