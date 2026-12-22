"""Review-only 2025 K-1 portfolio and ordinary loss-to-1040 income bridge.

Recompute reviewed issuer sources and the individual income workpaper rather
than copying client totals. The optional ordinary-loss/NOL mode requires
the exact linked inventory, no unresolved separately stated taxable items
or distribution/loan events, and explicit independent nonlinked controls.
No new tax treatment, client posting, return completion, or filing.
"""
from .individual_payroll import WorkpaperError,shape,ident,reviewed,cents,usd,digest, guided
from .individual_workpapers import run as income_run
from .linked_k1 import calculate as inventory_calculate
from .linked_k1_nol import calculate as chain_calculate

VERSION="2025.US.K1.1040-income-link.1"
SCHEMA="taxora/reviewed-linked-k1-income/1"
RESULT_SCHEMA="taxora/linked-k1-income-workpaper/1"
ROOT=("schema","tax_year","client_id","return_id","revision_id","filing_status","scope",
      "linked_k1","linked_k1_digest","income_workpaper","income_workpaper_digest",
      "non_k1_portfolio","loss_nol_chain","loss_nol_chain_digest","schedule1_review")
SCOPE=("same_individual_return_and_person_roster_reviewed",
       "complete_linked_and_nonlinked_portfolio_inventory_reviewed",
       "portfolio_character_and_qualified_dividend_eligibility_reviewed",
       "independent_controls_no_duplicate_sources_reviewed")
PORTFOLIO={"2a":"tax_exempt_interest","2b":"interest","3a":"qualified_dividends","3b":"ordinary_dividends"}
AMOUNT=("amount","source_id","reviewed")
SCHEDULE1=("other_schedule1_income","complete_schedule1_inventory_reviewed",
           "non461_income_excludes_all_linked_and_461_items_reviewed",
           "no_other_form461_line8_adjustments_reviewed")
SOURCES={"1040":"https://www.irs.gov/instructions/i1040gi",
         "partner":"https://www.irs.gov/instructions/i1065sk1",
         "shareholder":"https://www.irs.gov/instructions/i1120ssk",
         "461":"https://www.irs.gov/instructions/i461","172":"https://www.irs.gov/instructions/i172"}
# Ordinary box 1 and real-estate box 2, and the four portfolio categories.
# Other exempt income and nondeductibles affect basis but not these income
# lines. Everything else (including distributions, repayments and guaranteed
# payments) is deliberately outside the automatic Schedule 1 bridge.
ORDINARY_ALLOWED={"1065":frozenset(("1","2","5","6a","6b","18:A","18:B","18:C")),
                  "1120S":frozenset(("1","2","4","5a","5b","16:A","16:B","16:C"))}

def _bound(q,h):
    if type(q) is not dict or type(h) is not str or digest(q)!=h:
        raise guided("Form 1040", "Source digest",
            "Reviewed linked K-1 income source digest mismatch.",
            "Recompute the digest from the reviewed source, or restore the source that matches it.")

def _ids(node):
    """Collect evidence identifiers, not taxpayer or entity identifiers."""
    out=set()
    if type(node) is dict:
        for k,v in node.items():
            if k in ("source_id","document_id","source_document_id","evidence_id","source_fingerprint") and type(v) is str:
                out.add(v)
            elif type(v) in (dict,list):out.update(_ids(v))
    elif type(node) is list:
        for v in node:out.update(_ids(v))
    return out

def _amount(record,used,signed=False):
    shape(record,AMOUNT);reviewed(record["reviewed"]);key=ident(record["source_id"])
    if key in used:raise guided("Form 1040", "Nonlinked sources",
                       "Duplicate or circular independent nonlinked source.",
                       "Use each independent source_id once.")
    used.add(key)
    return cents(record["amount"],signed=signed)

