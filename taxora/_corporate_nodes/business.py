"""Partial workpaper nodes: not a second authoritative calculation engine.
Inputs must be classified and reviewed before calling; no inferred deductions.
"""
from .common import *
IRS={2024:{'1065':'https://www.irs.gov/pub/irs-prior/i1065--2024.pdf','1120-S':'https://www.irs.gov/pub/irs-prior/i1120s--2024.pdf','1120':'https://www.irs.gov/pub/irs-prior/i1120--2024.pdf','1120-H':'https://www.irs.gov/pub/irs-prior/i1120h--2024.pdf'},2025:{'1065':'https://www.irs.gov/instructions/i1065','1120-S':'https://www.irs.gov/instructions/i1120s','1120':'https://www.irs.gov/instructions/i1120','1120-H':'https://www.irs.gov/instructions/i1120h'}}

def ordinary_income(year, form, inputs):
    # Ordinary-income arithmetic (sales less returns, COGS, expenses) is the same
    # printed page 1 line 23 formula for the reviewed 2024 and 2025 forms.
    require_year(year,(2024,2025))
    if form not in ('1065','1120-S','1120'):
        raise Unsupported('Unsupported ordinary-income form')
    shape(inputs, ['gross_receipts','returns_allowances','cogs','other_ordinary_income','wages','officer_compensation','guaranteed_payments','other_deductible_expenses','tax_depreciation','classified_and_reviewed'])
    require_true(inputs['classified_and_reviewed'],'Tax classifications and deductions')
    values={k:cents(v) for k,v in inputs.items() if k!='classified_and_reviewed'}
    if values['returns_allowances']>values['gross_receipts']:
        raise Unsupported('Net receipts below zero need separate review')
    if form=='1065' and values['officer_compensation'] or form!='1065' and values['guaranteed_payments']:
        raise InputError('Entity-specific compensation classification conflict')
    net_sales=values['gross_receipts']-values['returns_allowances']
    gross_profit=net_sales-values['cogs']
    total_income=gross_profit+values['other_ordinary_income']
    deductions=sum(values[k] for k in ('wages','officer_compensation','guaranteed_payments','other_deductible_expenses','tax_depreciation'))
    ordinary=total_income-deductions
    outputs={'net_sales':usd(net_sales),'gross_profit':usd(gross_profit),'ordinary_income_before_deductions':usd(total_income),'deductions':usd(deductions),'ordinary_profit_loss':usd(ordinary)}
    if form in ('1065','1120-S'):
        outputs['schedule_k_line_1']=usd(ordinary)
        if form=='1120-S': outputs['page_1_line_22']=usd(ordinary)
        if form=='1065': outputs['page_1_line_23']=usd(ordinary)
    return node_result(form+'.ordinary_income',year,outputs,inputs,IRS[year][form])

def corporate_regular_tax(year, taxable_income, *, base_reviewed):
    require_year(year,(2025,)); require_true(base_reviewed,'Taxable income after all applicable deductions/limitations')
    taxable=cents(taxable_income,signed=True)
    result=amount_at_rate(max(0,taxable),'0.21')
    return node_result('1120.schedule_j.1a',year,{'schedule_j_line_1a':usd(result)}, {'page_1_line_30':taxable_income},IRS[year]['1120'])

