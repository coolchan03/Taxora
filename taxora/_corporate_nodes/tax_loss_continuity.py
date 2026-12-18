"""Reviewed 2025 capital loss and section 172 workpapers.

These are bounded exact-cent nodes, not a second return engine. All digests
must be supplied from authoritative reviewed storage, not from a claimant.
No source writes, filing readiness, carryback, or inferred historical amounts.
"""
from .common import (InputError, Unsupported, Diagnostic, cents, usd, shape,
                     require_true, require_year, node_result)
from .exchange import identifier, canonical_digest
from .deduction_rules import rules, loss_limit
from .business import corporate_nol

STATUSES = ('single', 'mfj', 'mfs', 'hoh', 'qss')
IDENTITY = ('client_id', 'filing_status')
CAP_KEYS = (*IDENTITY, 'short_current', 'long_current', 'short_carryin', 'long_carryin',
            'source_document_id', 'source_revision_id', 'scope_reviewed')


def status(value):
    if type(value) is not str or value not in STATUSES:
        raise InputError('Invalid filing status')
    return value


def trusted(record, digest):
    if type(digest) is not str or canonical_digest(record) != digest:
        raise InputError('Reviewed source digest mismatch')


def identity(data):
    identifier(data['client_id']); status(data['filing_status'])


def check_identity(left, right):
    identity(left); identity(right)
    if any(left[k] != right[k] for k in IDENTITY):
        raise InputError('Client identity or filing status mismatch')


def node_check(receipt, year, node, digest):
    trusted(receipt, digest)
    if not isinstance(receipt, dict) or receipt.get('schema') != 'taxora/offline-node/1' or receipt.get('node') != node or type(receipt.get('tax_year')) is not int or receipt['tax_year'] != year:
        raise InputError('Wrong reviewed node or tax year')


def capital_net(year, data):
    r = rules(year); shape(data, CAP_KEYS); identity(data)
    identifier(data['source_document_id']);identifier(data['source_revision_id'])
    require_true(data['scope_reviewed'], 'Reviewed complete ordinary Schedule D netting; no special-rate, QSBS, marital changes or cancellation-of-debt adjustments')
    sc, lc = (cents(data[k], signed=True) for k in ('short_current', 'long_current'))
    si, li = (cents(data[k]) for k in ('short_carryin', 'long_carryin'))
    s, l = sc-si, lc-li
    total = s+l
    deduction = min(max(0,-total), loss_limit(r, data['filing_status']))
    net_gain = max(0,min(l,total))
    o = dict(schedule_d_line6=usd(-si), schedule_d_line14=usd(-li),
             schedule_d_line7=usd(s), schedule_d_line15=usd(l), schedule_d_line16=usd(total),
             schedule_d_line21_candidate=usd(-deduction), form1040_line7a_candidate=usd(total if total>=0 else -deduction),
             qbi_net_capital_gain=usd(net_gain))
    return node_result('1040.d.net_reviewed', year, o, data, r['sources']['capital'],
                       [Diagnostic('CAPITAL.REVIEWED_SCOPE','critical','capital','Verify transactions, special-rate worksheets and complete return before admission')])


def capital_prior(year, data, prior, prior_digest):
    """Require the immediately preceding reviewed carryover; status changes not supported."""
    require_year(year,(2025,)); trusted(prior,prior_digest); shape(data,CAP_KEYS)
    shape(prior, ('schema','tax_year',*IDENTITY,'short_carryout','long_carryout','source_revision_id','reviewed'))
    if prior['schema']!='taxora/reviewed-capital-carryout/1' or type(prior['tax_year']) is not int or prior['tax_year']!=year-1:
        raise InputError('Wrong prior capital carryover schema/year')
    check_identity(data,prior); identifier(prior['source_revision_id']); require_true(prior['reviewed'],'Reviewed prior Schedule D carryover')
    if any(cents(data[k+'carryin'])!=cents(prior[k+'carryout']) for k in ('short_','long_')):
        raise InputError('Capital carry-in differs from prior reviewed record')
    out=capital_net(year,data);out['trace']['review_bindings']={'prior_digest':prior_digest,'prior_revision_id':prior['source_revision_id']}
    return out


