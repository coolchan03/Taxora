"""2025 standalone C corporation interest and ordinary cash-charity limits.

No independent return engine, persistent posting or filing. Inputs/receipts
must originate in reviewed storage. A digest is not reviewer authentication.
"""
import json
import hashlib
from pathlib import Path
from .common import (InputError, Unsupported, Diagnostic, cents, usd,
                     require_true, require_year, node_result)
from .exchange import identifier, canonical_digest
from .deduction_rules import floor_rate
from .business import corporate_nol

PIN = 'b08a769f2b8c6ae245b7e341bcd93b7a294ff3d8373805459e8bbeac221ea911'
IDENTITY = ('client_id', 'source_revision_id', 'source_document_id')
VINTAGE = ('origin_year', 'amount', 'source_document_id', 'reviewed')


def _shape(value, fields):
    # Do not echo arbitrary caller keys or tax data in an exception.
    if type(value) is not dict or set(value) != set(fields):
        raise InputError('Missing or unknown reviewed workpaper fields')


def _ids(value):
    for key in IDENTITY:
        identifier(value[key])


def rules(year, directory=None):
    require_year(year, (2025,))
    root = Path(directory) if directory is not None else Path(__file__).resolve().parent / 'rule_packages'
    # Verify canonical repository bytes; Windows checkouts may use CRLF.
    raw = (root / 'corporate-limits-2025.json').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise InputError('Corporate limitation package differs from reviewed bytes')
    return json.loads(raw)


def _diag(code, path, message):
    return [Diagnostic(code, 'critical', path, message)]


def _trusted(receipt, digest):
    if type(digest) is not str or canonical_digest(receipt) != digest:
        raise InputError('Reviewed corporate source digest mismatch')


def _same_revision(data, source):
    if any(data[k] != source[k] for k in ('client_id', 'source_revision_id')):
        raise InputError('Corporate client or return revision mismatch')


RECEIPT_KEYS = (*IDENTITY, 'receipts', 'tax_shelter', 'scope_reviewed')


def gross_receipts_test(year, data):
    """Section 448(c) test, not a classification or aggregation engine.

    Require reviewed aggregated gross receipts (net of returns/allowances)
    for precisely three preceding full calendar years, including applicable
    predecessors and related entities. No short/new-business years.
    """
    r = rules(year)
    _shape(data, RECEIPT_KEYS); _ids(data)
    require_true(data['scope_reviewed'], 'Complete section 448(c) receipt aggregation and taxpayer classification')
    if type(data['tax_shelter']) is not bool:
        raise InputError('Tax shelter determination must be explicit')
    rows = data['receipts']
    if type(rows) is not list or len(rows) != 3:
        raise InputError('Three complete prior tax years are required')
    by_year = {}
    for row in rows:
        _shape(row, ('tax_year', 'gross_receipts', 'source_document_id', 'reviewed'))
        y = row['tax_year']
        if type(y) is not int or y not in range(year-3, year) or y in by_year:
            raise InputError('Gross receipt history must contain three distinct preceding years')
        identifier(row['source_document_id'])
        require_true(row['reviewed'], 'Reviewed aggregated receipt amount')
        by_year[y] = cents(row['gross_receipts'])
    total = sum(by_year.values())
    threshold = cents(r['interest']['gross_receipts_threshold'])
    # Compare without prematurely rounding the average to cents.
    meets = total <= threshold * 3
    exempt = meets and not data['tax_shelter']
    return node_result('448c.reviewed_receipts', year, {
        'gross_receipts_by_year': {str(k): usd(v) for k, v in sorted(by_year.items())},
        'three_year_total': usd(total), 'average_receipts_numerator_cents': total,
        'average_receipts_denominator': 3, 'threshold': usd(threshold),
        'meets_gross_receipts_test': meets, 'small_business_exempt_candidate': exempt,
        'tax_shelter': data['tax_shelter']}, data, r['sources']['interest'],
        _diag('INTEREST.EXEMPTION.REVIEW', 'interest.receipts', 'Verify aggregation, full-year history, taxpayer type and exemption before admission'))


def _lots(year, rows, reported, earliest, *, last_eligible=None):
    if type(rows) is not list or len(rows) > year-earliest:
        raise InputError('Explicit bounded prior-year balances required')
    result = {}
    for row in rows:
        _shape(row, VINTAGE)
        y = row['origin_year']
        if type(y) is not int or not earliest <= y < year or y in result:
            raise InputError('Duplicate, future or unsupported carryforward vintage')
        if last_eligible is not None and y + last_eligible < year:
            raise Unsupported('Expired carryforward; reconcile historical usage first')
        identifier(row['source_document_id'])
        require_true(row['reviewed'], 'Reviewed remaining prior-year balance')
        amount = cents(row['amount'])
        if not amount:
            raise InputError('Omit zero vintage records')
        result[y] = (row, amount)
    if sum(a for _, a in result.values()) != cents(reported):
        raise InputError('Prior-year vintage balances differ from reviewed control total')
    return result


