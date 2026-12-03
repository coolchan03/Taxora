import copy
import json
from pathlib import Path
import tempfile
import unittest

from taxora._corporate_nodes.common import cents, usd, InputError, Unsupported
from taxora._corporate_nodes.exchange import canonical_digest
from taxora._corporate_nodes import corporate_limits as limits
from taxora._corporate_nodes import corporate_return as corp

YEAR = 2025
IDS = {'client_id':'synthetic-corp','source_revision_id':'rev-2025','source_document_id':'reviewed-2025'}


def vintage(year, amount, reviewed=True):
    return {'origin_year':year,'amount':str(amount),'source_document_id':f'year-{year}-workpaper','reviewed':reviewed}


def receipts(amount='40000000', tax_shelter=False):
    return {**IDS,'receipts':[{'tax_year':y,'gross_receipts':amount,'source_document_id':f'receipts-{y}','reviewed':True} for y in range(2022,2025)],'tax_shelter':tax_shelter,'scope_reviewed':True}


def interest(**kwargs):
    data={**IDS,'income_before_interest_and_nol':'100000','business_interest_income':'5000',
          'current_nonfloor_interest':'40000','current_floor_plan_interest':'0',
          'depreciation_amortization_depletion':'15000','tentative_nol_deduction':'0',
          'reviewed_tentative_taxable_income':'50000','reported_prior_carryin':'10000',
          'vintages':[vintage(2022,'10000')],'scope_reviewed':True,'floor_plan_depreciation_reviewed':True}
    data.update(kwargs)
    return data


def int_result(data=None, gross=None):
    receipt=limits.gross_receipts_test(YEAR,gross if gross is not None else receipts())
    return limits.interest_limit(YEAR,data if data is not None else interest(),receipt,canonical_digest(receipt))


def charity(**kwargs):
    data={**IDS,'taxable_before_charity_and_nol':'100000','current_cash_contributions':'7000',
          'reported_prior_carryin':'9000','vintages':[vintage(2020,'4000'),vintage(2023,'5000')],
          'prior_nol_available':'0','scope_reviewed':True}
    data.update(kwargs)
    return data


def prior(kind, rows):
    return {'schema':'taxora/reviewed-corporate-'+kind+'-carryout/1','tax_year':2024,
        'client_id':IDS['client_id'],'source_revision_id':'rev-2024','vintages':rows,'reviewed':True}


def prior_nol(rows):
    return {'schema':'taxora/reviewed-nol-carryout/1','tax_year':2024,'client_id':IDS['client_id'],
        'taxpayer_kind':'c_corporation','source_revision_id':'rev-2024','vintages':rows,'reviewed':True}