def capital_carryout(year, net, net_digest, taxable, taxable_digest):
    """Pub. 550 Worksheet 4-1. Use unfloored *final* taxable income.

    This is deliberately a second stage after QBI, not an input to QBI. Line
    21's statutory deduction can exceed the loss consumed when deductions
    would otherwise exceed income. Negative TI must not be floored to zero.
    """
    r=rules(year);node_check(net,year,'1040.d.net_reviewed',net_digest)
    source=net['trace']['inputs'];expected=capital_net(year,source)
    if expected['outputs']!=net['outputs']:raise InputError('Capital net receipt does not reconcile')
    trusted(taxable,taxable_digest)
    shape(taxable,(*IDENTITY,'tax_year','taxable_income_unfloored','source_revision_id','reviewed'))
    check_identity(source,taxable)
    if type(taxable['tax_year']) is not int or taxable['tax_year']!=year:raise InputError('Wrong taxable income year')
    identifier(taxable['source_revision_id'])
    if taxable['source_revision_id']!=source['source_revision_id']:raise InputError('Final taxable income belongs to another source revision')
    require_true(taxable['reviewed'],'Final taxable income after capital loss and QBI, without zero floor')
    n=net['outputs'];s,l,net_total=(cents(n[k],signed=True) for k in ('schedule_d_line7','schedule_d_line15','schedule_d_line16'))
    ti=cents(taxable['taxable_income_unfloored'],signed=True)
    d=-cents(n['schedule_d_line21_candidate'],signed=True)
    consumed=min(d,max(0,ti+d))
    lines={1:ti,2:d,3:max(0,ti+d),4:consumed,5:max(0,-s),6:max(0,l)}
    lines[7]=lines[4]+lines[6];lines[8]=max(0,lines[5]-lines[7]);lines[9]=max(0,-l);lines[10]=max(0,s)
    lines[11]=max(0,lines[4]-lines[5]);lines[12]=lines[10]+lines[11];lines[13]=max(0,lines[9]-lines[12])
    if lines[8]+lines[13]!=max(0,-net_total)-consumed:raise InputError('Capital carryover conservation failure')
    candidate={'schema':'taxora/reviewed-capital-carryout/1','tax_year':year,**{k:source[k] for k in IDENTITY},'short_carryout':usd(lines[8]),'long_carryout':usd(lines[13]),'source_revision_id':taxable['source_revision_id'],'reviewed':False}
    return node_result('1040.d.carryout_reviewed',year,{'worksheet_lines':{str(k):usd(v) for k,v in lines.items()},'deduction_consumed':usd(consumed),'short_carryout':usd(lines[8]),'long_carryout':usd(lines[13]),'next_year_candidate':candidate}, {'net_digest':net_digest,'taxable_digest':taxable_digest,'taxable':taxable},r['sources']['capital'],[Diagnostic('CAPITAL.CARRYOUT.ADMISSION','critical','capital.carryout','Review final taxable income and carryover before admission')])


NOL_KEYS=('client_id','taxpayer_kind','taxable_before_nol','modified_income_before_nol','reported_carryin','vintages','source_revision_id','scope_reviewed')
VINTAGE=('origin_year','amount','source_document_id','reviewed')


