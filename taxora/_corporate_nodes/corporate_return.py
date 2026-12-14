"""Source-bound ordinary 2025 Form 1120 calculation graph/workpaper.

This composition reuses existing income, interest, charity and NOL nodes.
No client-store mutations, filing, form generation or independent engine.
"""
from .common import InputError, Unsupported, Diagnostic, cents, usd, require_true, require_year, node_result
from .exchange import identifier, canonical_digest
from .business import ordinary_income, corporate_regular_tax, corporate_nol, balance_sheet, reconcile
from .corporate_limits import (rules, gross_receipts_test, interest_limit, charitable_limit,
                               bind_prior, _shape, _trusted, _lots, _same_revision)
from .tax_loss_continuity import nol_prior, corporate_nol_carryout

PAGE1 = ('gross_receipts','returns_allowances','cogs','business_interest_income','other_income',
         'officer_compensation','wages','repairs','bad_debts','rents','taxes_and_licenses',
         'depreciation','depletion','advertising','pension','employee_benefits','other_deductions',
         'amortization_in_other_deductions')
CONTROL = ('income_before_interest_charity_nol','interest_carryin','charity_carryin','nol_carryin',
           'tentative_nol_deduction','tentative_taxable_income','income_before_nol',
           'modified_income_before_nol','current_nol')
CURRENT = ('schema','tax_year','client_id','source_revision_id','source_document_id','page1',
           'current_nonfloor_interest','current_floor_plan_interest','current_cash_contributions',
           'controls','scope_reviewed','floor_plan_depreciation_reviewed')
SOURCES = ('current','receipts','prior_interest','prior_charity','prior_nol')
OTHER_DEDUCTIONS = ('repairs','bad_debts','rents','taxes_and_licenses','depletion',
                    'advertising','pension','employee_benefits','other_deductions')


def _check_current(year, current):
    _shape(current,CURRENT)
    if current['schema']!='taxora/reviewed-1120-ordinary/1' or type(current['tax_year']) is not int or current['tax_year']!=year:
        raise InputError('Wrong current corporate workpaper schema or year')
    for k in ('client_id','source_revision_id','source_document_id'):identifier(current[k])
    require_true(current['scope_reviewed'], 'Complete ordinary standalone domestic C-corp taxable base, no special income, deductions, ownership or other limitations')
    require_true(current['floor_plan_depreciation_reviewed'],'Reviewed floor plan and depreciation eligibility')
    _shape(current['page1'],PAGE1);_shape(current['controls'],CONTROL)
    values={k:cents(v) for k,v in current['page1'].items()}
    controls={k:cents(v,signed=k in ('income_before_interest_charity_nol','tentative_taxable_income','income_before_nol')) for k,v in current['controls'].items()}
    if values['amortization_in_other_deductions']>values['other_deductions']:
        raise InputError('Amortization is a subset of line 26, not an additional deduction')
    return values,controls