def case(kind='interest_nol'):
    p={k:'0' for k in corp.PAGE1}
    p.update(gross_receipts='200000',returns_allowances='5000',cogs='50000',business_interest_income='5000',
        officer_compensation='20000',wages='30000',repairs='4000',rents='6000',taxes_and_licenses='5000',
        depreciation='10000',advertising='2000',pension='1000',employee_benefits='1000',other_deductions='6000',
        amortization_in_other_deductions='2000')
    # 150k total income; 85k non-interest/non-charitable deduction = 65k base.
    current={'schema':'taxora/reviewed-1120-ordinary/1','tax_year':YEAR,**IDS,'page1':p,
        'current_nonfloor_interest':'30000','current_floor_plan_interest':'0','current_cash_contributions':'0',
        'scope_reviewed':True,'floor_plan_depreciation_reviewed':True,
        'controls':{'income_before_interest_charity_nol':'65000','interest_carryin':'10000',
                    'charity_carryin':'0','nol_carryin':'40000','tentative_nol_deduction':'25000',
                    'tentative_taxable_income':'0','income_before_nol':'38400',
                    'modified_income_before_nol':'38400','current_nol':'0'}}
    # ATI 65k + 12k - 5k = 72k; cap 21.6k + 5k = 26.6k; taxable before NOL 38.4k.
    rc=receipts(); pi=prior('interest',[vintage(2024,'10000')]); pc=prior('charity',[])
    pn=prior_nol([vintage(2016,'30000'),vintage(2021,'10000')])
    if kind=='charity':
        rc=receipts('1000000');pn=prior_nol([]);pc=prior('charity',[vintage(2020,'3000'),vintage(2022,'3000')]);pi=prior('interest',[])
        current.update(current_nonfloor_interest='5000',current_cash_contributions='4000')
        current['controls'].update(interest_carryin='0',charity_carryin='6000',nol_carryin='0',tentative_nol_deduction='0',
            tentative_taxable_income='60000',income_before_nol='54000',modified_income_before_nol='54000')
    elif kind=='loss':
        rc=receipts('1000000');pn=prior_nol([vintage(2021,'10000')]);pi=prior('interest',[]);pc=prior('charity',[])
        current['page1']['other_deductions']='81000';current['current_nonfloor_interest']='1000'
        current['controls'].update(income_before_interest_charity_nol='-10000',interest_carryin='0',nol_carryin='10000',
            tentative_nol_deduction='0',tentative_taxable_income='-11000',income_before_nol='-11000',modified_income_before_nol='0',current_nol='11000')
    elif kind!='interest_nol':raise AssertionError(kind)
    return dict(zip(corp.SOURCES,(current,rc,pi,pc,pn)))


def calculate(data, digests=None):
    return corp.calculate_1120(YEAR,**data,trusted=digests if digests is not None else {k:canonical_digest(v) for k,v in data.items()})


def book():
    return {'schema':'taxora/reviewed-corporate-book-reconciliation/1','tax_year':YEAR,**IDS,
        'beginning':{'assets':'100000','liabilities':'20000','equity':'80000'},
        'ending':{'assets':'130000','liabilities':'10000','equity':'120000'},
        'book_net_income':'45000','adjustments':[
            {'id':'tax','source_id':'federal-tax','kind':'permanent','delta':'352.80','reviewed':True},
            {'id':'timing','source_id':'difference-detail','kind':'temporary','delta':'-6952.80','reviewed':True}],
        'opening_retained_earnings':'70000','closing_retained_earnings':'110000','other_increases':'0',
        'cash_distributions':'5000','stock_distributions':'0','property_distributions':'0','other_decreases':'0','scope_reviewed':True}


class ReceiptTests(unittest.TestCase):
    def test_threshold_exact(self):
        result=limits.gross_receipts_test(YEAR,receipts('31000000'))['outputs']
        self.assertTrue(result['small_business_exempt_candidate']);self.assertEqual(result['three_year_total'],'93000000.00')

    def test_fraction_of_cent_over_threshold(self):
        data=receipts('31000000');data['receipts'][0]['gross_receipts']='31000000.01'
        self.assertFalse(limits.gross_receipts_test(YEAR,data)['outputs']['small_business_exempt_candidate'])

    def test_tax_shelter(self):
        result=limits.gross_receipts_test(YEAR,receipts('1',True))['outputs']
        self.assertTrue(result['meets_gross_receipts_test']);self.assertFalse(result['small_business_exempt_candidate'])

    def test_year_order_independent(self):
        data=receipts();expected=limits.gross_receipts_test(YEAR,data)['outputs'];data['receipts'].reverse()
        self.assertEqual(limits.gross_receipts_test(YEAR,data)['outputs'],expected)

    def test_missing_year(self):
        data=receipts();data['receipts'].pop()
        with self.assertRaises(InputError):limits.gross_receipts_test(YEAR,data)

    def test_duplicate_year(self):
        data=receipts();data['receipts'][1]['tax_year']=2022
        with self.assertRaises(InputError):limits.gross_receipts_test(YEAR,data)

    def test_wrong_year(self):
        data=receipts();data['receipts'][0]['tax_year']=2021
        with self.assertRaises(InputError):limits.gross_receipts_test(YEAR,data)

    def test_no_year_fallback(self):
        for y in (2024,2026,'2025',True):
            with self.subTest(y=y),self.assertRaises(InputError):limits.gross_receipts_test(y,receipts())

    def test_bad_money(self):
        for bad in (None,True,1,1.23,'-1','1e2','0.001','NaN','1000000000000'):
            with self.subTest(bad=bad),self.assertRaises(InputError):limits.gross_receipts_test(YEAR,receipts(bad)) if not isinstance(bad,(int,float)) else limits.gross_receipts_test(YEAR,receipts(bad))

    def test_unreviewed(self):
        data=receipts();data['receipts'][0]['reviewed']=False
        with self.assertRaises(Unsupported):limits.gross_receipts_test(YEAR,data)

    def test_boolean_not_integer(self):
        data=receipts();data['tax_shelter']=0
        with self.assertRaises(InputError):limits.gross_receipts_test(YEAR,data)

    def test_rule_package_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'corporate-limits-2025.json').write_text('{}')
            with self.assertRaises(InputError):limits.rules(YEAR,d)