def _allocate_vintages(year, current, prior, allowed, document, *, expiry=None):
    """Current first, then earliest prior origin; report last-year expiry.

    Expired balances are removed only after the final eligible year's use.
    All output records are unapproved next-year candidates.
    """
    current_used = min(current, allowed)
    available = allowed-current_used
    carry, used, expired = [], {}, {}
    for y, (row, amount) in sorted(prior.items()):
        take = min(amount, available); available -= take
        used[str(y)] = usd(take)
        balance = amount-take
        if balance:
            if expiry is not None and y+expiry == year:
                expired[str(y)] = usd(balance)
            else:
                carry.append({**row, 'amount': usd(balance), 'reviewed': False})
    if current > current_used:
        carry.append({'origin_year': year, 'amount': usd(current-current_used),
                      'source_document_id': document, 'reviewed': False})
    total_carry = sum(cents(x['amount']) for x in carry)
    total_expired = sum(cents(x) for x in expired.values())
    if available or current+sum(a for _, a in prior.values()) != allowed+total_carry+total_expired:
        raise InputError('Corporate deduction rollforward fails conservation')
    return {'current_used': usd(current_used), 'prior_used_by_year': used,
            'remaining_vintages': carry, 'expired_by_year': expired,
            'carryout': usd(total_carry), 'expired': usd(total_expired)}


INTEREST_KEYS = (*IDENTITY, 'income_before_interest_and_nol', 'business_interest_income',
                 'current_nonfloor_interest', 'current_floor_plan_interest',
                 'depreciation_amortization_depletion', 'tentative_nol_deduction',
                 'reviewed_tentative_taxable_income', 'reported_prior_carryin',
                 'vintages', 'scope_reviewed', 'floor_plan_depreciation_reviewed')


def interest_limit(year, data, receipts, receipts_digest):
    """Form 8990 Part I for reviewed direct C-corp trade/business amounts.

    Includes all otherwise deductible current/prior direct interest in line 6;
    all taxable interest income in the pre-interest base, with NOL addback.
    Scope expressly excludes other ATI adjustments, nonbusiness income/loss,
    pass-throughs, capital loss carryovers, foreign items, special deductions,
    and other simultaneous limitations. Floor plan and depreciation election
    compatibility must be reviewed independently, even when amounts are zero.
    """
    r = rules(year); _shape(data, INTEREST_KEYS); _ids(data)
    require_true(data['scope_reviewed'], 'Complete domestic ordinary direct-interest and ATI scope; all other limitations reviewed')
    require_true(data['floor_plan_depreciation_reviewed'], 'Reviewed floor-plan financing and depreciation compatibility')
    _trusted(receipts, receipts_digest)
    if type(receipts) is not dict or receipts.get('node') != '448c.reviewed_receipts' or receipts.get('tax_year') != year:
        raise InputError('Wrong receipts test scope')
    receipt_inputs = receipts['trace']['inputs']; _same_revision(data, receipt_inputs)
    verified = gross_receipts_test(year, receipt_inputs)
    if receipts['outputs'] != verified['outputs']:
        raise InputError('Gross receipt test does not reconcile')
    p = _lots(year, data['vintages'], data['reported_prior_carryin'], r['interest']['earliest_carry_origin'])
    current, floor, bii, dda, nol = (cents(data[k]) for k in ('current_nonfloor_interest', 'current_floor_plan_interest', 'business_interest_income', 'depreciation_amortization_depletion', 'tentative_nol_deduction'))
    prior = sum(a for _, a in p.values()); total = current+floor+prior
    base = cents(data['income_before_interest_and_nol'], signed=True)
    tentative = base-total-nol
    if tentative != cents(data['reviewed_tentative_taxable_income'], signed=True):
        raise InputError('Form 8990 tentative taxable income does not reconcile to reviewed direct amounts')
    if nol > max(0, base-total):
        raise Unsupported('Tentative corporate NOL exceeds positive taxable base')
    raw_ati = tentative+total+nol+dda-bii-floor
    ati = max(0, raw_ati); cap = floor_rate(ati, r['interest']['ati_rate'])
    limit = cap+bii+floor
    exempt = verified['outputs']['small_business_exempt_candidate']
    allowed = total if exempt else min(total, limit)
    allocation = _allocate_vintages(year, current+floor, p, allowed, data['source_document_id'])
    lines = {1:current,2:prior,3:0,4:floor,5:total,6:tentative,
             7:0,8:total,9:nol,10:0,11:dda,12:0,13:0,14:0,15:0,
             16:total+nol+dda,17:0,18:bii,19:0,20:floor,21:-(bii+floor),
             22:ati,23:bii,24:0,25:bii,26:cap,27:bii,28:floor,29:limit,
             30:allowed,31:total-allowed}
    out = {**allocation, 'small_business_exempt_candidate':exempt,
           'form8990_required_candidate':not exempt and total>0,
           'raw_ati':usd(raw_ati),'adjusted_taxable_income':usd(ati),
           'interest_limit_if_subject':usd(limit),'deductible_interest':usd(allowed),
           'form1120_line18_candidate':usd(allowed),'disallowed_interest':usd(total-allowed),
           'income_after_interest_before_nol':usd(base-allowed),
           # Exempt taxpayers do not use a simulated filed Form 8990.
           'form8990_lines':None if exempt or not total else {str(k):usd(v) for k,v in sorted(lines.items())},
           'next_year_candidate':{'schema':'taxora/reviewed-corporate-interest-carryout/1',
             'tax_year':year,'client_id':data['client_id'],'source_revision_id':data['source_revision_id'],
             'vintages':allocation['remaining_vintages'],'reviewed':False}}
    result = node_result('8990.direct_c_corp',year,out,data,r['sources']['interest'],
        _diag('INTEREST.FORM8990.REVIEW','interest','Verify section 163(j) classifications, tentative taxable income, all relevant limitations and supporting statements'))
    result['trace']['review_bindings']={'receipts_digest':receipts_digest}
    return result


