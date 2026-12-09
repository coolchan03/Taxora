"""Reviewed 2025 federal individual tax: IRS table, QDCGT, Form 8995.

One tax-year package only. Below $100k use the published IRS tax table;
above use the Tax Computation Worksheet. Qualified capital gains use the
line 16 QDCGT worksheet. No Form 8615/8814, Schedule D special-rate
worksheet, 4952 election, foreign exclusions, income averaging, AMT or
special taxes inferred here. Review-only; no storage, posting or filing.
"""
from bisect import bisect_right
from .individual_payroll import WorkpaperError,cents,usd,digest,ident,reviewed,shape,rows,rate
from .tax_table_2025 import TABLE,TABLE_SHA256,HTML_SHA256,SOURCE
from .diagnostics import DiagnosticError, make
from .source_registry import require_verified
import hashlib,json

VERSION="2025.US.1040.regular-tax.1"
QBI_VERSION="2025.US.8995.reviewed.1"
_FORM1040_INSTRUCTIONS=require_verified("i1040gi",2025)
SOURCES={"tax_table":SOURCE,"1040":_FORM1040_INSTRUCTIONS.url,
 "qbi":"https://www.irs.gov/instructions/i8995","8995":"https://www.irs.gov/pub/irs-prior/f8995--2025.pdf"}
STATUS=("single","mfj","mfs","hoh","qss")
COL={"single":2,"mfj":3,"mfs":4,"hoh":5,"qss":3}
BRACKETS={"single":(11925,48475,103350,197300,250525,626350),
 "mfj":(23850,96950,206700,394600,501050,751600),
 "mfs":(11925,48475,103350,197300,250525,375800),
 "hoh":(17000,64850,103350,197300,250500,626350)}
RATES=(10,12,22,24,32,35,37)
# Inclusive upper income dollars, percentage, subtraction cents.
HIGH={"single":((103350,22,508600),(197300,24,715300),(250525,32,2293700),(626350,35,3045275),(None,37,4297975)),
 "mfj":((206700,22,1017200),(394600,24,1430600),(501050,32,4587400),(751600,35,6090550),(None,37,7593750)),
 "mfs":((103350,22,508600),(197300,24,715300),(250525,32,2293700),(375800,35,3045275),(None,37,3796875)),
 "hoh":((103350,22,682500),(197300,24,889200),(250500,32,2467600),(626350,35,3219100),(None,37,4471800))}
ZERO={"single":48350,"mfs":48350,"mfj":96700,"qss":96700,"hoh":64750}
FIFTEEN={"single":533400,"mfs":300000,"mfj":600050,"qss":600050,"hoh":566700}
ROOT=("schema","tax_year","client_id","revision_id","filing_status","source_document_id","prior_revision_id",
 "agi","selected_deduction","schedule1a","capital","qbi_items","controls","scope_reviewed",
 "ordinary_tax_method_reviewed","qbi_complete_reviewed")
PRIOR=("schema","tax_year","client_id","revision_id","filing_status","source_document_id",
 "business_loss","reit_ptp_loss","reviewed")
CAPITAL=("mode","source_document_id","ordinary_dividends","qualified_dividends",
 "1040_7a","schedule_d_7","schedule_d_15","schedule_d_16","schedule_d_18","schedule_d_19","reviewed")
QBI_ITEM=("item_id","source_document_id","category","qualified_amount","reviewed")
CONTROLS=("source_document_id","business_total","reit_ptp_total","income_before_qbi","13a","15","16","reviewed")