def nol_vintages(year,data):
    """Ordinary 2025 deduction and consumption, same-base cases only.

    Reuse the existing corporate cap arithmetic. Individual old losses in
    excess of the positive base, AGI-dependent refiguring, special deductions,
    and any difference between deduction and absorption are outside scope.
    A zero base is not a default for a missing input.
    """
    r=rules(year);shape(data,NOL_KEYS);identifier(data['client_id']);identifier(data['source_revision_id'])
    kind=data['taxpayer_kind']
    if kind not in ('individual','c_corporation'):raise Unsupported('Only reviewed individual or ordinary domestic C corporation')
    require_true(data['scope_reviewed'],'Complete vintage and carryback history; no special deductions, AGI refiguring, farming, insurance, ownership limitations or other absorption differences')
    base=cents(data['taxable_before_nol'],signed=True);modified=cents(data['modified_income_before_nol'])
    if modified!=max(0,base):raise Unsupported('Modified taxable-income absorption differs from deduction base; separately review before consumption')
    rows=data['vintages'];prior={}
    if not isinstance(rows,list) or len(rows)>year-2010:raise InputError('Explicit bounded NOL vintages required')
    for row in rows:
        shape(row,VINTAGE);y=row['origin_year']
        if type(y) is not int or not r['nol']['earliest_origin']<=y<year or y in prior:raise InputError('Duplicate, future or out-of-scope NOL vintage')
        identifier(row['source_document_id']);require_true(row['reviewed'],'Reviewed remaining NOL balance after earlier usage and carrybacks')
        amount=cents(row['amount'])
        if not amount:raise InputError('Omit zero vintage records')
        if y<=r['nol']['pre_2018_last_origin'] and year>y+r['nol']['pre_2018_carry_years']:raise Unsupported('Expired NOL vintage')
        prior[y]=(row,amount)
    old=sum(a for y,(_,a) in prior.items() if y<=2017);new=sum(a for y,(_,a) in prior.items() if y>2017)
    if old+new!=cents(data['reported_carryin']):raise InputError('NOL opening vintage balances do not reconcile')
    if kind=='individual' and old>max(0,base):raise Unsupported('Pre-2018 individual NOL exceeds positive deduction base; separately review deduction and absorption')
    cap=corporate_nol(year,usd(max(0,base)),usd(old),usd(new),scope_confirmed=True)['outputs']
    used=cents(cap['total_nol_deduction']);remaining=used;by_year={};carry=[]
    for y,(row,a) in sorted(prior.items()):
        take=min(a,remaining);remaining-=take;by_year[str(y)]=usd(take)
        if a>take:carry.append({**row,'amount':usd(a-take),'reviewed':False})
    if remaining or sum(cents(x['amount']) for x in carry)+used!=old+new:raise InputError('NOL conservation failure')
    out={**cap,'taxpayer_kind':kind,'taxable_after_nol_unfloored':usd(base-used),'used_by_vintage':by_year,'remaining_vintages':carry,'total_carryout_from_prior_years':usd(old+new-used), 'deduction_line_candidate':'Schedule 1 line 8a' if kind=='individual' else '1120 line 29a'}
    return node_result('172.reviewed_nol_vintages',year,out,data,r['sources']['nol'],[Diagnostic('NOL.VINTAGES.ADMISSION','critical','nol','Same-base reviewed vintage workpaper; verify all special limitations, modified income and return lines before admission')])


FORM172_KEYS=(*IDENTITY,'agi','standard_or_itemized','nonbusiness_capital_losses','nonbusiness_capital_gains','nonbusiness_deductions','nonbusiness_income','business_capital_losses','business_capital_gains','schedule_d_net','prior_nol_deduction','schedule1_ebl_addback','source_revision_id','scope_reviewed')