class InterestTests(unittest.TestCase):
    def test_2025_ati_and_form_lines(self):
        result=int_result();o=result['outputs'];l=o['form8990_lines']
        self.assertEqual((l['5'],l['6'],l['8'],l['11'],l['16'],l['21'],l['22']),('50000.00','50000.00','50000.00','15000.00','65000.00','-5000.00','110000.00'))
        self.assertEqual((l['26'],l['29'],l['30'],l['31']),('33000.00','38000.00','38000.00','12000.00'))
        self.assertEqual(o['income_after_interest_before_nol'],'62000.00');self.assertFalse(result['can_finalize'])

    def test_current_before_prior(self):
        o=int_result()['outputs']
        self.assertEqual(o['current_used'],'38000.00');self.assertEqual(o['prior_used_by_year'],{'2022':'0.00'})
        self.assertEqual([(x['origin_year'],x['amount']) for x in o['remaining_vintages']],[(2022,'10000.00'),(2025,'2000.00')])

    def test_oldest_prior_first(self):
        d=interest(current_nonfloor_interest='10000',reported_prior_carryin='40000',vintages=[vintage(2024,'20000'),vintage(2020,'20000')])
        o=int_result(d)['outputs'];self.assertEqual(o['prior_used_by_year'],{'2020':'20000.00','2024':'8000.00'})
        self.assertEqual(o['remaining_vintages'][0]['amount'],'12000.00')

    def test_exempt_releases_prior(self):
        o=int_result(gross=receipts('31000000'))['outputs'];self.assertEqual(o['deductible_interest'],'50000.00')
        self.assertEqual(o['carryout'],'0.00');self.assertIsNone(o['form8990_lines']);self.assertFalse(o['form8990_required_candidate'])

    def test_tax_shelter_not_exempt(self):
        o=int_result(gross=receipts('100',True))['outputs'];self.assertEqual(o['deductible_interest'],'38000.00')

    def test_floor_plan(self):
        d=interest(current_floor_plan_interest='10000',reviewed_tentative_taxable_income='40000')
        o=int_result(d)['outputs'];l=o['form8990_lines']
        self.assertEqual((l['4'],l['8'],l['20'],l['22'],l['28'],l['30']),('10000.00','60000.00','10000.00','100000.00','10000.00','45000.00'))
        self.assertEqual(o['carryout'],'15000.00')

    def test_nol_addback_cancels(self):
        d=interest(tentative_nol_deduction='20000',reviewed_tentative_taxable_income='30000')
        o=int_result(d)['outputs'];self.assertEqual(o['form8990_lines']['9'],'20000.00');self.assertEqual(o['adjusted_taxable_income'],'110000.00')

    def test_negative_ati_with_interest_income(self):
        d=interest(income_before_interest_and_nol='-50000',depreciation_amortization_depletion='0',reviewed_tentative_taxable_income='-100000')
        o=int_result(d)['outputs'];self.assertEqual(o['adjusted_taxable_income'],'0.00');self.assertEqual(o['deductible_interest'],'5000.00')

    def test_no_interest_no_form(self):
        d=interest(current_nonfloor_interest='0',reported_prior_carryin='0',vintages=[],reviewed_tentative_taxable_income='100000')
        o=int_result(d)['outputs'];self.assertFalse(o['form8990_required_candidate']);self.assertIsNone(o['form8990_lines'])

    def test_fractional_cent_cap_floored(self):
        d=interest(income_before_interest_and_nol='0.03',business_interest_income='0',depreciation_amortization_depletion='0',current_nonfloor_interest='0.01',reported_prior_carryin='0',vintages=[],reviewed_tentative_taxable_income='0.02')
        self.assertEqual(int_result(d)['outputs']['deductible_interest'],'0.00')

    def test_tentative_mismatch(self):
        with self.assertRaises(InputError):int_result(interest(reviewed_tentative_taxable_income='50000.01'))

    def test_tentative_nol_excess(self):
        with self.assertRaises(Unsupported):int_result(interest(tentative_nol_deduction='60000',reviewed_tentative_taxable_income='-10000'))

    def test_prior_total_mismatch(self):
        with self.assertRaises(InputError):int_result(interest(reported_prior_carryin='10001'))

    def test_prior_duplicate(self):
        with self.assertRaises(InputError):int_result(interest(vintages=[vintage(2022,'5000'),vintage(2022,'5000')]))

    def test_prior_legacy_rejected(self):
        with self.assertRaises(InputError):int_result(interest(vintages=[vintage(2017,'10000')]))

    def test_prior_unreviewed(self):
        with self.assertRaises(Unsupported):int_result(interest(vintages=[vintage(2022,'10000',False)]))

    def test_prior_future_rejected(self):
        with self.assertRaises(InputError):int_result(interest(vintages=[vintage(2025,'10000')]))

    def test_floor_plan_review_required(self):
        with self.assertRaises(Unsupported):int_result(interest(floor_plan_depreciation_reviewed=False))

    def test_digest_mismatch(self):
        r=limits.gross_receipts_test(YEAR,receipts());h=canonical_digest(r);r['outputs']['small_business_exempt_candidate']=True
        with self.assertRaises(InputError):limits.interest_limit(YEAR,interest(),r,h)

    def test_forged_receipt_recompute(self):
        r=limits.gross_receipts_test(YEAR,receipts());r['outputs']['small_business_exempt_candidate']=True
        with self.assertRaises(InputError):limits.interest_limit(YEAR,interest(),r,canonical_digest(r))

    def test_cross_client(self):
        r=receipts();r['client_id']='wrong-client'
        with self.assertRaises(InputError):int_result(gross=r)

    def test_conservation_grid(self):
        for base in (-100,0,100,500,1000):
            for current in (0,11,80,1000):
                for prior_value in (0,50,250):
                    d=interest(income_before_interest_and_nol=str(base),current_nonfloor_interest=str(current),current_floor_plan_interest='0',business_interest_income='0',depreciation_amortization_depletion='0',reported_prior_carryin=str(prior_value),vintages=[vintage(2024,prior_value)] if prior_value else [],reviewed_tentative_taxable_income=str(base-current-prior_value))
                    o=int_result(d)['outputs']
                    self.assertEqual(cents(o['deductible_interest'])+cents(o['carryout']),(current+prior_value)*100)
                    self.assertLessEqual(cents(o['deductible_interest']),max(0,base)*30)
                    self.assertFalse(any(x['reviewed'] for x in o['remaining_vintages']))


