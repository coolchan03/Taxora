"""Review-only Aera exchange v2 proposal. No writes to Aera or to a return.
Existing v1 remains authoritative until the two applications adopt this contract.
"""
from .common import *
from datetime import date
from hashlib import sha256
import json

SCHEMA='aera-taxora/offline-proposal/2'


def canonical_digest(obj):
    def check(v):
        if type(v) in (str,int,bool,type(None)):return
        if isinstance(v,list):
            for x in v:check(x)
        elif isinstance(v,dict):
            if any(type(k) is not str for k in v):raise InputError('String keys required')
            for x in v.values():check(x)
        else:raise InputError('Unsupported JSON value')
    check(obj)
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def identifier(v):
    if type(v) is not str or not v or v.strip()!=v or len(v)>200 or '|' in v or re.search(r'[\x00-\x1f\x7f]',v):raise InputError('Missing or invalid source identifier')
    return v


def iso(v):
    if type(v) is not str:raise InputError('ISO date required')
    try:d=date.fromisoformat(v)
    except ValueError:raise InputError('Invalid ISO date') from None
    if d.isoformat()!=v:raise InputError('Canonical YYYY-MM-DD required')
    return d


def propose_import(payload,expected_company,expected_client,expected_year,accepted_batches,accepted_splits):
    """Caller supplies durable acceptance indexes from its transaction; this function does not update them.
    Ledger is an explicitly complete list of in-period movements plus opening trial balance.
    No blind merge of a ledger and its derived trial balance.
    """
    shape(payload,('schema','batch_id','company_id','client_id','tax_year','period_start','period_end','currency','accounting_basis','accounts','ledger','loan_evidence','vehicle_evidence','documents','assets','payroll','ownership','financial_statements'))
    if any(not isinstance(payload[k],list) for k in ('accounts','ledger','loan_evidence','vehicle_evidence','documents','assets','payroll','ownership','financial_statements')):raise InputError('Expected explicit collection')
    if not isinstance(accepted_batches,dict) or not isinstance(accepted_splits,dict):raise InputError('Expected acceptance indexes')
    if payload['schema']!=SCHEMA:raise InputError('Unknown exchange version')
    if payload['company_id']!=expected_company or payload['client_id']!=expected_client or type(payload['tax_year']) is not int or payload['tax_year']!=expected_year:raise InputError('Company/client/year mismatch')
    for k in ('batch_id','company_id','client_id'):identifier(payload[k])
    require_year(expected_year,(2025,)); start,end=map(iso,(payload['period_start'],payload['period_end']))
    if (start,end)!=(date(expected_year,1,1),date(expected_year,12,31)):raise Unsupported('Only calendar-year proposal validated here')
    if payload['currency']!='USD' or payload['accounting_basis'] not in ('cash','accrual'):raise InputError('Explicit USD and accounting basis required')
    key=payload['company_id']+'|'+payload['client_id']+'|'+payload['batch_id']; digest=canonical_digest(payload)
    if key in accepted_batches:
        if accepted_batches[key]!=digest:raise InputError('Batch ID reused with different content')
        return {'status':'already_accepted','batch_key':key,'digest':digest,'can_post':False}
    accounts={}; opening={}; closing={}
    kinds={'asset','liability','equity','income','expense'}
    for a in payload['accounts']:
        shape(a,('id','kind','tax_mapping','opening_balance','closing_balance'))
        k=identifier(a['id']);kind=a['kind'];identifier(a['tax_mapping'])
        if k in accounts or kind not in kinds:raise InputError('Duplicate account or invalid type')
        accounts[k]=a;opening[k]=cents(a['opening_balance'],signed=True);closing[k]=cents(a['closing_balance'],signed=True)
    if not accounts or sum(opening.values()) or sum(closing.values()):raise InputError('Opening and closing trial balances must both sum to zero (debit positive)')
    movements={k:0 for k in accounts};splits={};journals={};journal_counts={}
    for s in payload['ledger']:
        shape(s,('id','journal_id','account_id','date','signed_amount','description'))
        k=identifier(s['id']); j=identifier(s['journal_id']); a=identifier(s['account_id']); d=iso(s['date']); amount=cents(s['signed_amount'],signed=True)
        if k in splits or a not in accounts or not start<=d<=end or not amount:raise InputError('Duplicate split, unknown account, out-of-period or zero split')
        prior_key=payload['company_id']+'|'+k
        if prior_key in accepted_splits:raise InputError('Source split already accepted; overlapping import needs reconciliation')
        splits[k]=s;movements[a]+=amount;journals[j]=journals.get(j,0)+amount;journal_counts[j]=journal_counts.get(j,0)+1
    if any(journals.values()) or any(n<2 for n in journal_counts.values()):raise InputError('Every journal must balance and contain multiple splits')
    if any(opening[k]+movements[k]!=closing[k] for k in accounts):raise InputError('Ledger movements do not reconcile to closing trial balance')
    proposals=[];issues=[];seen=set()
    for l in payload['loan_evidence']:
        shape(l,('source_split_id','loan_liability_account_id','principal','interest','evidence_document_id','reviewed'))
        k=identifier(l['source_split_id']);a=identifier(l['loan_liability_account_id']);doc=identifier(l['evidence_document_id'])
        if k in seen or k not in splits or a not in accounts or accounts[a]['kind']!='liability':raise InputError('Invalid/duplicate loan evidence')
        seen.add(k);s=splits[k];amount=cents(s['signed_amount'],signed=True);principal=cents(l['principal']);interest=cents(l['interest'])
        if principal+interest!=amount or amount<=0 or accounts[s['account_id']]['kind']!='expense':raise InputError('Loan evidence must reconcile to the identified debit expense split')
        if doc not in {x.get('id') for x in payload['documents'] if isinstance(x,dict)}:raise InputError('Missing supporting loan document')
        if principal:
            issues.append(Diagnostic('AERA.LOAN.PRINCIPAL_EXPENSE','critical','ledger.'+k,'Documented principal appears in an expense account; review and approve a financial adjustment'))
            if l['reviewed'] is True:
                proposals.append({'id':'loan-principal:'+k,'source_split_id':k,'evidence_document_id':doc,'kind':'financial_adjustment','status':'proposed_unapproved','splits':[{'account_id':a,'signed_amount':usd(principal)},{'account_id':s['account_id'],'signed_amount':usd(-principal)}]})
    seen_vehicles=set()
    for v in payload['vehicle_evidence']:
        shape(v,('vehicle_id','method','business_miles','actual_expense_claim','standard_mileage_claim'))
        k=identifier(v['vehicle_id']); method=v['method']
        if k in seen_vehicles or method not in ('actual','standard','undecided'):raise InputError('Invalid/duplicate vehicle or deduction method')
        seen_vehicles.add(k); miles=cents(v['business_miles']);actual=cents(v['actual_expense_claim']);standard=cents(v['standard_mileage_claim'])
        if (actual and standard) or (method=='actual' and standard) or (method=='standard' and actual) or method=='undecided':
            issues.append(Diagnostic('AERA.VEHICLE.METHOD','critical','vehicles.'+k,'Do not combine standard mileage and included actual operating costs; review method and exceptions'))
        if standard and not miles:issues.append(Diagnostic('AERA.VEHICLE.MILES','critical','vehicles.'+k,'Mileage claim has no recorded business miles'))
    docs=set()
    for d in payload['documents']:
        shape(d,('id','sha256','description'))
        k=identifier(d['id'])
        if k in docs or type(d['sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',d['sha256']):raise InputError('Invalid source document identity/hash')
        docs.add(k)
    # Preserve unvalidated domains as evidence, not admitted amounts.
    for k in ('assets','payroll','ownership','financial_statements'):
        if not isinstance(payload[k],list):raise InputError('Expected collection: '+k)
        if payload[k]:issues.append(Diagnostic('AERA.DOMAIN.REVIEW','critical',k,'Preserved but not admitted: validate this domain before mapping tax inputs'))
    return {'status':'review_required','batch_key':key,'digest':digest,'source_split_ids':sorted(splits),'financial_adjustments':proposals,'tax_only_adjustments':[], 'diagnostics':[asdict(x) for x in issues], 'can_post':False,'can_finalize':False,'retained_evidence':deepcopy(payload)}