def allocate_k(year, form, ordinary, separately_stated, owners, *, allocation_reviewed, stable_ownership, special_allocations):
    require_year(year,(2025,)); require_true(allocation_reviewed,'Allocation rights'); require_true(stable_ownership,'Full-year unchanged ownership')
    if special_allocations is not False or form not in ('1065','1120-S'):
        raise Unsupported('Special allocations/ownership changes require a separate node')
    if not isinstance(owners,list) or not owners: raise InputError('Owners required')
    weights={}; distributions={}; gp={}
    for o in owners:
        shape(o,('id','basis_points','cash_distributions','guaranteed_services','guaranteed_capital'))
        k=o['id']; w=o['basis_points']
        if type(k) is not str or not k or k in weights or type(w) is not int or not 0<w<=10000:
            raise InputError('Invalid/duplicate owner or weight')
        weights[k]=w; distributions[k]=cents(o['cash_distributions']); gp[k]=(cents(o['guaranteed_services']),cents(o['guaranteed_capital']))
    if sum(weights.values())!=10000 or (form=='1065' and len(owners)<2): raise InputError('Allocation percentages must total 100%; partnership requires multiple owners')
    if form=='1120-S' and any(a or b for a,b in gp.values()):raise InputError('S corporation cannot allocate guaranteed payments')
    allowed={'interest','ordinary_dividends','qualified_dividends','short_term_capital','long_term_capital','net_rental_real_estate','tax_exempt_interest','nondeductible_expenses','section_179'}
    shape(separately_stated,allowed)
    totals={k:cents(v,signed=k in ('short_term_capital','long_term_capital','net_rental_real_estate')) for k,v in separately_stated.items()}
    if totals['qualified_dividends']>totals['ordinary_dividends']:raise InputError('Qualified dividends exceed ordinary dividends')
    totals['ordinary_business']=cents(ordinary,signed=True)
    cols={k:allocate(v,weights) for k,v in totals.items()}
    # Allocate qualified dividends as a subset without an individual rounding overshoot.
    if any(cols['qualified_dividends'][k]>cols['ordinary_dividends'][k] for k in weights):
        raise Unsupported('Subset allocation needs coordinated rounding review')
    out={k:{item:usd(a[k]) for item,a in cols.items()} for k in weights}
    for k in weights:
        out[k].update(cash_distributions=usd(distributions[k]),guaranteed_services=usd(gp[k][0]),guaranteed_capital=usd(gp[k][1]))
    diagnostics=[Diagnostic('BUS.K1.ATTACHMENTS','critical','owners','K-1 legal codes, activity statements, basis and international reporting not determined')]
    if form=='1065': diagnostics.append(Diagnostic('BUS.GP.RECONCILE','critical','owners','Reconcile partner guaranteed payments with ordinary deduction and any capitalized or nontrade payments before binding'))
    return node_result(form+'.K_allocations',year,{'owners':out,'schedule_k_totals':{**{k:usd(v) for k,v in totals.items()},'cash_distributions':usd(sum(distributions.values())),'guaranteed_services':usd(sum(a for a,b in gp.values())),'guaranteed_capital':usd(sum(b for a,b in gp.values()))}}, {'ordinary':ordinary,'separately_stated':separately_stated,'owners':owners},IRS[year][form],diagnostics)

def balance_sheet(year, form, beginning, ending):
    require_year(year,(2025,));
    if form not in ('1065','1120-S','1120'):raise Unsupported('Schedule L not mapped')
    out={}; issues=[]
    for label,period in [('beginning',beginning),('ending',ending)]:
        shape(period,('assets','liabilities','equity'))
        assets=cents(period['assets']); liab=cents(period['liabilities']); equity=cents(period['equity'],signed=True)
        diff=assets-liab-equity
        out[label]={'assets':usd(assets),'liabilities_and_equity':usd(liab+equity),'difference':usd(diff)}
        if diff: issues.append(Diagnostic('BUS.L.UNBALANCED','critical','schedule_l.'+label,'Assets do not equal liabilities plus equity; do not insert a plug'))
    return node_result(form+'.L_balance_check',year,out,{'beginning':beginning,'ending':ending},IRS[year][form],issues)

