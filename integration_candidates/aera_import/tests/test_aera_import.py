import dataclasses as dc
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from aera_import import (BookTarget, ImportRejected, Mapping, ReceiptStore, Row,
                         Scope, Snapshot, TaxDifference, prepare, reconcile)


def scope():
    return Scope('company-A', 'client-A', 'return-A', 2025, '2025-01-01',
                 '2025-12-31', '1120', 'accrual')


def snapshot():
    # opening: cash 100,000, debt 20,000, equity 80,000; income 60,000,
    # expense 40,000; ending cash 120,000. Values expressed as cents.
    rows = (Row('cash', 'asset', 10000000, 12000000, 'row1', ('s1',)),
            Row('debt', 'liability', -2000000, -2000000, 'row2'),
            Row('capital', 'equity', -8000000, -8000000, 'row3'),
            Row('sales', 'income', 0, -6000000, 'row4', ('s2',)),
            Row('wages', 'expense', 0, 3000000, 'row5'),
            Row('meals', 'expense', 0, 1000000, 'row6', ('s3',)))
    return Snapshot('company-A', 'snapshot-1', '2025-01-01', '2025-12-31',
                    'accrual', 'USD', 'adjusted_preclosing', rows)


def catalog():
    return (BookTarget('cash-book', 'asset', 1), BookTarget('debt-book', 'liability', -1),
            BookTarget('capital-book', 'equity', -1), BookTarget('sales-book', 'income', -1),
            BookTarget('expenses-book', 'expense', 1))


def mappings():
    return tuple(Mapping(a, t) for a, t in [('cash', 'cash-book'), ('debt', 'debt-book'),
                  ('capital', 'capital-book'), ('sales', 'sales-book'),
                  ('wages', 'expenses-book'), ('meals', 'expenses-book')])


def preview(s=None, sc=None, targets=None, maps=None):
    return prepare(sc or scope(), s or snapshot(), 'catalog-2025-v1',
                   targets if targets is not None else catalog(), maps if maps is not None else mappings())


def revised():
    s = snapshot()
    rows = tuple(dc.replace(r, ending_cents=r.ending_cents + (100 if r.account_id == 'cash' else -100))
                 if r.account_id in ('cash', 'sales') else r for r in s.rows)
    return dc.replace(s, snapshot_id='snapshot-2', rows=rows)


