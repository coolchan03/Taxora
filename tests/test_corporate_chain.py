import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from taxora.corporate_chain import SCHEMA, calculate
from taxora.corporate_workpapers import SCHEMA as BOOK_SCHEMA
from taxora.corporate_reconciliation import L_FIELDS, M_FIELDS
from taxora.individual_payroll import digest, WorkpaperError
from taxora._corporate_nodes.exchange import canonical_digest
from test_corporate_nodes_limits import case, calculate as ordinary_calculate
from test_corporate_nodes_settlement import record, add


def amount(value, ref):
    return {'amount': str(value), 'source_ref': ref}


def balance(values, total):
    return {'balances': {k: amount(values.get(k, 0), 'book-'+k) for k in sorted(L_FIELDS)},
            'book_total_assets': amount(total, 'asset-total'),
            'book_total_liabilities_equity': amount(total, 'equity-total')}


def fixture():
    records = case(); ordinary = ordinary_calculate(records)
    settlement = record(ordinary)
    add(settlement, 'estimated_payments', '500')
    settlement['credit_election']['amount'] = '100'
    book = {'schema': BOOK_SCHEMA, 'tax_year': 2025, 'jurisdiction': 'US', 'form': '1120',
            'client_id': 'synthetic-corp', 'return_id': 'synthetic-return', 'revision_id': 'rev-2025',
            'scope_reviewed': True, 'book_snapshot_ref': 'books', 'applicability_ref': 'reviewed-scope',
            'mode': 'standalone_m1',
            'opening': balance({'1':100000,'16':20000,'22b':10000,'25':70000},100000),
            'closing': balance({'1':130000,'16':10000,'22b':10000,'25':110000},130000),
            'book_net_income': amount(45000,'book-income'),
            'adjustments': {k:[] for k in M_FIELDS},
            'return_line_28': amount('38400','reviewed-return-control'),
            'return_item_d': amount(130000,'return-assets'),
            'schedule_k_item_9': amount(0,'exempt-interest'), 'm3_part_i_line_11': None,
            'retained_earnings': {'scope_reviewed':True,'other_increases':[], 'other_decreases':[],
                'distributions': {'cash':[{'allocation_id':'cash-distribution','amount':amount(5000,'cash-distribution-doc')}],
                                  'stock':[],'property':[]}}}
    book['adjustments']['2'] = [{'allocation_id':'fed-tax','amount':amount('352.80','book-tax'), 'difference':'permanent'}]
    book['adjustments']['8other'] = [{'allocation_id':'timing','amount':amount('6952.80','tax-adjustment'),'difference':'temporary'}]
    records.update(reconciliation=book, settlement=settlement)
    trusted={k:digest(v) if k=='reconciliation' else canonical_digest(v) for k,v in records.items()}
    return {'schema':SCHEMA,'tax_year':2025,'client_id':'synthetic-corp','return_id':'synthetic-return',
            'revision_id':'rev-2025','records':records,'trusted':trusted}


def refresh(q, key):
    q['trusted'][key] = digest(q['records'][key]) if key=='reconciliation' else canonical_digest(q['records'][key])
    return q


def run(q): return calculate(q, digest(q))


class CorporateChainTests(unittest.TestCase):
    def test_bundled_example_settlement_binds_current_ordinary_digest(self):
        path=Path(__file__).resolve().parents[1]/'examples'/'1120-ordinary-return-chain-2025-synthetic.json'
        q=json.loads(path.read_text(encoding='utf-8'))
        records=q['records']
        ordinary=ordinary_calculate({k:records[k] for k in ('current','receipts','prior_interest','prior_charity','prior_nol')})
        self.assertEqual(records['settlement']['ordinary_digest'],canonical_digest(ordinary))

    def test_full_review_chain(self):
        r = run(fixture()); p = r['page1_line_candidates']
        self.assertEqual(p['28'],'38400.00');self.assertEqual(p['29a'],'36720.00');self.assertEqual(p['30'],'1680.00')
        self.assertEqual(p['31'],'352.80');self.assertEqual(p['33'],'500.00')
        self.assertEqual(p['36'],'147.20');self.assertEqual(p['37a'],'100.00');self.assertEqual(p['37b'],'47.20')
        self.assertEqual(r['schedule_m1']['10'],'38400.00')
        self.assertEqual(r['schedule_m2']['8'],'110000.00')
        self.assertTrue(r['component_reconciled'])
        self.assertEqual(r['schedule_l']['closing']['15'],'130000.00')
        self.assertEqual(r['schedule_j_line_candidates']['12'],'352.80')
        self.assertIn('8990', r['required_support_candidates'])
        for flag in ('can_finalize','can_file','can_efile'):self.assertIs(r[flag],False)

    def test_independent_line28_disagreement_blocks(self):
        q=fixture();q['records']['reconciliation']['return_line_28']['amount']='38400.01'
        with self.assertRaisesRegex(WorkpaperError,'line 28'):run(refresh(q,'reconciliation'))

    def test_m1_mismatch_visible_without_plug(self):
        q=fixture();q['records']['reconciliation']['adjustments']['8other'][0]['amount']['amount']='6952.81'
        r=run(refresh(q,'reconciliation'))
        self.assertFalse(r['component_reconciled'])
        self.assertEqual(r['schedule_m1']['10'],'38399.99')
        self.assertEqual(r['page1_line_candidates']['28'],'38400.00')
        self.assertIn('M1_RETURN_MISMATCH',{d['code'] for d in r['diagnostics']})

    def test_wrong_client_revision_return_rejected(self):
        for record_name, field in (('current','client_id'),('current','source_revision_id'),
                ('reconciliation','revision_id'),('reconciliation','return_id'),
                ('settlement','return_id'),('settlement','source_revision_id')):
            q=fixture();q['records'][record_name][field]='different'
            with self.subTest(record=record_name, field=field), self.assertRaises(WorkpaperError):
                run(refresh(q,record_name))

    def test_bad_source_digest_rejected(self):
        for key in fixture()['records']:
            q=fixture();q['trusted'][key]='0'*64
            with self.subTest(record=key),self.assertRaises(WorkpaperError):run(q)

    def test_no_missing_records_or_year_fallback(self):
        for key in fixture()['records']:
            q=fixture();del q['records'][key]
            with self.subTest(record=key),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q['tax_year']=2024
        with self.assertRaises(WorkpaperError):run(q)

    def test_root_digest_binds_return(self):
        q=fixture();h=digest(q);q['return_id']='changed'
        with self.assertRaises(WorkpaperError):calculate(q,h)

    def test_deterministic_and_no_mutation(self):
        q=fixture();old=copy.deepcopy(q);self.assertEqual(run(q),run(q));self.assertEqual(q,old)

    def test_actual_cli_dispatch(self):
        from taxora.__main__ import main
        q=fixture();root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            p=Path(tmp)/'synthetic.json';p.write_text(json.dumps(q),encoding='utf-8')
            out=io.StringIO();err=io.StringIO()
            args=['--corporate-return-chain',str(p),'--review-digest',digest(q)]
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(args),0)
            self.assertFalse(err.getvalue())
            self.assertEqual(json.loads(out.getvalue())['page1_line_candidates']['37b'],'47.20')
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args[:-2]),1)

if __name__=='__main__':unittest.main()