def calculate(q,h):
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Form 1040", "Schema and tax year",
            "Only reviewed 2025 linked K-1 individual income is supported.",
            "Use the linked K-1 income request schema with tax_year 2025.")
    _bound(q,h)
    for k in ("client_id","return_id","revision_id"):ident(q[k])
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    inventory=q["linked_k1"];income=q["income_workpaper"]
    _bound(inventory,q["linked_k1_digest"]);_bound(income,q["income_workpaper_digest"])
    if any(inventory.get(k)!=q[k] for k in ("tax_year","client_id","return_id","revision_id","filing_status")):
        raise guided("Form 1040", "K-1 identity",
            "Linked K-1 return identity, year, revision or filing status mismatch.",
            "Rebuild the linked K-1 record with this year, client, return, revision and filing status.")
    if income.get("workpaper")!="income" or type(income.get("records")) is not dict:
        raise guided("Form 1040", "Income workpaper",
            "Reviewed individual income workpaper required.",
            "Supply the reviewed individual workpaper whose target is income.")
    current=income["records"].get("income")
    if type(current) is not dict or any(current.get(k)!=q[k] for k in ("tax_year","client_id","revision_id","filing_status")):
        raise guided("Form 1040", "Income identity",
            "Individual income identity, year, revision or filing status mismatch.",
            "Rebuild the income record with this year, client, revision and filing status.")
    source=inventory_calculate(inventory,q["linked_k1_digest"])
    if not source["component_reconciled"] or source["source_income_totals"] is None:
        raise guided("Form 1040", "K-1 inventory",
            "Reconcile the reviewed linked K-1 source inventory first.",
            "Reconcile the linked K-1 inventory until it has source income totals.")
    candidate=income_run(income)
    roster=candidate["retirement"]["people"]
    owners=inventory["owner_ids"]
    expected_roster={owners[0]:"taxpayer"}
    if len(owners)==2:expected_roster[owners[1]]="spouse"
    if roster!=expected_roster:
        raise guided("Form 1040", "Owners",
            "Linked K-1 and individual income owner rosters differ.",
            "Use the same taxpayer and spouse ids in the K-1 and income records.")
    issuer_ids=_ids(inventory)|_ids(source);income_ids=_ids(income)
    if issuer_ids & income_ids:
        raise guided("Form 1040", "Source overlap",
            "Linked issuer and independent individual income evidence overlap.",
            "Remove issuer evidence that also appears in the independent income sources.")
    used=issuer_ids|income_ids
    shape(q["non_k1_portfolio"],tuple(PORTFOLIO))
    external={k:_amount(q["non_k1_portfolio"][k],used) for k in PORTFOLIO}
    external_ids={v["source_id"] for v in q["non_k1_portfolio"].values()}
    if external["3a"]>external["3b"]:
        raise guided("Form 1040", "Lines 3a and 3b",
            "Nonlinked qualified dividends must be a subset of ordinary dividends.",
            "Enter nonlinked qualified dividends no larger than nonlinked ordinary dividends.")
    linked={k:cents(source["source_income_totals"][v]) for k,v in PORTFOLIO.items()}
    if linked["3a"]>linked["3b"]:
        raise guided("Form 1040", "Lines 3a and 3b",
            "Linked qualified dividends must be a subset of ordinary dividends.",
            "Correct the K-1 dividends so qualified dividends do not exceed ordinary dividends.")
    lines=candidate["1040_line_candidates"];controls={};diags=[]
    def compare(line,n,target,**detail):
        delta=n-target
        controls[line]={"calculated":usd(n),"reviewed":usd(target),"difference":usd(delta),**detail}
        if delta:diags.append({"code":"K1.1040_SOURCE_MISMATCH","severity":"critical",
            "field":line,"difference":usd(delta),"message":"Independent individual income amount differs from linked source calculation."})
    for line in PORTFOLIO:
        compare("1040."+line,linked[line]+external[line],cents(lines[line]),
                linked_amount=usd(linked[line]),nonlinked_amount=usd(external[line]),
                nonlinked_source_id=q["non_k1_portfolio"][line]["source_id"])
    chain=q["loss_nol_chain"];chain_result=None;s1=None
    if chain is None:
        if q["loss_nol_chain_digest"] is not None or q["schedule1_review"] is not None:
            raise guided("Schedule 1", "Controls",
                "Portfolio-only review cannot contain unmatched loss/NOL or Schedule 1 controls.",
                "Remove the loss and NOL digest and Schedule 1 review, or supply the chain they belong to.")
        mode="portfolio"
    else:
        mode="ordinary_loss_nol"
        _bound(chain,q["loss_nol_chain_digest"])
        if any(chain.get(k)!=q[k] for k in ("tax_year","client_id","return_id","revision_id")):
            raise guided("Form 1040", "Loss and NOL chain",
                "Linked loss/NOL return identity or revision mismatch.",
                "Rebuild the chain with this client, return, revision and tax year.")
        linked_request=chain.get("linked_loss")
        if type(linked_request) is not dict or linked_request.get("linked_k1")!=inventory or linked_request.get("linked_k1_digest")!=q["linked_k1_digest"]:
            raise guided("Form 1040", "Loss and NOL chain",
                "Loss/NOL chain must use the exact reviewed K-1 inventory.",
                "Build the chain from the same linked K-1 record and digest as this request.")
        for entry in source["entries"]:
            for row in entry["lines"]:
                if row["box"] not in ORDINARY_ALLOWED[entry["form"]] and (row["amount"] is None or cents(row["amount"],signed=True)):
                    raise guided("Form 1040", "K-1 boxes",
                        "Separately stated taxable items, distributions or loan events require separate individual income treatment.",
                        "Report the separately stated items, distributions or loan events through their own treatment.")
        review=q["schedule1_review"];shape(review,SCHEDULE1)
        for k in SCHEDULE1[1:]:reviewed(review[k])
        chain_ids=_ids(chain)
        if chain_ids & external_ids:
            raise guided("Form 1040", "Source overlap",
                "Nonlinked portfolio evidence also appears in the loss/NOL chain.",
                "Remove nonlinked portfolio evidence that already appears in the loss and NOL chain.")
        used.update(chain_ids)
        other=_amount(review["other_schedule1_income"],used,True)
        chain_result=chain_calculate(chain,q["loss_nol_chain_digest"])
        if not chain_result["component_reconciled"]:
            diags.append({"code":"K1.1040_CHAIN_UNRECONCILED","severity":"critical",
                "message":"Reconcile the linked ordinary loss and NOL chain before the individual income bridge."})
        else:
            n=chain["nol_review"];e=n["form461"]
            if n.get("filing_status")!=q["filing_status"]:
                raise guided("Form 1040", "Filing status",
                    "Linked loss/NOL filing status differs.",
                    "Use the same filing status in the NOL review and this request.")
            if any(v["kind"] in ("other_business_income","other_business_deduction") for v in e["additional_items"]):
                raise guided("Form 461", "Line 8",
                    "Other Form 461 line 8 items require separate Schedule 1/adjustment classification.",
                    "Classify the line 8 items for Schedule 1 outside this bridge.")
            er=chain_result["form461_result"];nr=chain_result["form172_result"]
            el=er["line_candidates"];no=nr["outputs"]
            if cents(el["8"],signed=True) or cents(el["6"],signed=True):
                raise guided("Form 461", "Lines 6 and 8",
                    "Form 461 other business items and farming require separate income review.",
                    "Review farm and other business income separately before using this bridge.")
            s1={"business_income":el["2"],"ordinary_form4797":el["4"],"supplemental_income":el["5"],
                "prior_nol_deduction":no["schedule1_line8a_candidate"],"excess_business_loss_addback":no["schedule1_line8p_candidate"],
                "other_schedule1_income":usd(other),"other_source_id":review["other_schedule1_income"]["source_id"]}
            total=sum(cents(s1[k],signed=True) for k in s1 if k!="other_source_id")
            s1["schedule1_total_candidate"]=usd(total)
            compare("1040.8",total,cents(lines["8"],signed=True))
            compare("1040.7a",cents(el["3"],signed=True),cents(lines["7a"],signed=True))
            compare("1040.11a",cents(n["formation"]["agi"]["amount"],signed=True),cents(lines["11a"],signed=True))
    matched=not diags
    diags.append({"code":"K1.1040_REVIEW_ONLY","severity":"critical",
        "message":"Reviewed portfolio and scoped ordinary loss/NOL income only; other K-1 treatment, return calculations and filing remain required."})
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
        **{k:q[k] for k in ("client_id","return_id","revision_id","filing_status")},
        "input_digest":h,"linked_k1_digest":q["linked_k1_digest"],"income_workpaper_digest":q["income_workpaper_digest"],
        "loss_nol_chain_digest":q["loss_nol_chain_digest"],"mode":mode,
        "component_reconciled":matched,"controls":controls,"linked_source_count":len(source["entries"]),
        "source_fingerprints":[e["source_fingerprint"] for e in source["entries"]],
        "schedule1_components":s1 if matched else None,"income_result":candidate if matched else None,
        "loss_nol_result":chain_result,"diagnostics":diags,"sources":dict(SOURCES),
        "can_finalize":False,"can_file":False,"can_efile":False}