class CharityTests(unittest.TestCase):
    def test_current_and_oldest_then_expiry(self):
        o=limits.charitable_limit(YEAR,charity())['outputs']
        self.assertEqual(o['form1120_line19_candidate'],'10000.00');self.assertEqual(o['current_used'],'7000.00')
        self.assertEqual(o['prior_used_by_year'],{'2020':'3000.00','2023':'0.00'});self.assertEqual(o['expired_by_year'],{'2020':'1000.00'});self.assertEqual(o['carryout'],'5000.00')

    def test_current_excess(self):
        o=limits.charitable_limit(YEAR,charity(current_cash_contributions='12000'))['outputs']
        self.assertEqual(o['current_used'],'10000.00');self.assertEqual(o['expired'],'4000.00');self.assertEqual(o['carryout'],'7000.00')
        self.assertEqual(o['remaining_vintages'][-1]['origin_year'],2025)

    def test_zero_and_negative_income(self):
        for v in ('0','-1000'):
            o=limits.charitable_limit(YEAR,charity(taxable_before_charity_and_nol=v))['outputs']
            self.assertEqual(o['form1120_line19_candidate'],'0.00');self.assertEqual(o['carryout'],'12000.00')
            self.assertEqual(o['expired'],'4000.00')

    def test_nol_interaction_rejected(self):
        with self.assertRaises(Unsupported):limits.charitable_limit(YEAR,charity(prior_nol_available='1'))

    def test_nol_without_contributions(self):
        o=limits.charitable_limit(YEAR,charity(current_cash_contributions='0',prior_nol_available='1000',reported_prior_carryin='0',vintages=[]))['outputs']
        self.assertEqual(o['form1120_line19_candidate'],'0.00')

    def test_expired_opening_rejected(self):
        with self.assertRaises(InputError):limits.charitable_limit(YEAR,charity(vintages=[vintage(2019,'9000')]))

    def test_duplicate_prior(self):
        with self.assertRaises(InputError):limits.charitable_limit(YEAR,charity(vintages=[vintage(2021,'4000'),vintage(2021,'5000')]))

    def test_fractional_cent_cap(self):
        o=limits.charitable_limit(YEAR,charity(taxable_before_charity_and_nol='0.09'))['outputs'];self.assertEqual(o['form1120_line19_candidate'],'0.00')

    def test_no_2026_floor(self):
        with self.assertRaises(Unsupported):limits.charitable_limit(2026,charity())

    def test_conservation_grid(self):
        for base in (-100,0,10,250,1000):
            for current in (0,5,50,500):
                for old in (0,10,20):
                    d=charity(taxable_before_charity_and_nol=str(base),current_cash_contributions=str(current),reported_prior_carryin=str(old+20),vintages=([vintage(2020,old)] if old else [])+[vintage(2024,20)])
                    o=limits.charitable_limit(YEAR,d)['outputs'];self.assertEqual(sum(cents(o[k]) for k in ('form1120_line19_candidate','expired','carryout')),(old+20+current)*100)
                    self.assertLessEqual(cents(o['form1120_line19_candidate']),max(0,base)*10)