def form172_part1(year,data):
    """December 2024 Form 172 Part I lines 1-24, resident individual 2025.

    Explicit reviewed AGI includes current EBL addback and prior NOL deduction.
    No section 1202, new Schedule 1-A deductions, farming, special capital
    adjustments, estate/trust or prior-year recomputations in this scope.
    """
    r=rules(year);shape(data,FORM172_KEYS);identity(data);identifier(data['source_revision_id'])
    require_true(data['scope_reviewed'],'Reviewed AGI after all earlier limitations and EBL addback; complete classifications; no 1202, Schedule 1-A, farming, or special adjustments')
    c=lambda k:cents(data[k]);signed=lambda k:cents(data[k],signed=True)
    lines={1:signed('agi')-c('standard_or_itemized'),2:c('nonbusiness_capital_losses'),3:c('nonbusiness_capital_gains'),6:c('nonbusiness_deductions'),7:c('nonbusiness_income'),11:c('business_capital_losses'),12:c('business_capital_gains'),17:0,23:c('prior_nol_deduction')}
    if lines[3]+lines[12]-lines[2]-lines[11]!=signed('schedule_d_net'):raise InputError('Capital classifications do not reconcile to Schedule D net')
    lines[4]=max(0,lines[2]-lines[3]);lines[5]=max(0,lines[3]-lines[2]);lines[8]=lines[5]+lines[7];lines[9]=max(0,lines[6]-lines[8]);lines[10]=min(lines[5],max(0,lines[8]-lines[6]));lines[13]=lines[10]+lines[12];lines[14]=max(0,lines[11]-lines[13]);lines[15]=lines[4]+lines[14]
    lines[16]=max(0,-signed('schedule_d_net'));lines[18]=lines[16];lines[19]=min(lines[16],loss_limit(r,data['filing_status']));lines[20]=max(0,lines[18]-lines[19]);lines[21]=max(0,lines[19]-lines[18]);lines[22]=max(0,lines[15]-lines[20]);lines[24]=min(0,sum(lines[k] for k in (1,9,17,21,22,23)))
    ebl=c('schedule1_ebl_addback');formed=-lines[24]
    out={'form172_part1_lines':{str(k):usd(v) for k,v in sorted(lines.items())},'ordinary_new_nol':usd(formed),'ebl_nol_candidate':usd(ebl),'total_current_origin_nol_candidate':usd(formed+ebl),'origin_year':year,'reviewed':False}
    return node_result('172.reviewed_part1',year,out,data,r['sources']['nol'],[Diagnostic('NOL.FORM172.ADMISSION','critical','nol.form172','Reviewed Part I only; prior NOL, EBL, final AGI, classification, special deductions and carrybacks require production admission')])


def reconcile_nol_sources(year,data,capital,capital_digest,nol,nol_digest,ebl,ebl_digest,ebl_review,ebl_review_digest):
    """Bind reviewed same-year source receipts. Recompute each bounded node.

    EBL receipt has no client identity in Cycle 5; bind it to a separate
    reviewed, trusted client/revision receipt. A self-generated digest is
    not proof of identity or approval.
    """
    from .loss_limits import form461_reviewed_lines
    node_check(capital,year,'1040.d.net_reviewed',capital_digest)
    node_check(nol,year,'172.reviewed_nol_vintages',nol_digest)
    node_check(ebl,year,'461.reviewed_form_lines',ebl_digest)
    trusted(ebl_review,ebl_review_digest)
    shape(ebl_review,('client_id','tax_year','source_revision_id','form461_digest','reviewed'))
    require_true(ebl_review['reviewed'],'Same-client Form 461 review')
    if ebl_review['client_id']!=data['client_id'] or ebl_review['source_revision_id']!=data['source_revision_id'] or type(ebl_review['tax_year']) is not int or ebl_review['tax_year']!=year or ebl_review['form461_digest']!=ebl_digest:raise InputError('Form 461 source belongs to another client/revision/year')
    ci=capital['trace']['inputs'];ni=nol['trace']['inputs'];ei=ebl['trace']['inputs']
    check_identity(data,ci)
    if data['source_revision_id']!=ci['source_revision_id'] or data['client_id']!=ni['client_id'] or data['source_revision_id']!=ni['source_revision_id'] or ni['taxpayer_kind']!='individual' or ei['filing_status']!=data['filing_status']:raise InputError('NOL source identity/status mismatch')
    if capital_net(year,ci)['outputs']!=capital['outputs'] or nol_vintages(year,ni)['outputs']!=nol['outputs'] or form461_reviewed_lines(year,ei)['outputs']!=ebl['outputs']:raise InputError('Reviewed source output does not reconcile')
    if cents(data['schedule_d_net'],signed=True)!=cents(capital['outputs']['schedule_d_line16'],signed=True) or cents(data['prior_nol_deduction'])!=cents(nol['outputs']['total_nol_deduction']) or cents(data['schedule1_ebl_addback'])!=cents(ebl['outputs']['schedule_1_line_8p_candidate']):raise InputError('Form 172 source amounts differ from reviewed workpapers')
    if (cents(ei['capital_line_3'],signed=True)!=cents(capital['outputs']['form1040_line7a_candidate'],signed=True) or cents(ei['overall_net_capital_gain'],signed=True)!=cents(data['schedule_d_net'],signed=True) or cents(ei['business_net_capital_gain'],signed=True)!=cents(data['business_capital_gains'])-cents(data['business_capital_losses'])):raise InputError('Form 461 capital source does not reconcile to Schedule D')
    result=form172_part1(year,data)
    if cents(data['agi'],signed=True)-cents(data['standard_or_itemized'])+cents(data['prior_nol_deduction'])!=cents(ni['taxable_before_nol'],signed=True):raise InputError('Form 172 AGI and pre-NOL base do not reconcile in same-base scope')
    result['trace']['review_bindings']={'capital_digest':capital_digest,'prior_nol_digest':nol_digest,'form461_digest':ebl_digest,'form461_review_digest':ebl_review_digest}
    return result