class IndividualRegularTaxError(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for reviewed Form 1040 tax inputs."""

def need(ok,msg):
    if not ok:
        raise IndividualRegularTaxError(make("blocker", "Form 1040", "regular tax/QBI", msg,
                                             "Correct the reviewed regular-tax or QBI workpaper input and recompute."))

def validate_table(table=TABLE):
    need(type(table) is tuple and len(table)==2062,"Missing IRS tax table.")
    need(hashlib.sha256(json.dumps(table,separators=(",",":")).encode()).hexdigest()==TABLE_SHA256,
         "IRS tax table integrity mismatch.")
    cursor=0
    for row in table:
        need(type(row) is tuple and len(row)==6 and all(type(n) is int and n>=0 for n in row)
             and row[0]==cursor and row[1]>row[0],"Invalid IRS tax table row.")
        cursor=row[1]
    need(cursor==100000,"Incomplete IRS tax table range.")
    return True

validate_table()
LOWER=tuple(row[0]*100 for row in TABLE)

def money(v):return {str(k):usd(n) for k,n in v.items()}
def status_check(status):
    need(type(status) is str and status in STATUS,"Unsupported filing status.")
    return "mfj" if status=="qss" else status

def ordinary_tax(taxable,status):
    st=status_check(status)
    need(type(taxable) is int and taxable>=0,"Nonnegative exact-cent taxable income required.")
    if taxable<10000000:
        i=bisect_right(LOWER,taxable)-1
        row=TABLE[i]
        need(row[0]*100<=taxable<row[1]*100,"Tax table lookup failed.")
        return row[COL[status]]*100,{"method":"irs_tax_table","lower":usd(row[0]*100),"upper_exclusive":usd(row[1]*100),"column":status}
    for upper,pct,subtract in HIGH[st]:
        if upper is None or taxable<=upper*100:
            due=rate(taxable,pct,100)-subtract
            need(due>=0,"Invalid tax computation result.")
            return due,{"method":"tax_computation_worksheet","percent":pct,"subtraction":usd(subtract),"upper_inclusive":usd(upper*100) if upper else None}

def preferential_tax(taxable,qdiv,netcg,status):
    status_check(status)
    need(all(type(x) is int and x>=0 for x in (taxable,qdiv,netcg)),"Invalid preferential tax operands.")
    all_tax,all_trace=ordinary_tax(taxable,status)
    if not taxable or not(qdiv or netcg):
        return all_tax,{"method":all_trace["method"],"ordinary_tax":usd(all_tax),"ordinary_trace":all_trace,
                       "line_candidates":{},"rate_buckets":{"zero":"0.00","fifteen":"0.00","twenty":"0.00"}}
    l={1:taxable,2:qdiv,3:netcg,4:qdiv+netcg}
    l[5]=max(0,l[1]-l[4]);l[6]=ZERO[status]*100
    l[7]=min(l[1],l[6]);l[8]=min(l[5],l[7]);l[9]=l[7]-l[8]
    l[10]=min(l[1],l[4]);l[11]=l[9];l[12]=l[10]-l[11]
    l[13]=FIFTEEN[status]*100;l[14]=min(l[1],l[13]);l[15]=l[5]+l[9]
    l[16]=max(0,l[14]-l[15]);l[17]=min(l[12],l[16]);l[18]=rate(l[17],15,100)
    l[19]=l[9]+l[17];l[20]=l[10]-l[19];l[21]=rate(l[20],20,100)
    l[22],ordinary_trace=ordinary_tax(l[5],status);l[23]=l[18]+l[21]+l[22]
    l[24]=all_tax;l[25]=min(l[23],l[24])
    need(l[9]+l[17]+l[20]==l[10] and l[5]+l[10]==taxable,"Preferential income conservation failure.")
    return l[25],{"method":"qualified_dividends_capital_gain_tax_worksheet","line_candidates":money(l),
        "rate_buckets":{"zero":usd(l[9]),"fifteen":usd(l[17]),"twenty":usd(l[20])},
        "ordinary_component_trace":ordinary_trace,"all_ordinary_trace":all_trace,
        "ordinary_tax_ceiling_used":l[24]<l[23]}

def capital_amounts(c,status):
    shape(c,CAPITAL);reviewed(c["reviewed"]);ident(c["source_document_id"])
    ordinary=cents(c["ordinary_dividends"]);qualified=cents(c["qualified_dividends"])
    need(qualified<=ordinary,"Qualified dividends exceed ordinary dividends.")
    seven=cents(c["1040_7a"],True);st=cents(c["schedule_d_7"],True)
    lt=cents(c["schedule_d_15"],True);net=cents(c["schedule_d_16"],True)
    # The special-rate Schedule D worksheet and election to treat investment
    # gains as ordinary require their own implementation.
    need(not cents(c["schedule_d_18"]) and not cents(c["schedule_d_19"]),
         "Special 25/28 percent gain worksheet is not admitted.")
    mode=c["mode"];need(type(mode) is str and mode in ("none","distributions_only","schedule_d"),
         "Explicit reviewed capital-gain treatment required.")
    if mode=="schedule_d":
        need(net==st+lt,"Schedule D short/long totals do not reconcile.")
        expected=max(net,-(150000 if status=="mfs" else 300000))
        need(seven==expected,"Schedule D and Form 1040 capital result do not reconcile.")
        eligible=max(0,min(lt,net))
    elif mode=="distributions_only":
        need(not(st or lt or net) and seven>0,"Invalid capital-gain-distribution-only treatment.")
        eligible=seven
    else:
        need(not(st or lt or net or seven),"Capital entries conflict with reviewed no-capital-income scope.")
        eligible=0
    return ordinary,qualified,seven,eligible

def qbi_workpaper(before,qualified,eligible,business,reit_ptp,prior_business,prior_reit,status,required):
    status_check(status)
    threshold=39460000 if status=="mfj" else 19730000
    if required:
        need(before<=threshold,"Form 8995-A is required above the simplified QBI threshold.")
    l={2:business,3:-prior_business,6:reit_ptp,7:-prior_reit,11:before,12:qualified+eligible}
    l[4]=max(0,l[2]+l[3]);l[5]=l[4]//5
    l[8]=max(0,l[6]+l[7]);l[9]=l[8]//5;l[10]=l[5]+l[9]
    l[13]=max(0,l[11]-l[12]);l[14]=l[13]//5;l[15]=min(l[10],l[14])
    l[16]=min(0,l[2]+l[3]);l[17]=min(0,l[6]+l[7])
    return {"version":QBI_VERSION,"required_candidate":required,"threshold":usd(threshold),
        "line_candidates":money(l) if required else {},
        "deduction":usd(l[15]),"business_loss_carryout":usd(-l[16]),"reit_ptp_loss_carryout":usd(-l[17]),
        "next_year_candidate":{"tax_year":2026,"business_loss":usd(-l[16]),"reit_ptp_loss":usd(-l[17]),"reviewed":False}}

def _receipt(q,fields,schema,year,pin,review):
    shape(q,fields)
    need(q["schema"]==schema and type(q["tax_year"]) is int and q["tax_year"]==year,
         "Unsupported tax year or reviewed schema.")
    need(type(pin) is str and digest(q)==pin,"Reviewed source digest mismatch.")
    for k in ("client_id","revision_id","source_document_id"):ident(q[k])
    status_check(q["filing_status"]);reviewed(q[review])

def calculate(tax,prior,trusted):
    """Reviewed 1040 regular tax and simplified QBI. Current QBI amounts
    must already include all attributable deductions (including applicable
    excluded qualified tips), loss limitations and classification. Separate
    prior 199A net losses only; no release of losses suspended under other
    provisions, cooperatives, special aggregation or above-threshold QBI.
    No 2026 rule fallback. QBI rate multiplication floors fractional cents.
    """
    shape(trusted,("tax","qbi_prior"))
    _receipt(tax,ROOT,"taxora/reviewed-regular-tax/1",2025,trusted["tax"],"scope_reviewed")
    _receipt(prior,PRIOR,"taxora/reviewed-qbi-opening/1",2024,trusted["qbi_prior"],"reviewed")
    need(all(tax[k]==prior[k] for k in ("client_id","filing_status")) and ident(tax["prior_revision_id"])==prior["revision_id"],
         "QBI opening identity or revision mismatch.")
    reviewed(tax["ordinary_tax_method_reviewed"]);reviewed(tax["qbi_complete_reviewed"])
    status=tax["filing_status"]
    agi=cents(tax["agi"],True);deduction=cents(tax["selected_deduction"]);s1a=cents(tax["schedule1a"])
    before=agi-deduction-s1a
    ordinary,qualified,seven,eligible=capital_amounts(tax["capital"],status)
    old_business=cents(prior["business_loss"]);old_reit=cents(prior["reit_ptp_loss"])
    docs={tax["source_document_id"],prior["source_document_id"],tax["capital"]["source_document_id"]}
    need(len(docs)==3,"Duplicate reviewed tax source identity.")
    items=set();trace=[];business=reit_ptp=0
    for r in rows(tax["qbi_items"],1000):
        shape(r,QBI_ITEM);reviewed(r["reviewed"])
        item=ident(r["item_id"]);doc=ident(r["source_document_id"]);cat=r["category"]
        need(item not in items and doc not in docs,"Duplicate QBI item or source.")
        items.add(item);docs.add(doc)
        need(type(cat) is str and cat in ("business","reit","ptp"),"Unsupported QBI category.")
        amt=cents(r["qualified_amount"],cat!="reit")
        if cat=="business":business+=amt
        else:reit_ptp+=amt
        trace.append({"item_id":item,"source_document_id":doc,"category":cat,"qualified_amount":usd(amt)})
    required=bool(tax["qbi_items"] or old_business or old_reit)
    qbi=qbi_workpaper(before,qualified,eligible,business,reit_ptp,old_business,old_reit,status,required)
    qbid=cents(qbi["deduction"]);taxable=max(0,before-qbid)
    due,worksheet=preferential_tax(taxable,qualified,eligible,status)
    control=tax["controls"];shape(control,CONTROLS);reviewed(control["reviewed"])
    need(ident(control["source_document_id"]) not in docs,"Independent tax controls reuse a source.")
    expected={"business_total":business,"reit_ptp_total":reit_ptp,"income_before_qbi":before,"13a":qbid,"15":taxable,"16":due}
    need(all(cents(control[k],k in ("business_total","reit_ptp_total","income_before_qbi"))==v for k,v in expected.items()),
         "Independent regular tax or QBI controls do not reconcile.")
    return {"schema":"taxora/regular-tax-workpaper/1","tax_year":2025,"version":VERSION,
        "client_id":tax["client_id"],"revision_id":tax["revision_id"],"filing_status":status,
        "input_digests":dict(trusted),"sources":dict(SOURCES),"table_sha256":TABLE_SHA256,"table_source_html_sha256":HTML_SHA256,
        "instruction_source_hashes":{"1040":_FORM1040_INSTRUCTIONS.sha256},
        "qbi":qbi,"qbi_items":sorted(trace,key=lambda r:r["item_id"]),"tax_worksheet":worksheet,
        "capital":{"ordinary_dividends":usd(ordinary),"qualified_dividends":usd(qualified),"form1040_7a":usd(seven),"net_capital_gain":usd(eligible),"mode":tax["capital"]["mode"]},
        "income_before_qbi_unfloored":usd(before),
        "1040_line_candidates":money({"11a":agi,"12e":deduction,"13a":qbid,"13b":s1a,"14":deduction+qbid+s1a,"15":taxable,"16":due}),
        "diagnostics":[{"code":"REGULAR_TAX.PARTIAL","severity":"error","message":"Ordinary line 16 and simplified QBI only. Other taxes, credits and special computation methods require separate review."}],
        "can_finalize":False,"can_file":False,"can_efile":False}

def review_record(record):
    """Validate and calculate a reviewed regular-tax/QBI record."""
    if not isinstance(record, dict) or set(record) != {"tax", "prior", "trusted"}:
        raise IndividualRegularTaxError(make("blocker", "Form 1040", "regular tax/QBI review",
            "Reviewed regular tax requires tax, prior and trusted fields.",
            "Provide exactly the reviewed regular-tax records and source digests."))
    tax, prior, trusted = record["tax"], record["prior"], record["trusted"]
    if not all(isinstance(v, dict) for v in (tax, prior, trusted)):
        raise IndividualRegularTaxError(make("blocker", "Form 1040", "regular tax/QBI review",
            "Regular-tax review record has invalid field types.",
            "Provide object values for tax, prior and trusted inputs."))
    return calculate(tax, prior, trusted)

ALLOWED_INCOME_ROUTES=("income-and-deductions","income-itemized-and-standard","income-sales-itemized-and-standard")
def compose(records,trusted,*,settle=False):
    """Recompute actual existing income/deduction workpaper, then regular tax.
    Optional settlement recomputes the existing payment/credit workpaper,
    checks exact line 16 and separately binds the retirement/SSA withholding
    component. All other credit eligibility and tax amounts remain reviewed.
    """
    from .individual_workpapers import run
    from .individual_settlement import calculate as settle_calculate
    keys=("income_chain","tax","qbi_prior")+(("settlement_current","settlement_inventory") if settle else ())
    shape(records,keys);shape(trusted,keys)
    envelope=records["income_chain"]
    need(type(envelope) is dict and envelope.get("workpaper") in ALLOWED_INCOME_ROUTES
         and digest(envelope)==trusted["income_chain"],"Unsupported or stale reviewed income chain.")
    chain=run(envelope)
    inc=chain["income"];tax=records["tax"]
    t=calculate(tax,records["qbi_prior"],{k:trusted[k] for k in ("tax","qbi_prior")})
    need(all(inc[k]==tax[k] for k in ("tax_year","client_id","revision_id","filing_status")),
         "Regular tax and income return identity mismatch.")
    il=inc["1040_line_candidates"];ded=chain["return_line_candidates"];tc=t["1040_line_candidates"]
    need(cents(il["11a"],True)==cents(tc["11a"],True) and cents(ded["1040.12e"])==cents(tc["12e"])
         and cents(ded["1040.13b"])==cents(tc["13b"])
         and cents(chain["income_before_qbi_unfloored"],True)==cents(t["income_before_qbi_unfloored"],True),
         "Regular tax inputs differ from recomputed income or deductions.")
    cap=t["capital"]
    need(cents(il["3a"])==cents(cap["qualified_dividends"]) and cents(il["3b"])==cents(cap["ordinary_dividends"])
         and cents(il["7a"],True)==cents(cap["form1040_7a"],True),"Capital or dividend totals differ from recomputed income.")
    out={"schema":"taxora/individual-tax-chain-workpaper/1","tax_year":2025,"client_id":tax["client_id"],"revision_id":tax["revision_id"],
         "input_digests":dict(trusted),"income_chain":chain,"regular_tax":t,
         "1040_line_candidates":{**il,**tc},"can_finalize":False,"can_file":False,"can_efile":False}
    if settle:
        sc=records["settlement_current"];si=records["settlement_inventory"]
        need(type(sc) is dict and all(sc.get(k)==tax[k] for k in ("tax_year","client_id","revision_id","filing_status")),
             "Settlement and regular tax identity mismatch.")
        pay=envelope["records"]["payroll"]
        s=settle_calculate(sc,si,pay,{"current":trusted["settlement_current"],
            "inventory":trusted["settlement_inventory"],"payroll":envelope["trusted"]["payroll"]})
        need(cents(s["line_candidates"]["16"])==cents(tc["16"]),"Settlement regular tax differs from recomputation.")
        wh=cents(inc["withholding_candidates"]["1040.25b.retirement_and_ss_component"])
        doc="income:retirement-and-ss:"+trusted["income_chain"][:24]
        matches=[r for r in si["items"] if r["source_document_id"]==doc]
        need((not wh and not matches) or (wh>0 and len(matches)==1 and matches[0]["category"]=="25b" and cents(matches[0]["amount"])==wh),
             "Settlement must include the exact digest-bound retirement/SSA withholding component once.")
        out["settlement"]=s;out["1040_line_candidates"].update(s["line_candidates"])
        out["schema"]="taxora/individual-tax-and-settlement-workpaper/1"
    return out