def reconcile(year, form, book_net_income, adjustments, expected_tax_base):
    """Signed book-to-tax bridge, not direct M-1/M-3 line assignment."""
    require_year(year,(2025,));
    if form not in ('1065','1120-S','1120'):raise Unsupported('Unsupported reconciliation form')
    book=cents(book_net_income,signed=True); expected=cents(expected_tax_base,signed=True); seen=set(); permanent=temporary=0
    for a in adjustments:
        shape(a,('id','source_id','kind','delta','reviewed'))
        if type(a['id']) is not str or not a['id'] or a['id'] in seen or type(a['source_id']) is not str or not a['source_id']:raise InputError('Missing/duplicate adjustment identity')
        seen.add(a['id']); require_true(a['reviewed'],'Adjustment review'); delta=cents(a['delta'],signed=True)
        if a['kind']=='permanent':permanent+=delta
        elif a['kind']=='temporary':temporary+=delta
        else:raise InputError('Unknown book-tax classification')
    actual=book+permanent+temporary; diff=actual-expected
    issues=[] if not diff else [Diagnostic('BUS.M1.MISMATCH','critical','book_tax.adjustments','Reviewed bridge does not match the separately computed tax base')]
    return node_result(form+'.book_tax_bridge',year,{'book_income':usd(book),'permanent_delta':usd(permanent),'temporary_delta':usd(temporary),'reconciled_tax_base':usd(actual),'difference':usd(diff)}, {'book_net_income':book_net_income,'adjustments':adjustments,'expected_tax_base':expected_tax_base},IRS[year][form],issues)

def equity_rollforward(year, opening, contributions, income, distributions, other_increases, other_decreases, reported_ending):
    require_year(year,(2025,)); vals=[cents(v,signed=i in (0,2,6)) for i,v in enumerate((opening,contributions,income,distributions,other_increases,other_decreases,reported_ending))]
    o,c,i,d,a,b,e=vals; end=o+c+i-d+a-b; diff=end-e
    issues=[] if not diff else [Diagnostic('BUS.EQUITY.MISMATCH','critical','equity.ending','Equity rollforward does not reconcile')]
    return node_result('equity.rollforward',year,{'computed_ending':usd(end),'difference':usd(diff)},{'opening':opening,'contributions':contributions,'income':income,'distributions':distributions,'other_increases':other_increases,'other_decreases':other_decreases,'reported_ending':reported_ending},'https://www.irs.gov/instructions/i1065',issues)

def stock_basis(year, opening, contributions, income, cash_distributions, nondeductible, losses, *, scope_confirmed):
    """Only cash, stock-only basis, no debt basis, E&P, special election, or property distributions."""
    require_year(year,(2025,)); require_true(scope_confirmed,'Stock-only, no prior E&P, no debt basis or special adjustments')
    base=cents(opening)+cents(contributions)+cents(income)
    dist=cents(cash_distributions); excess=max(0,dist-base); after_dist=max(0,base-dist)
    nd=cents(nondeductible)
    if nd>after_dist:raise Unsupported('Nondeductible amounts exceed available stock basis; debt/special-order review required')
    after_nd=after_dist-nd
    if not isinstance(losses,dict) or not losses:raise InputError('Explicit loss-category amounts required')
    claims={k:cents(v) for k,v in losses.items()}
    if any(type(k) is not str or not k for k in claims):raise InputError('Loss category required')
    total=sum(claims.values()); available=min(after_nd,total)
    allowed=allocate(available,claims) if total else {k:0 for k in claims}
    suspended={k:claims[k]-allowed[k] for k in claims}
    return node_result('7203.stock_only',year,{'stock_basis_end':usd(after_nd-available),'excess_cash_distribution':usd(excess),'nondeductible_basis_reduction':usd(min(after_dist,nd)),'allowed_by_basis_only':{k:usd(v) for k,v in allowed.items()},'basis_suspended':{k:usd(v) for k,v in suspended.items()}},{'opening':opening,'contributions':contributions,'income':income,'cash_distributions':cash_distributions,'nondeductible':nondeductible,'losses':losses,'scope_confirmed':scope_confirmed},'https://www.irs.gov/instructions/i7203',[Diagnostic('BUS.BASIS.LATER_LIMITS','critical','basis','At-risk, passive and excess business loss tests still required; no Form 7203 finalization')])