CHARITY_KEYS = (*IDENTITY, 'taxable_before_charity_and_nol', 'current_cash_contributions',
                'reported_prior_carryin','vintages','prior_nol_available','scope_reviewed')


def charitable_limit(year, data):
    """Ordinary cash contributions paid during 2025, no NOL carry-in.

    No property, conservation, accrual election, enhanced deductions,
    nonqualifying recipients, special deductions or loss carrybacks.
    Do not compute the charity/NOL interdependence from a naive pre-NOL base.
    """
    r=rules(year); _shape(data,CHARITY_KEYS); _ids(data)
    require_true(data['scope_reviewed'],'Qualifying substantiated ordinary cash gifts, complete section 170 base and carryover history')
    p=_lots(year,data['vintages'],data['reported_prior_carryin'],year-r['charity']['carry_years'],last_eligible=r['charity']['carry_years'])
    base=cents(data['taxable_before_charity_and_nol'],signed=True)
    current=cents(data['current_cash_contributions']); prior=sum(a for _,a in p.values())
    nol=cents(data['prior_nol_available'])
    if nol and (current or prior):
        raise Unsupported('Corporate charity and prior NOL interaction requires a separate section 170(d)(2)(B) workpaper')
    cap=floor_rate(max(0,base),r['charity']['rate'])
    allowed=min(cap,current+prior)
    allocation=_allocate_vintages(year,current,p,allowed,data['source_document_id'],expiry=r['charity']['carry_years'])
    out={**allocation,'charitable_limit':usd(cap),'form1120_line19_candidate':usd(allowed),
        'taxable_after_charity_before_nol':usd(base-allowed),
        'next_year_candidate':{'schema':'taxora/reviewed-corporate-charity-carryout/1','tax_year':year,
            'client_id':data['client_id'],'source_revision_id':data['source_revision_id'],
            'vintages':allocation['remaining_vintages'],'reviewed':False}}
    return node_result('1120.charitable_cash_limit',year,out,data,r['sources']['corporate'],
        _diag('CHARITY.CORPORATE.REVIEW','charity','Verify substantiation, expiration and NOL interaction before admitting deduction or carryforward'))


def bind_prior(year, data, prior, digest, kind):
    """Bind exact previous-year reviewed opening balances, without approving them.

    The prior revision is independent of the current revision. The authorized
    storage layer must provide its digest and record. No silent year skipping.
    """
    require_year(year,(2025,)); _trusted(prior,digest)
    if kind not in ('interest','charity'):
        raise InputError('Unknown deduction carryover category')
    _shape(data,INTEREST_KEYS if kind=='interest' else CHARITY_KEYS)
    _shape(prior,('schema','tax_year','client_id','source_revision_id','vintages','reviewed'))
    if prior['schema']!='taxora/reviewed-corporate-'+kind+'-carryout/1' or type(prior['tax_year']) is not int or prior['tax_year']!=year-1:
        raise InputError('Wrong prior corporate deduction year or category')
    identifier(prior['source_revision_id']); _ids(data)
    require_true(prior['reviewed'],'Reviewed prior return carryout')
    if data['client_id']!=prior['client_id'] or type(prior['vintages']) is not list:
        raise InputError('Prior carryout belongs to another client or has invalid records')
    if canonical_digest(data['vintages'])!=canonical_digest(prior['vintages']):
        raise InputError('Opening vintage records differ from reviewed prior carryout')
    # Validate every record and control total, even when a caller only binds.
    r=rules(year)
    earliest=r['interest']['earliest_carry_origin'] if kind=='interest' else year-r['charity']['carry_years']
    _lots(year,data['vintages'],data['reported_prior_carryin'],earliest)
    return {'prior_digest':digest,'prior_revision_id':prior['source_revision_id']}