def calculate_1120(year,current,receipts,prior_interest,prior_charity,prior_nol,trusted):
    """Compose one 2025 Form 1120 ordinary-income review flow.

    All five original records must be pinned by authorized reviewed storage.
    Line 10 is ordinary other income (not dividends, rents or asset gains).
    Other listed deductions are already tax-classified after non-163(j)/170
    limitations; line 26 contains amortization but not another copy of DDA,
    interest, gifts or separately listed deductions. No credits/payments,
    capital gains, Schedule C, CAMT, consolidation, section 382, ownership
    changes, foreign activities, personal holding company or other special
    returns. Reject interest/charity circular computations and charity/NOL
    interactions instead of assuming the order or using stale taxable bases.
    """
    r=rules(year);_shape(trusted,SOURCES)
    records=dict(zip(SOURCES,(current,receipts,prior_interest,prior_charity,prior_nol)))
    for key,record in records.items():_trusted(record,trusted[key])
    v,c=_check_current(year,current)
    ids={k:current[k] for k in ('client_id','source_revision_id','source_document_id')}
    _same_revision(current,receipts)
    receipt=gross_receipts_test(year,receipts)
    # Prior NOL record is validated even when all balances are explicitly zero.
    _shape(prior_nol,('schema','tax_year','client_id','taxpayer_kind','vintages','source_revision_id','reviewed'))
    if prior_nol['schema']!='taxora/reviewed-nol-carryout/1' or type(prior_nol['tax_year']) is not int or prior_nol['tax_year']!=year-1 or prior_nol['client_id']!=ids['client_id'] or prior_nol['taxpayer_kind']!='c_corporation':
        raise InputError('Wrong NOL opening identity/year/taxpayer type')
    identifier(prior_nol['source_revision_id']);require_true(prior_nol['reviewed'],'Reviewed prior NOL carryout')
    nv=_lots(year,prior_nol['vintages'],usd(c['nol_carryin']),2010)
    if any(y<=2017 and y+20<year for y in nv):raise Unsupported('Expired NOL balance')
    old=sum(a for y,(_,a) in nv.items() if y<=2017);new=sum(a for y,(_,a) in nv.items() if y>2017)
    for record in (prior_interest,prior_charity):
        _shape(record,('schema','tax_year','client_id','source_revision_id','vintages','reviewed'))
    ordinary={k:usd(v[k]) for k in ('gross_receipts','returns_allowances','cogs','wages','officer_compensation')}
    ordinary.update(other_ordinary_income=usd(v['business_interest_income']+v['other_income']),guaranteed_payments='0.00',
        other_deductible_expenses=usd(sum(v[k] for k in OTHER_DEDUCTIONS)),tax_depreciation=usd(v['depreciation']),classified_and_reviewed=True)
    ordinary_result=ordinary_income(year,'1120',ordinary)['outputs']
    base=cents(ordinary_result['ordinary_profit_loss'],signed=True)
    if base!=c['income_before_interest_charity_nol']:raise InputError('Independent pre-interest/charity/NOL control differs from page 1')
    nonfloor=cents(current['current_nonfloor_interest']);floor=cents(current['current_floor_plan_interest'])
    total_bie=nonfloor+floor+c['interest_carryin']
    total_charity=cents(current['current_cash_contributions'])+c['charity_carryin']
    if total_charity and c['nol_carryin']:
        raise Unsupported('Combined corporate charitable and NOL carryforward computation not admitted')
    if total_charity and total_bie and not receipt['outputs']['small_business_exempt_candidate']:
        raise Unsupported('Simultaneous section 163(j) and charitable limitations need a coordinated computation')
    # In the restricted scope this is the actual tentative NOL deduction for
    # Form 8990, assuming full interest deduction. No charity when NOL exists.
    tentative_nol=cents(corporate_nol(year,usd(max(0,base-total_bie)),usd(old),usd(new),scope_confirmed=True)['outputs']['total_nol_deduction'])
    if tentative_nol!=c['tentative_nol_deduction'] or base-total_bie-tentative_nol!=c['tentative_taxable_income']:
        raise InputError('Independent tentative interest/NOL controls differ')
    interest_input={**ids,'income_before_interest_and_nol':usd(base),'business_interest_income':usd(v['business_interest_income']),
        'current_nonfloor_interest':usd(nonfloor),'current_floor_plan_interest':usd(floor),
        'depreciation_amortization_depletion':usd(v['depreciation']+v['depletion']+v['amortization_in_other_deductions']),
        'tentative_nol_deduction':usd(tentative_nol),'reviewed_tentative_taxable_income':usd(c['tentative_taxable_income']),
        'reported_prior_carryin':usd(c['interest_carryin']),'vintages':prior_interest['vintages'],
        'scope_reviewed':True,'floor_plan_depreciation_reviewed':True}
    interest_binding=bind_prior(year,interest_input,prior_interest,trusted['prior_interest'],'interest')
    i=interest_limit(year,interest_input,receipt,canonical_digest(receipt))
    interest=cents(i['outputs']['deductible_interest'])
    charity_input={**ids,'taxable_before_charity_and_nol':usd(base-interest),
        'current_cash_contributions':current['current_cash_contributions'],'reported_prior_carryin':usd(c['charity_carryin']),
        'vintages':prior_charity['vintages'],'prior_nol_available':usd(c['nol_carryin']),'scope_reviewed':True}
    charity_binding=bind_prior(year,charity_input,prior_charity,trusted['prior_charity'],'charity')
    ch=charitable_limit(year,charity_input);charity=cents(ch['outputs']['form1120_line19_candidate'])
    pre_nol=base-interest-charity
    if pre_nol!=c['income_before_nol']:raise InputError('Independent taxable income before NOL does not reconcile to limited deductions')
    n_input={'client_id':ids['client_id'],'taxpayer_kind':'c_corporation','taxable_before_nol':usd(pre_nol),
        'modified_income_before_nol':usd(c['modified_income_before_nol']),'reported_carryin':usd(c['nol_carryin']),
        'vintages':prior_nol['vintages'],'source_revision_id':ids['source_revision_id'],'scope_reviewed':True}
    n=nol_prior(year,n_input,prior_nol,trusted['prior_nol'])
    no=cents(n['outputs']['total_nol_deduction']);taxable=pre_nol-no
    formation={**ids,'tax_year':year,'taxable_before_nol':usd(pre_nol),
               'reviewed_current_nol':usd(c['current_nol']),'scope_reviewed':True}
    if charity and pre_nol<0:raise Unsupported('Charity effects on NOL generation must be independently resolved')
    nc=corporate_nol_carryout(year,n,canonical_digest(n),formation,canonical_digest(formation))
    # Explicit page-one mapping; zero lines below are excluded by reviewed
    # ordinary scope, not missing or inferred client inputs.
    lines={str(k):0 for k in range(2,29)}
    lines.update({'1a':v['gross_receipts'],'1b':v['returns_allowances'],'1c':cents(ordinary_result['net_sales']),
        '2':v['cogs'],'3':cents(ordinary_result['gross_profit'],signed=True),'5':v['business_interest_income'],
        '10':v['other_income'],'11':cents(ordinary_result['ordinary_income_before_deductions'],signed=True),
        '12':v['officer_compensation'],'13':v['wages'],'14':v['repairs'],'15':v['bad_debts'],
        '16':v['rents'],'17':v['taxes_and_licenses'],'18':interest,'19':charity,'20':v['depreciation'],
        '21':v['depletion'],'22':v['advertising'],'23':v['pension'],'24':v['employee_benefits'],
        '26':v['other_deductions'],'27':sum(v[k] for k in OTHER_DEDUCTIONS)+v['wages']+v['officer_compensation']+v['depreciation']+interest+charity,
        '28':pre_nol,'29a':no,'29b':0,'29c':no,'30':taxable})
    if lines['11']!=sum(lines[str(k)] for k in range(3,11)) or lines['27']!=sum(lines[str(k)] for k in range(12,27)) or lines['11']-lines['27']!=pre_nol:
        raise InputError('Page-one line arithmetic does not reconcile')
    j=corporate_regular_tax(year,usd(taxable),base_reviewed=True)['outputs']['schedule_j_line_1a']
    attachments=[]
    if v['cogs']:attachments.append('1125-A')
    # IRS gross receipts threshold uses line 1a plus lines 4-10.
    if v['gross_receipts']+v['business_interest_income']+v['other_income']>=500000*100:
        attachments.append('1125-E')
    if v['depreciation'] or v['amortization_in_other_deductions']:attachments.append('4562')
    if v['depletion']:attachments.append('depletion-computation-review')
    if v['other_income']:attachments.append('line10-statement')
    if v['other_deductions']:attachments.append('line26-statement')
    if i['outputs']['form8990_required_candidate']:attachments.append('8990')
    if no:attachments.append('NOL-deduction-computation')
    if c['nol_carryin']:attachments.append('Schedule-K-item12-review')
    # Keep tax and carryover categories separate. No total tax, credits or balance due.
    out={'page1_line_candidates':{k:usd(v) for k,v in lines.items()},'schedule_j_line1a_candidate':j,
         'schedule_k_item12_candidate':usd(c['nol_carryin']), 'required_support_candidates':attachments,
         'interest':i['outputs'],'charity':ch['outputs'],'nol':n['outputs'],
         'carryout_candidates':{'interest':i['outputs']['next_year_candidate'],'charity':ch['outputs']['next_year_candidate'],
                                'nol':nc['outputs']['next_year_candidate']}}
    result=node_result('1120.ordinary_reviewed_chain',year,out,{'current':current,'receipt_digest':canonical_digest(receipt),
        'trusted_records':trusted},r['sources']['corporate'],[Diagnostic('CORP.RETURN.REVIEW','critical','corporate','Partial ordinary return only; reconciliation, complete tax, payments, supporting forms, and admission remain required')])
    result['trace']['review_bindings']={'original_sources':trusted,'interest_opening':interest_binding,'charity_opening':charity_binding,
        'interest_digest':canonical_digest(i),'charity_digest':canonical_digest(ch),'nol_digest':canonical_digest(n),
        'nol_carryout_digest':canonical_digest(nc)}
    return result