def hoa_eligibility(year, gross, exempt, expenditure_total, qualifying_expenditures, *, other_requirements_confirmed):
    require_year(year,(2025,));g,e,t,q=map(cents,(gross,exempt,expenditure_total,qualifying_expenditures))
    if not g or not t or e>g or q>t:raise InputError('Invalid eligibility denominators or subset totals')
    a=e*100>=g*60;b=q*100>=t*90
    issues=[]
    if not a or not b:issues.append(Diagnostic('HOA.528.RATIOS','critical','hoa.eligibility','Gross-income or qualifying-expenditure test failed'))
    if other_requirements_confirmed is not True:issues.append(Diagnostic('HOA.528.OTHER','critical','hoa.eligibility','Association type, property use, private benefit and timely election need confirmation'))
    return node_result('1120-H.eligibility',year,{'gross_income_test':a,'expenditure_test':b,'eligibility_review_passed':a and b and other_requirements_confirmed is True},{'gross':gross,'exempt':exempt,'expenditure_total':expenditure_total,'qualifying_expenditures':qualifying_expenditures,'other_requirements_confirmed':other_requirements_confirmed},IRS[year]['1120-H'],issues)


def partnership_cash_basis(year, opening, cash_contributions, taxable_income, tax_exempt_income, cash_distributions, nondeductible, losses, *, scope_confirmed):
    """Nonliquidating cash-only; year-end distributions; no debt shifts, property or special basis adjustments."""
    require_year(year,(2025,));require_true(scope_confirmed,'Cash-only nonliquidating scope; no section 752 shifts or special basis events')
    base=sum(map(cents,(opening,cash_contributions,taxable_income,tax_exempt_income)))
    dist=cents(cash_distributions); excess=max(0,dist-base); after_dist=max(0,base-dist)
    nd=cents(nondeductible)
    # Reject uncommon negative capital/basis ordering when nondeductibles exceed remaining basis.
    if nd>after_dist:raise Unsupported('Nondeductible amounts exceed available outside basis; specialist review required')
    available=after_dist-nd
    if not isinstance(losses,dict) or not losses:raise InputError('Explicit loss categories required')
    claims={identifier:cents(value) for identifier,value in losses.items()}
    if any(type(k) is not str or not k for k in claims):raise InputError('Loss category required')
    total=sum(claims.values()); admitted=min(available,total); allowed=allocate(admitted,claims) if total else {k:0 for k in claims}
    return node_result('1065.partner_cash_basis',year,{'outside_basis_end':usd(available-admitted),'cash_distribution_excess':usd(excess),'allowed_by_basis_only':{k:usd(v) for k,v in allowed.items()},'basis_suspended':{k:usd(claims[k]-v) for k,v in allowed.items()}},{'opening':opening,'cash_contributions':cash_contributions,'taxable_income':taxable_income,'tax_exempt_income':tax_exempt_income,'cash_distributions':cash_distributions,'nondeductible':nondeductible,'losses':losses,'scope_confirmed':scope_confirmed},'https://www.irs.gov/publications/p541',[Diagnostic('BUS.BASIS.LATER_LIMITS','critical','basis','Do not treat tax capital as outside basis or allowed-by-basis as final deductible loss')])


def corporate_nol(year,taxable_before_nol,pre2018_available,post2017_available,*,scope_confirmed):
    """TY2025 ordinary C corporation; entered valid carryovers; no insurance, section 382, special deductions or carryback cases."""
    require_year(year,(2025,));require_true(scope_confirmed,'All NOL carryover vintages, expiration and limitations independently reviewed; no special exceptions')
    taxable=cents(taxable_before_nol);old=cents(pre2018_available);new=cents(post2017_available)
    old_used=min(taxable,old); residual=taxable-old_used
    # A fractional-cent limit cannot be rounded upward past 80% of the base.
    cap=residual*80//100; new_used=min(new,cap); deduction=old_used+new_used
    return node_result('1120.nol_2025',year,{'pre2018_used':usd(old_used),'post2017_limit':usd(cap),'post2017_used':usd(new_used),'total_nol_deduction':usd(deduction),'remaining_taxable_income':usd(taxable-deduction),'pre2018_remaining':usd(old-old_used),'post2017_remaining':usd(new-new_used)},{'taxable_before_nol':taxable_before_nol,'pre2018_available':pre2018_available,'post2017_available':post2017_available,'scope_confirmed':scope_confirmed},IRS[year]['1120'])