class OpeningTests(unittest.TestCase):
    def test_bind_prior_interest(self):
        d=interest();p=prior('interest',d['vintages']);self.assertEqual(limits.bind_prior(YEAR,d,p,canonical_digest(p),'interest')['prior_revision_id'],'rev-2024')

    def test_bind_charity(self):
        d=charity();p=prior('charity',d['vintages']);self.assertEqual(limits.bind_prior(YEAR,d,p,canonical_digest(p),'charity')['prior_digest'],canonical_digest(p))

    def test_cross_category(self):
        d=interest();p=prior('charity',d['vintages'])
        with self.assertRaises(InputError):limits.bind_prior(YEAR,d,p,canonical_digest(p),'interest')

    def test_skip_year(self):
        d=interest();p=prior('interest',d['vintages']);p['tax_year']=2023
        with self.assertRaises(InputError):limits.bind_prior(YEAR,d,p,canonical_digest(p),'interest')

    def test_changed_source(self):
        d=interest();p=prior('interest',copy.deepcopy(d['vintages']));d['vintages'][0]['source_document_id']='other'
        with self.assertRaises(InputError):limits.bind_prior(YEAR,d,p,canonical_digest(p),'interest')

    def test_unapproved_carryout(self):
        d=interest();p=prior('interest',d['vintages']);p['reviewed']=False
        with self.assertRaises(Unsupported):limits.bind_prior(YEAR,d,p,canonical_digest(p),'interest')