def nol_prior(year,data,prior,prior_digest):
    """Verify retained remaining vintage balances against an approved opening record."""
    require_year(year,(2025,));trusted(prior,prior_digest);shape(data,NOL_KEYS)
    shape(prior,('schema','tax_year','client_id','taxpayer_kind','vintages','source_revision_id','reviewed'))
    if prior['schema']!='taxora/reviewed-nol-carryout/1' or type(prior['tax_year']) is not int or prior['tax_year']!=year-1 or prior['client_id']!=data['client_id'] or prior['taxpayer_kind']!=data['taxpayer_kind']:raise InputError('Wrong NOL opening year or taxpayer identity')
    identifier(prior['source_revision_id']);require_true(prior['reviewed'],'Approved opening vintage history')
    def normalized(rows):
        if not isinstance(rows,list):raise InputError('Explicit vintage records required')
        out={}
        for row in rows:
            shape(row,VINTAGE);y=row['origin_year']
            if type(y) is not int or not 2010<=y<year or y in out:raise InputError('Invalid opening vintage')
            require_true(row['reviewed'],'Reviewed vintage');identifier(row['source_document_id'])
            out[y]=(cents(row['amount']),row['source_document_id'])
        return out
    if normalized(data['vintages'])!=normalized(prior['vintages']):raise InputError('Opening NOL vintage or source changed')
    result=nol_vintages(year,data);result['trace']['review_bindings']={'prior_digest':prior_digest,'prior_revision_id':prior['source_revision_id']};return result


