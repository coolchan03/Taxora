import copy
import unittest
from taxora._corporate_nodes.common import InputError, Unsupported
from taxora._corporate_nodes.exchange import canonical_digest
from taxora._corporate_nodes.corporate_settlement import (
    PAYMENT_LINES, ROOT, SCOPE, SCHEMA, calculate_settlement, prepare_ordinary_settlement,
)
from test_corporate_nodes_limits import case, calculate


def record(ordinary, **overrides):
    current = ordinary['trace']['inputs']['current']
    data = {'schema': SCHEMA, 'tax_year': 2025, 'client_id': current['client_id'],
            'source_revision_id': current['source_revision_id'], 'return_id': 'synthetic-return',
            'ordinary_digest': canonical_digest(ordinary), 'scope': dict.fromkeys(SCOPE, True),
            'allocations': {k: [] for k in PAYMENT_LINES},
            'controls': {k: {'amount': '0', 'source_document_id': f'control-{k}', 'reviewed': True}
                         for k in PAYMENT_LINES},
            'penalty': {'mode': 'reviewed_amount', 'amount': '0', 'form2220_attached': False,
                        'source_document_id': 'penalty-review', 'reviewed': True},
            'credit_election': {'amount': '0', 'source_document_id': 'refund-election', 'reviewed': True}}
    data.update(overrides)
    return data


def add(q, category, amount, key=None):
    allocation = {'allocation_id': key or f'{category}-allocation', 'source_document_id': f'{category}-doc',
                  'amount': str(amount), 'reviewed': True}
    q['allocations'][category] = [allocation]
    q['controls'][category]['amount'] = str(amount)
    return q


def run(q, ordinary):
    return calculate_settlement(q, canonical_digest(q), ordinary, canonical_digest(ordinary))