class SnapshotTests(unittest.TestCase):
    def test_json_round_trip_and_stable_hash(self):
        s = snapshot()
        restored = Snapshot.from_json(json.dumps(s.normalized()))
        self.assertEqual(restored.fingerprint, s.fingerprint)
        self.assertEqual(dc.replace(s, rows=tuple(reversed(s.rows))).fingerprint, s.fingerprint)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ImportRejected):
            Snapshot.from_json('{"rows":[],"rows":[]}')

    def test_unknown_schema_and_field(self):
        for key, value in [('schema_version', 2), ('surprise', 4)]:
            with self.subTest(key=key), self.assertRaises(ImportRejected):
                Snapshot.from_json(json.dumps({**snapshot().normalized(), key: value}))

    def test_float_bool_and_nan_rejected(self):
        for value in (1.25, True, float('nan')):
            d = snapshot().normalized()
            d['rows'][0]['ending_cents'] = value
            with self.subTest(value=value), self.assertRaises(ImportRejected):
                Snapshot.from_json(json.dumps(d))

    def test_malformed_payloads(self):
        for raw in ('null', '[]', '{', '{"rows":[1]}', '{"rows":[{"source_split_ids":"abc"}]}'):
            with self.subTest(raw=raw), self.assertRaises(ImportRejected):
                Snapshot.from_json(raw)

    def test_opening_and_ending_imbalance(self):
        s = snapshot()
        for field in ('opening_cents', 'ending_cents'):
            row = dc.replace(s.rows[0], **{field: getattr(s.rows[0], field) + 1})
            with self.subTest(field=field), self.assertRaises(ImportRejected):
                dc.replace(s, rows=(row,) + s.rows[1:])

    def test_duplicates_even_if_balanced(self):
        s = snapshot()
        zero = Row('cash', 'asset', 0, 0, 'unused')
        with self.assertRaises(ImportRejected):
            dc.replace(s, rows=s.rows + (zero,))
        with self.assertRaises(ImportRejected):
            dc.replace(s, rows=s.rows + (dc.replace(zero, account_id='new', source_row_id='row1'),))
        with self.assertRaises(ImportRejected):
            dc.replace(s, rows=s.rows + (dc.replace(zero, account_id='new', source_split_ids=('s1',)),))

    def test_unsupported_currency_and_closed_trial_balance(self):
        for kwargs in ({'currency': 'EUR'}, {'stage': 'postclosing'}, {'basis': 'unknown'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ImportRejected):
                dc.replace(snapshot(), **kwargs)

    def test_income_opening_not_zero(self):
        with self.assertRaises(ImportRejected):
            Row('sale', 'income', 1, 2, 'x')

    def test_unsupported_year_and_invalid_date(self):
        for kwargs in ({'tax_year': 2009}, {'period_start': '2025-02-30'}, {'period_end': '2027-01-01'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ImportRejected):
                dc.replace(scope(), **kwargs)

    def test_fiscal_short_year(self):
        sc = dc.replace(scope(), period_start='2025-10-01', period_end='2026-03-31')
        s = dc.replace(snapshot(), period_start=sc.period_start, period_end=sc.period_end)
        self.assertEqual(preview(s=s, sc=sc).scope.tax_year, 2025)

    def test_money_bound(self):
        for value in (10**15 + 1, False, '123'):
            with self.subTest(value=value), self.assertRaises(ImportRejected):
                Row('cash', 'asset', 0, value, 'x')


class MappingTests(unittest.TestCase):
    def test_totals_and_exact_book_income(self):
        p = preview()
        totals = {t.target_id: (t.opening_cents, t.ending_cents) for t in p.totals}
        self.assertEqual(totals['cash-book'], (10000000, 12000000))
        self.assertEqual(totals['debt-book'], (2000000, 2000000))
        self.assertEqual(totals['sales-book'], (0, 6000000))
        self.assertEqual(totals['expenses-book'], (0, 4000000))
        self.assertEqual(p.book_income_cents, 2000000)
        self.assertEqual(len(p.contributions), 6)
        self.assertEqual(next(c for c in p.contributions if c.account_id == 'sales').source_split_ids, ('s2',))

    def test_canonical_order(self):
        p = preview()
        other = preview(s=dc.replace(snapshot(), rows=tuple(reversed(snapshot().rows))),
                        targets=reversed(catalog()), maps=reversed(mappings()))
        self.assertEqual(p.fingerprint, other.fingerprint)

    def test_company_period_and_basis_mismatch(self):
        for sc in (dc.replace(scope(), company_id='other'), dc.replace(scope(), basis='cash'),
                   dc.replace(scope(), period_end='2025-11-30')):
            with self.subTest(sc=sc), self.assertRaises(ImportRejected):
                preview(sc=sc)

    def test_missing_mapping(self):
        with self.assertRaises(ImportRejected):
            preview(maps=mappings()[:-1])

    def test_unknown_account_mapping(self):
        with self.assertRaises(ImportRejected):
            preview(maps=mappings() + (Mapping('missing', 'cash-book'),))

    def test_duplicate_mapping(self):
        with self.assertRaises(ImportRejected):
            preview(maps=mappings() + (mappings()[0],))

    def test_wrong_kind_and_unknown_target(self):
        for t in ('expenses-book', 'unknown'):
            with self.subTest(t=t), self.assertRaises(ImportRejected):
                preview(maps=(Mapping('cash', t),) + mappings()[1:])

    def test_duplicate_target(self):
        with self.assertRaises(ImportRejected):
            preview(targets=catalog() + (catalog()[0],))

    def test_contra_balance_sign_preserved(self):
        s = snapshot()
        rows = tuple(dc.replace(r, ending_cents=r.ending_cents + 100000) if r.account_id == 'cash' else r
                     for r in s.rows) + (Row('accum-dep', 'asset', 0, -100000, 'r7'),)
        p = preview(s=dc.replace(s, rows=rows), targets=catalog() + (BookTarget('contra', 'asset', 1),),
                    maps=mappings() + (Mapping('accum-dep', 'contra'),))
        self.assertEqual(next(t for t in p.totals if t.target_id == 'contra').ending_cents, -100000)


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.store = ReceiptStore(self.db)
        self.p = preview()

    def accept(self, p=None, expected=None, replace=False, approved=None, store=None):
        p = p or self.p
        return (store or self.store).accept(p, approved_fingerprint=approved or p.fingerprint,
                                            reviewer_id='reviewer-1', expected_current=expected,
                                            allow_replacement=replace)

    def count(self, table):
        return self.db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]

    def test_idempotent_acceptance(self):
        first = self.accept()
        second = self.accept()
        self.assertTrue(first.active)
        self.assertFalse(first.replay)
        self.assertTrue(second.replay)
        self.assertEqual(self.count('bridge_receipts'), 1)
        self.assertEqual(self.count('bridge_sources'), 1)

    def test_approval_fingerprint_required(self):
        with self.assertRaises(ImportRejected):
            self.accept(approved='wrong')
        self.assertIsNone(self.store.current(scope()))

    def test_forged_totals_rejected(self):
        p = dc.replace(self.p, totals=())
        with self.assertRaises(ImportRejected):
            self.accept(p)

    def test_replacement_requires_current_and_explicit_approval(self):
        self.accept()
        p2 = preview(s=revised())
        with self.assertRaises(ImportRejected):
            self.accept(p2, replace=True)
        with self.assertRaises(ImportRejected):
            self.accept(p2, expected=self.p.fingerprint)
        self.assertEqual(self.store.current(scope()), self.p.fingerprint)
        self.assertEqual(self.count('bridge_receipts'), 1)
        r = self.accept(p2, expected=self.p.fingerprint, replace=True)
        self.assertEqual(r.supersedes, self.p.fingerprint)
        self.assertEqual(self.count('bridge_receipts'), 2)
        self.assertEqual(self.store.current(scope()), p2.fingerprint)

    def test_historical_retry_does_not_reactivate(self):
        self.accept()
        p2 = preview(s=revised())
        self.accept(p2, expected=self.p.fingerprint, replace=True)
        r = self.accept()
        self.assertTrue(r.replay)
        self.assertFalse(r.active)
        self.assertEqual(self.store.current(scope()), p2.fingerprint)

    def test_source_id_mutation_rejected(self):
        self.accept()
        p2 = preview(s=dc.replace(revised(), snapshot_id=snapshot().snapshot_id))
        with self.assertRaises(ImportRejected):
            self.accept(p2, expected=self.p.fingerprint, replace=True)
        self.assertEqual(self.count('bridge_sources'), 1)

    def test_same_snapshot_new_reviewed_mapping_allowed(self):
        self.accept()
        p2 = preview(targets=catalog() + (BookTarget('meal-book', 'expense', 1),),
                     maps=mappings()[:-1] + (Mapping('meals', 'meal-book'),))
        self.accept(p2, expected=self.p.fingerprint, replace=True)
        self.assertEqual(self.count('bridge_sources'), 1)
        self.assertEqual(self.count('bridge_receipts'), 2)

    def test_rebinding_existing_return_rejected(self):
        self.accept()
        p2 = preview(sc=dc.replace(scope(), client_id='other-client'))
        with self.assertRaises(ImportRejected):
            self.accept(p2)
        self.assertEqual(self.count('bridge_receipts'), 1)

    def test_rollback_on_storage_failure(self):
        self.db.execute("CREATE TRIGGER fail_receipt BEFORE INSERT ON bridge_receipts BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.accept()
        self.assertEqual(self.count('bridge_sources'), 0)
        self.assertEqual(self.count('bridge_return_scopes'), 0)
        self.assertIsNone(self.store.current(scope()))

    def test_two_connections_stale_preview(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'synthetic.db'
            db1, db2 = sqlite3.connect(path), sqlite3.connect(path)
            try:
                s1, s2 = ReceiptStore(db1), ReceiptStore(db2)
                self.accept(store=s1)
                p2 = preview(s=revised())
                with self.assertRaises(ImportRejected):
                    self.accept(p2, replace=True, store=s2)
                self.accept(p2, expected=self.p.fingerprint, replace=True, store=s2)
                self.assertEqual(s1.current(scope()), p2.fingerprint)
            finally:
                db1.close(); db2.close()
            with sqlite3.connect(path) as db3:
                self.assertEqual(ReceiptStore(db3).current(scope()), p2.fingerprint)
                self.assertEqual(db3.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            db3.close()

    def test_existing_transaction_rejected_without_commit(self):
        self.db.execute('BEGIN')
        with self.assertRaises(ImportRejected):
            self.accept()
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()

    def diff(self, **kwargs):
        return TaxDifference(**{**dict(adjustment_id='adj1', source_account_id='meals', evidence_id='ev1',
                classification='permanent', income_delta_cents=500000, reviewer_id='reviewer-1',
                import_fingerprint=self.p.fingerprint), **kwargs})

    def test_reconciliation_is_separate(self):
        self.accept()
        before = self.db.execute('SELECT payload FROM bridge_receipts').fetchone()[0]
        r = reconcile(self.p, self.store, [self.diff(), self.diff(adjustment_id='adj2', evidence_id='ev2',
                  classification='temporary', income_delta_cents=-300000, source_account_id='cash')])
        self.assertEqual((r.book_income_cents, r.permanent_delta_cents, r.temporary_delta_cents,
                          r.reconciled_income_cents), (2000000, 500000, -300000, 2200000))
        self.assertEqual(self.db.execute('SELECT payload FROM bridge_receipts').fetchone()[0], before)
        self.assertEqual(self.p.book_income_cents, 2000000)

    def test_unapproved_or_stale_reconciliation_rejected(self):
        with self.assertRaises(ImportRejected):
            reconcile(self.p, self.store, [self.diff()])
        self.accept()
        p2 = preview(s=revised())
        self.accept(p2, expected=self.p.fingerprint, replace=True)
        with self.assertRaises(ImportRejected):
            reconcile(self.p, self.store, [self.diff()])
        with self.assertRaises(ImportRejected):
            reconcile(p2, self.store, [self.diff()])

    def test_duplicate_difference_evidence_and_id(self):
        self.accept()
        for items in ([self.diff(), self.diff(evidence_id='ev2')],
                      [self.diff(), self.diff(adjustment_id='adj2')]):
            with self.subTest(items=items), self.assertRaises(ImportRejected):
                reconcile(self.p, self.store, items)

    def test_unknown_difference_account(self):
        self.accept()
        with self.assertRaises(ImportRejected):
            reconcile(self.p, self.store, [self.diff(source_account_id='unknown')])

    def test_invalid_difference_class_and_money(self):
        for kwargs in ({'classification': 'unknown'}, {'income_delta_cents': 0}, {'income_delta_cents': 1.2}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ImportRejected):
                self.diff(**kwargs)


if __name__ == '__main__':
    unittest.main()