def individual_nol_carryout(year,prior_use,prior_digest,formation,formation_digest):
    """Merge remaining prior vintages with one current-year NOL candidate.

    The formation must be bound to the exact prior deduction, Form 461 and
    capital receipts through reconcile_nol_sources. Review remains required.
    """
    node_check(prior_use,year,'172.reviewed_nol_vintages',prior_digest);node_check(formation,year,'172.reviewed_part1',formation_digest)
    ni=prior_use['trace']['inputs'];fi=formation['trace']['inputs'];bindings=formation['trace'].get('review_bindings',{})
    if bindings.get('prior_nol_digest')!=prior_digest or not bindings.get('form461_digest') or not bindings.get('capital_digest'):raise InputError('NOL formation must bind to reviewed source calculations')
    if ni['client_id']!=fi['client_id'] or ni['source_revision_id']!=fi['source_revision_id'] or ni['taxpayer_kind']!='individual':raise InputError('Wrong NOL formation identity or revision')
    if nol_vintages(year,ni)['outputs']!=prior_use['outputs'] or form172_part1(year,fi)['outputs']!=formation['outputs']:raise InputError('Reviewed NOL calculations differ')
    rows=list(prior_use['outputs']['remaining_vintages']);current=cents(formation['outputs']['total_current_origin_nol_candidate'])
    if current:rows.append({'origin_year':year,'amount':usd(current),'source_document_id':'nol-'+formation_digest,'reviewed':False})
    total=sum(cents(x['amount']) for x in rows)
    result={'schema':'taxora/reviewed-nol-carryout/1','tax_year':year,'client_id':ni['client_id'],'taxpayer_kind':'individual','vintages':rows,'source_revision_id':ni['source_revision_id'],'reviewed':False}
    return node_result('172.reviewed_carryout',year,{'total_nol_carryout_candidate':usd(total),'next_year_candidate':result,'current_origin_nol_candidate':usd(current)}, {'prior_nol_digest':prior_digest,'formation_digest':formation_digest},rules(year)['sources']['nol'],[Diagnostic('NOL.CARRYOUT.ADMISSION','critical','nol.carryout','Retained year-by-year proposal; approve current loss and prior absorption before transfer')])


def corporate_nol_carryout(year,prior_use,prior_digest,formation,formation_digest):
    """Ordinary C corporation, no special section 172(d) modifications.

    The reviewed taxable loss must equal the independently reviewed current
    NOL; otherwise use a separate workpaper. No carryback/insurance, section
    250, DRD, section 382, charitable adjustments, fiscal years, or CAMT.
    Retain the source of the new vintage and never auto-approve it.
    """
    node_check(prior_use,year,'172.reviewed_nol_vintages',prior_digest);trusted(formation,formation_digest)
    shape(formation,('client_id','tax_year','source_revision_id','source_document_id','taxable_before_nol','reviewed_current_nol','scope_reviewed'))
    ni=prior_use['trace']['inputs'];identifier(formation['source_document_id'])
    if ni['taxpayer_kind']!='c_corporation' or type(formation['tax_year']) is not int or formation['tax_year']!=year or formation['client_id']!=ni['client_id'] or formation['source_revision_id']!=ni['source_revision_id']:raise InputError('Wrong corporate NOL source identity/revision/year')
    require_true(formation['scope_reviewed'],'Reviewed current section 172 loss with no modifications or carryback; no special deductions, charitable adjustments, ownership restrictions, fiscal years or CAMT')
    if nol_vintages(year,ni)['outputs']!=prior_use['outputs']:raise InputError('Prior use does not reconcile')
    base=cents(formation['taxable_before_nol'],signed=True);current=cents(formation['reviewed_current_nol'])
    if base!=cents(ni['taxable_before_nol'],signed=True) or current!=max(0,-base):raise Unsupported('Current NOL and taxable loss differ; section 172 adjustments must be reviewed separately')
    rows=list(prior_use['outputs']['remaining_vintages'])
    if current:rows.append({'origin_year':year,'amount':usd(current),'source_document_id':formation['source_document_id'],'reviewed':False})
    next_year={'schema':'taxora/reviewed-nol-carryout/1','tax_year':year,'client_id':ni['client_id'],'taxpayer_kind':'c_corporation','vintages':rows,'source_revision_id':ni['source_revision_id'],'reviewed':False}
    return node_result('1120.reviewed_nol_carryout',year,{'total_nol_carryout_candidate':usd(sum(cents(x['amount']) for x in rows)),'current_origin_nol_candidate':usd(current),'next_year_candidate':next_year},{'prior_nol_digest':prior_digest,'formation_digest':formation_digest,'formation':formation},rules(year)['sources']['nol'],[Diagnostic('NOL.CARRYOUT.ADMISSION','critical','nol.carryout','Review section 172 adjustments and prior absorption before approving corporate carryout')])