BOOK_KEYS=('schema','tax_year','client_id','source_revision_id','source_document_id','beginning','ending',
           'book_net_income','adjustments','opening_retained_earnings','closing_retained_earnings',
           'other_increases','cash_distributions','stock_distributions','property_distributions','other_decreases',
           'scope_reviewed')


def reconcile_corporate(year,workpaper,workpaper_digest,book,book_digest):
    """Bind reviewed aggregate book balances, M-1 bridge and exact M-2 rollforward.

    Not a substitute for the overnight detailed Schedule L/M-1 node. No
    inferred allocations, actual books, official rendering or writeback.
    """
    require_year(year,(2025,));_trusted(workpaper,workpaper_digest);_trusted(book,book_digest)
    if type(workpaper) is not dict or workpaper.get('node')!='1120.ordinary_reviewed_chain' or workpaper.get('tax_year')!=year:
        raise InputError('Wrong corporate workpaper')
    _shape(book,BOOK_KEYS)
    if book['schema']!='taxora/reviewed-corporate-book-reconciliation/1' or type(book['tax_year']) is not int or book['tax_year']!=year:
        raise InputError('Wrong reviewed book year/schema')
    for k in ('client_id','source_revision_id','source_document_id'):identifier(book[k])
    _same_revision(book,workpaper['trace']['inputs']['current'])
    require_true(book['scope_reviewed'],'Reviewed book balances, M-1 differences, Schedule L line 25 and all M-2 movements; no M-3 or consolidated reporting')
    for period in ('beginning','ending'):_shape(book[period],('assets','liabilities','equity'))
    bs=balance_sheet(year,'1120',book['beginning'],book['ending'])
    if cents(book['ending']['assets'])>=10000000*100:raise Unsupported('Schedule M-3 applicability requires a separate workpaper')
    if type(book['adjustments']) is not list:raise InputError('Explicit reviewed book-tax adjustment list required')
    tax_base=workpaper['outputs']['page1_line_candidates']['28']
    bridge=reconcile(year,'1120',book['book_net_income'],book['adjustments'],tax_base)
    beg=cents(book['opening_retained_earnings'],signed=True);end=cents(book['closing_retained_earnings'],signed=True)
    ni=cents(book['book_net_income'],signed=True)
    inc,cash,stock,prop,dec=(cents(book[k]) for k in ('other_increases','cash_distributions','stock_distributions','property_distributions','other_decreases'))
    m={'1':beg,'2':ni,'3':inc,'4':beg+ni+inc,'5a':cash,'5b':stock,'5c':prop,'6':dec,'7':cash+stock+prop+dec}
    m['8']=m['4']-m['7'];diff=m['8']-end
    issues=[Diagnostic('CORP.RECONCILIATION.REVIEW','critical','corporate.reconciliation','Aggregate controls and M-2 only; detailed Schedule L/M-1 and source classification still require review')]
    if bs['diagnostics']:issues.append(Diagnostic('BUS.L.UNBALANCED','critical','schedule_l','Beginning or ending book balance sheet does not reconcile'))
    if bridge['diagnostics']:issues.append(Diagnostic('BUS.M1.MISMATCH','critical','book_tax','Book-to-tax bridge does not equal calculated line 28'))
    if diff:issues.append(Diagnostic('CORP.M2.MISMATCH','critical','schedule_m2','M-2 line 8 differs from independently reviewed Schedule L line 25'))
    return node_result('1120.reviewed_reconciliation_chain',year,{'balance_controls':bs['outputs'],'book_tax_bridge':bridge['outputs'],
        'm2_line_candidates':{k:usd(v) for k,v in m.items()},'m2_difference':usd(diff),'retained_earnings_reconciled':diff==0,
        'statement_candidates':[k for k in ('M2.3','M2.6') if m[k[-1]]]},
        {'workpaper_digest':workpaper_digest,'book_digest':book_digest,'book':book},rules(year)['sources']['form1120'],issues)