class CorporateChainTests(unittest.TestCase):
    def test_interest_nol_integration(self):
        result=calculate(case());o=result['outputs'];l=o['page1_line_candidates']
        self.assertEqual((l['11'],l['18'],l['27'],l['28'],l['29a'],l['30'],o['schedule_j_line1a_candidate']),('150000.00','26600.00','111600.00','38400.00','36720.00','1680.00','352.80'))
        self.assertEqual(o['schedule_k_item12_candidate'],'40000.00');self.assertEqual(o['interest']['carryout'],'13400.00')
        self.assertEqual(o['nol']['total_carryout_from_prior_years'],'3280.00');self.assertIn('8990',o['required_support_candidates'])
        self.assertFalse(result['can_finalize']);self.assertFalse(result['can_efile'])

    def test_charity_integration(self):
        o=calculate(case('charity'))['outputs'];l=o['page1_line_candidates']
        self.assertEqual((l['18'],l['19'],l['28'],l['30'],o['schedule_j_line1a_candidate']),('5000.00','6000.00','54000.00','54000.00','11340.00'))
        self.assertEqual(o['charity']['expired'],'1000.00');self.assertEqual(o['charity']['carryout'],'3000.00');self.assertNotIn('8990',o['required_support_candidates'])

    def test_loss_integration(self):
        o=calculate(case('loss'))['outputs'];self.assertEqual(o['page1_line_candidates']['30'],'-11000.00');self.assertEqual(o['schedule_j_line1a_candidate'],'0.00')
        self.assertEqual([(x['origin_year'],x['amount']) for x in o['carryout_candidates']['nol']['vintages']],[(2021,'10000.00'),(2025,'11000.00')])

    def test_all_line_sums(self):
        for k in ('interest_nol','charity','loss'):
            o=calculate(case(k))['outputs'];l=o['page1_line_candidates'];c=lambda k:cents(l[str(k)],signed=True)
            self.assertEqual(c(11),sum(c(i) for i in range(3,11)));self.assertEqual(c(27),sum(c(i) for i in range(12,27)));self.assertEqual(c(28),c(11)-c(27));self.assertEqual(c(30),c(28)-c('29c'))

    def test_amortization_not_double_deducted(self):
        o=calculate(case())['outputs'];self.assertEqual(o['page1_line_candidates']['26'],'6000.00');self.assertEqual(o['interest']['form8990_lines']['11'],'12000.00')

    def test_invalid_amortization_subset(self):
        d=case();d['current']['page1']['amortization_in_other_deductions']='7000'
        with self.assertRaises(InputError):calculate(d)

    def test_nol_charity_interaction_refused(self):
        d=case();d['current']['current_cash_contributions']='1'
        with self.assertRaises(Unsupported):calculate(d)

    def test_charity_interest_interaction_refused(self):
        d=case('charity');d['receipts']=receipts()
        with self.assertRaises(Unsupported):calculate(d)

    def test_input_digest_stale(self):
        d=case();h={k:canonical_digest(v) for k,v in d.items()};d['current']['page1']['other_income']='1'
        with self.assertRaises(InputError):calculate(d,h)

    def test_page1_control_mismatch(self):
        d=case();d['current']['page1']['other_income']='1'
        with self.assertRaises(InputError):calculate(d)

    def test_tentative_control_mismatch(self):
        d=case();d['current']['controls']['tentative_nol_deduction']='24000'
        with self.assertRaises(InputError):calculate(d)

    def test_final_control_mismatch(self):
        d=case();d['current']['controls']['income_before_nol']='38401'
        with self.assertRaises(InputError):calculate(d)

    def test_modified_income_not_automatic(self):
        d=case();d['current']['controls']['modified_income_before_nol']='38401'
        with self.assertRaises(Unsupported):calculate(d)

    def test_nol_formation_mismatch(self):
        d=case('loss');d['current']['controls']['current_nol']='11001'
        with self.assertRaises(Unsupported):calculate(d)

    def test_wrong_client_prior(self):
        d=case();d['prior_interest']['client_id']='other'
        with self.assertRaises(InputError):calculate(d)

    def test_wrong_tax_year(self):
        d=case();d['current']['tax_year']=2024
        with self.assertRaises(InputError):calculate(d)

    def test_missing_zero_line_rejected(self):
        d=case();del d['current']['page1']['depletion']
        with self.assertRaises(InputError):calculate(d)

    def test_no_current_review(self):
        d=case();d['current']['scope_reviewed']=False
        with self.assertRaises(Unsupported):calculate(d)

    def test_carryover_outputs_not_approved(self):
        o=calculate(case())['outputs'];self.assertTrue(all(x['reviewed'] is False for x in o['carryout_candidates'].values()))

    def test_diagnostic_and_serialization(self):
        result=calculate(case());self.assertEqual(result['diagnostics'][0]['severity'],'critical');self.assertEqual(json.loads(json.dumps(result)),result)
        self.assertEqual(result['trace']['review_bindings']['original_sources'],{k:canonical_digest(v) for k,v in case().items()})