class CorporateSettlementTests(unittest.TestCase):
    def setUp(self):
        self.ordinary = calculate(case())
        self.q = record(self.ordinary)

    def test_existing_ordinary_tax_nol(self):
        o = self.ordinary['outputs']
        self.assertEqual(o['page1_line_candidates']['28'], '38400.00')
        self.assertEqual(o['page1_line_candidates']['29a'], '36720.00')
        self.assertEqual(o['page1_line_candidates']['30'], '1680.00')
        self.assertEqual(o['schedule_j_line1a_candidate'], '352.80')
        r = run(self.q, self.ordinary)
        self.assertEqual(r['page1_line_candidates']['35'], '352.80')
        self.assertEqual(r['page1_line_candidates']['36'], '0.00')
        for flag in ('can_finalize', 'can_file', 'can_efile'):
            self.assertIs(r[flag], False)

    def test_credit_payments_penalty_refund(self):
        q = self.q
        for category, amount in (('prior_overpayment','100'),('estimated_payments','200'),
            ('quick_refund','50'),('extension_payment','40'),('backup_withholding','20'),
            ('allowed_general_business_credit','100'),('allowed_fuel_credit','30')):
            add(q, category, amount)
        q['penalty'].update(amount='7.20', form2220_attached=True)
        q['credit_election']['amount'] = '20'
        r = run(q, self.ordinary); j=r['schedule_j_line_candidates']; p=r['page1_line_candidates']
        self.assertEqual(j['5c'], '100.00'); self.assertEqual(j['12'], '252.80')
        self.assertEqual(j['15'], '-50.00'); self.assertEqual(j['19'], '310.00')
        self.assertEqual(j['21'], '30.00'); self.assertEqual(j['23'], '340.00')
        self.assertEqual(p, {'31':'252.80','32':'0.00','33':'340.00','34':'7.20',
                             '35':'0.00','36':'80.00','37a':'20.00','37b':'60.00'})
        self.assertEqual(set(r['required_support_candidates']), {'3800','4136','2220'})
        self.assertNotIn('16',j)  # reserved, not a monetary line

    def test_balance_due_with_penalty(self):
        add(self.q, 'estimated_payments','50')
        self.q['penalty']['amount']='10.50'
        p=run(self.q,self.ordinary)['page1_line_candidates']
        self.assertEqual(p['35'],'313.30'); self.assertEqual(p['37b'],'0.00')

    def test_exactly_paid(self):
        add(self.q,'estimated_payments','352.80')
        p=run(self.q,self.ordinary)['page1_line_candidates']
        self.assertEqual(p['35'],'0.00'); self.assertEqual(p['36'],'0.00')

    def test_irs_penalty_blank_not_inferred_zero(self):
        self.q['penalty'].update(mode='irs_to_compute', amount=None)
        add(self.q,'estimated_payments','500')
        r=run(self.q,self.ordinary)
        self.assertIsNone(r['page1_line_candidates']['34']);self.assertTrue(r['penalty_uncomputed'])
        self.assertEqual(r['page1_line_candidates']['36'],'147.20')
        self.assertIn('1120.PENALTY.IRS', {d['code'] for d in r['diagnostics']})

    def test_irs_penalty_conflicts(self):
        for patch in ({'amount':'0'}, {'amount':None,'form2220_attached':True}):
            q=copy.deepcopy(self.q);q['penalty'].update(mode='irs_to_compute',**patch)
            with self.assertRaises(InputError):run(q,self.ordinary)

    def test_reject_credit_over_tax(self):
        add(self.q,'allowed_general_business_credit','352.81')
        with self.assertRaises(Unsupported):run(self.q,self.ordinary)

    def test_reject_excess_quick_refund(self):
        add(self.q,'prior_overpayment','20');add(self.q,'estimated_payments','100')
        add(self.q,'quick_refund','120.01')
        with self.assertRaises(Unsupported):run(self.q,self.ordinary)

    def test_reject_election_above_overpayment(self):
        add(self.q,'estimated_payments','500')
        self.q['credit_election']['amount']='147.21'
        with self.assertRaises(InputError):run(self.q,self.ordinary)

    def test_duplicate_allocations_across_categories(self):
        add(self.q,'extension_payment','100',key='same')
        add(self.q,'estimated_payments','100',key='same')
        with self.assertRaises(InputError):run(self.q,self.ordinary)

    def test_source_control_mismatch_one_cent(self):
        add(self.q,'estimated_payments','100')
        self.q['controls']['estimated_payments']['amount']='100.01'
        with self.assertRaises(InputError):run(self.q,self.ordinary)

    def test_no_missing_or_inferred_payment(self):
        del self.q['allocations']['backup_withholding']
        with self.assertRaises(InputError):run(self.q,self.ordinary)

    def test_no_unknown_payment_category(self):
        self.q['allocations']['other'] = []
        with self.assertRaises(InputError):run(self.q,self.ordinary)

    def test_amount_types_rejected(self):
        for v in ('-1','1.001',True,1.0,None,'\uff11'):
            q=copy.deepcopy(self.q);add(q,'estimated_payments','1')
            q['allocations']['estimated_payments'][0]['amount']=v
            with self.subTest(value=v), self.assertRaises(InputError):run(q,self.ordinary)

    def test_review_flags_required(self):
        for k in SCOPE:
            q=copy.deepcopy(self.q);q['scope'][k]=False
            with self.subTest(scope=k), self.assertRaises(Unsupported):run(q,self.ordinary)
        add(self.q,'extension_payment','1')
        self.q['allocations']['extension_payment'][0]['reviewed']=1
        with self.assertRaises(Unsupported):run(self.q,self.ordinary)

    def test_reviewed_zero_control_required(self):
        self.q['controls']['prior_overpayment']['reviewed']=False
        with self.assertRaises(Unsupported):run(self.q,self.ordinary)

    def test_identity_scope_and_revision(self):
        for k,v in (('client_id','other'),('source_revision_id','other'),('tax_year',2024),('tax_year',True)):
            q=copy.deepcopy(self.q);q[k]=v
            with self.subTest(field=k), self.assertRaises(InputError):run(q,self.ordinary)

    def test_stale_payment_digest(self):
        digest=canonical_digest(self.q);add(self.q,'estimated_payments','1')
        with self.assertRaises(InputError):calculate_settlement(self.q,digest,self.ordinary,canonical_digest(self.ordinary))

    def test_ordinary_mutation_and_malformed_receipt(self):
        h=canonical_digest(self.ordinary)
        r=copy.deepcopy(self.ordinary);r['outputs']['schedule_j_line1a_candidate']='1'
        with self.assertRaises(InputError):calculate_settlement(self.q,canonical_digest(self.q),r,h)
        for node in ({}, {'node':'1120.ordinary_reviewed_chain','schema':'taxora/offline-node/1',
                      'tax_year':2025,'can_finalize':False,'can_efile':False}):
            q=copy.deepcopy(self.q);q['ordinary_digest']=canonical_digest(node)
            with self.assertRaises(InputError):run(q,node)

    def test_direct_composition_recomputes_original_rules(self):
        records=case('charity'); ordinary=calculate(records); q=record(ordinary)
        add(q,'estimated_payments','12000')
        h={k:canonical_digest(v) for k,v in records.items()}
        r=prepare_ordinary_settlement(records,h,q,canonical_digest(q))
        p=r['page1_line_candidates'];self.assertEqual(p['19'],'6000.00')
        self.assertEqual(p['28'],'54000.00');self.assertEqual(p['31'],'11340.00')
        self.assertEqual(p['36'],'660.00');self.assertFalse(r['can_file'])
        self.assertIn('1125-A',r['required_support_candidates'])

    def test_current_loss_zero_tax_payment_refund(self):
        records=case('loss');ordinary=calculate(records);q=record(ordinary)
        add(q,'estimated_payments','200')
        r=prepare_ordinary_settlement(records,{k:canonical_digest(v) for k,v in records.items()},q,canonical_digest(q))
        p=r['page1_line_candidates'];self.assertEqual(p['28'],'-11000.00')
        self.assertEqual(p['31'],'0.00');self.assertEqual(p['37b'],'200.00')

    def test_ordinary_control_or_digest_mismatch_fails_closed(self):
        records=case();h={k:canonical_digest(v) for k,v in records.items()}
        records['current']['page1']['wages']='1'
        with self.assertRaises(InputError):prepare_ordinary_settlement(records,h,self.q,canonical_digest(self.q))

    def test_no_mutation(self):
        q=copy.deepcopy(self.q);o=copy.deepcopy(self.ordinary)
        self.assertEqual(run(self.q,self.ordinary),run(self.q,self.ordinary))
        self.assertEqual(self.q,q);self.assertEqual(self.ordinary,o)

if __name__=='__main__':unittest.main()