class ReconciliationTests(unittest.TestCase):
    def calc(self,d=None,r=None,h=None):
        r=calculate(case()) if r is None else r;d=book() if d is None else d
        return corp.reconcile_corporate(YEAR,r,canonical_digest(r),d,canonical_digest(d) if h is None else h)

    def test_balanced_reconciliation(self):
        r=self.calc();o=r['outputs'];self.assertEqual(o['m2_line_candidates']['8'],'110000.00');self.assertEqual(o['m2_difference'],'0.00');self.assertEqual(o['book_tax_bridge']['reconciled_tax_base'],'38400.00');self.assertEqual(len(r['diagnostics']),1)

    def test_balance_discrepancy(self):
        d=book();d['ending']['assets']='130001';self.assertIn('BUS.L.UNBALANCED',[x['code'] for x in self.calc(d)['diagnostics']])

    def test_m1_discrepancy(self):
        d=book();d['adjustments'][1]['delta']='-6952.79';self.assertIn('BUS.M1.MISMATCH',[x['code'] for x in self.calc(d)['diagnostics']])

    def test_m2_discrepancy(self):
        d=book();d['closing_retained_earnings']='110001';r=self.calc(d);self.assertEqual(r['outputs']['m2_difference'],'-1.00');self.assertIn('CORP.M2.MISMATCH',[x['code'] for x in r['diagnostics']])

    def test_m2_deficit(self):
        d=book();d['opening_retained_earnings']='-100000';d['closing_retained_earnings']='-60000';self.assertTrue(self.calc(d)['outputs']['retained_earnings_reconciled'])

    def test_book_digest_changed(self):
        d=book();h=canonical_digest(d);d['closing_retained_earnings']='0'
        with self.assertRaises(InputError):self.calc(d,h=h)

    def test_book_revision_mismatch(self):
        d=book();d['source_revision_id']='other-revision'
        with self.assertRaises(InputError):self.calc(d)

    def test_m3_boundary(self):
        d=book();d['ending'].update(assets='10000000',equity='9990000')
        with self.assertRaises(Unsupported):self.calc(d)

    def test_negative_distribution_rejected(self):
        d=book();d['cash_distributions']='-1'
        with self.assertRaises(InputError):self.calc(d)


if __name__=='__main__':unittest.main()
