import sqlite3
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from client_years import ClientYearStore, ClientYearError, Conflict, Locked


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.store = ClientYearStore(self.db)
        self.client = self.store.create_client('SYN-002', 'individual')
        self.cid = self.client.client_id
        self.reviewer = str(uuid4())
        self.identity = {'legal_name': 'Synthetic Example', 'date_of_birth': '1990-05-01',
                         'taxpayer_id_ref': str(uuid4())}
        self.annual = {'income_cents': 1234567, 'expenses_cents': 87654,
                       'carryforwards': [{'origin_year': 2022, 'amount_cents': 50000}],
                       'filing_status': 'synthetic', 'dependents': ['fixture'],
                       'bank_details': {'token': 'fixture-only'}, 'tax_elections': ['fixture']}
        self.source = self.store.save_year(self.cid, 2024, expected_revision=None,
                                           identity=self.identity, annual=self.annual)

    def transfer(self, target, fields=('legal_name',), source=2024):
        p = self.store.preview_transfer(self.cid, source, target)
        return self.store.apply_transfer(self.cid, source, target,
            expected_source_revision=p.source_revision, expected_target_revision=p.target_revision,
            confirmed_fields=fields, reviewer_ref=self.reviewer)

    def test_permanent_id_and_sorting(self):
        other = self.store.create_client('SYN-001', 'corporation')
        self.assertEqual(str(UUID(self.cid)), self.cid)
        self.assertNotEqual(other.client_id, self.cid)
        self.assertEqual([c.code for c in self.store.list_clients()], ['SYN-001', 'SYN-002'])
        self.transfer(2023)
        self.assertEqual(self.store.get_year(self.cid, 2023).client_id, self.cid)

    def test_duplicate_code_rejected(self):
        with self.assertRaises(Conflict):
            self.store.create_client('SYN-002', 'corporation')

    def test_client_code_and_kind_validation(self):
        for code in ('', '../file', 'has space', 'lower', 'X' * 41, 'é'):
            with self.subTest(code=code), self.assertRaises(ClientYearError):
                self.store.create_client(code, 'individual')
        with self.assertRaises(ClientYearError):
            self.store.create_client('NEW', 'unknown')

    def test_backward_copy_identity_only(self):
        plan = self.store.preview_transfer(self.cid, 2024, 2023)
        self.assertEqual(plan.candidates, self.identity)
        self.assertNotIn(2023, self.store.list_years(self.cid))
        r = self.transfer(2023, tuple(self.identity))
        self.assertEqual(self.store.get_year(self.cid, 2023).identity, self.identity)
        self.assertEqual(self.store.get_year(self.cid, 2023).annual, {})
        self.assertEqual(self.store.get_year(self.cid, 2024).annual, self.annual)
        self.assertEqual(r.source_revision, 1)
        self.assertEqual(r.target_revision, 1)

    def test_forward_copy_does_not_assume_carryforward(self):
        self.transfer(2025, tuple(self.identity))
        self.assertEqual(self.store.get_year(self.cid, 2025).annual, {})

    def test_nonadjacent_year_copy(self):
        self.transfer(2010)
        self.transfer(2026)
        self.assertEqual(self.store.list_years(self.cid), (2010, 2024, 2026))

    def test_no_unconfirmed_field_copied(self):
        self.transfer(2023, ('date_of_birth',))
        self.assertEqual(self.store.get_year(self.cid, 2023).identity,
                         {'date_of_birth': '1990-05-01'})

    def test_existing_target_preserved(self):
        self.store.save_year(self.cid, 2023, expected_revision=None,
            identity={'legal_name': 'Earlier Fixture Name'}, annual={'income_cents': 111})
        p = self.store.preview_transfer(self.cid, 2024, 2023)
        self.assertNotIn('legal_name', p.candidates)
        self.assertIn('legal_name', p.excluded)
        self.transfer(2023, ('date_of_birth',))
        target = self.store.get_year(self.cid, 2023)
        self.assertEqual(target.identity['legal_name'], 'Earlier Fixture Name')
        self.assertEqual(target.annual, {'income_cents': 111})
        self.assertEqual(target.revision, 2)
        self.assertEqual(self.store.get_year(self.cid, 2023, 1).identity,
                         {'legal_name': 'Earlier Fixture Name'})

    def test_cannot_overwrite_existing_identity(self):
        self.transfer(2023)
        with self.assertRaises(Conflict):
            self.transfer(2023)
        self.assertEqual(self.store.get_year(self.cid, 2023).revision, 1)

    def test_reject_financial_or_unknown_field_selection(self):
        for fields in [('income_cents',), ('carryforwards',), ('filing_status',),
                       ('legal_name', 'legal_name'), (), 'legal_name', ('ssn',), None]:
            with self.subTest(fields=fields), self.assertRaises(ClientYearError):
                self.transfer(2023, fields)
        self.assertNotIn(2023, self.store.list_years(self.cid))

    def test_preview_mutation_does_not_change_actual_transfer(self):
        p = self.store.preview_transfer(self.cid, 2024, 2023)
        p.candidates['legal_name'] = 'Tampered fixture'
        self.store.apply_transfer(self.cid, 2024, 2023, expected_source_revision=p.source_revision,
            expected_target_revision=p.target_revision, confirmed_fields=['legal_name'],
            reviewer_ref=self.reviewer)
        self.assertEqual(self.store.get_year(self.cid, 2023).identity['legal_name'], self.identity['legal_name'])

    def test_stale_source_detected(self):
        p = self.store.preview_transfer(self.cid, 2024, 2023)
        self.store.save_year(self.cid, 2024, expected_revision=1,
            identity={'legal_name': 'Changed Fixture'}, annual=self.annual)
        with self.assertRaises(Conflict):
            self.store.apply_transfer(self.cid, 2024, 2023, expected_source_revision=p.source_revision,
                expected_target_revision=p.target_revision, confirmed_fields=['legal_name'],
                reviewer_ref=self.reviewer)
        self.assertNotIn(2023, self.store.list_years(self.cid))

    def test_stale_target_creation_detected(self):
        p = self.store.preview_transfer(self.cid, 2024, 2023)
        self.store.save_year(self.cid, 2023, expected_revision=None, identity={}, annual={'x': 1})
        with self.assertRaises(Conflict):
            self.store.apply_transfer(self.cid, 2024, 2023, expected_source_revision=p.source_revision,
                expected_target_revision=p.target_revision, confirmed_fields=['legal_name'],
                reviewer_ref=self.reviewer)
        self.assertEqual(self.store.get_year(self.cid, 2023).annual, {'x': 1})

    def test_stale_existing_target_edit_detected(self):
        t = self.store.save_year(self.cid, 2023, expected_revision=None, identity={}, annual={})
        p = self.store.preview_transfer(self.cid, 2024, 2023)
        self.store.save_year(self.cid, 2023, expected_revision=t.revision, identity={}, annual={'x': 2})
        with self.assertRaises(Conflict):
            self.store.apply_transfer(self.cid, 2024, 2023, expected_source_revision=p.source_revision,
                expected_target_revision=p.target_revision, confirmed_fields=['legal_name'],
                reviewer_ref=self.reviewer)

    def test_locked_target_blocks_save_and_transfer(self):
        self.transfer(2023)
        locked = self.store.lock_year(self.cid, 2023, expected_revision=1)
        self.assertTrue(locked.locked)
        with self.assertRaises(Locked):
            self.store.save_year(self.cid, 2023, expected_revision=2, identity={}, annual={})
        with self.assertRaises(Locked):
            self.transfer(2023, ('date_of_birth',))

    def test_locked_source_can_be_read_not_changed(self):
        self.store.lock_year(self.cid, 2024, expected_revision=1)
        r = self.transfer(2025)
        self.assertEqual(r.source_revision, 2)
        self.assertTrue(self.store.get_year(self.cid, 2024).locked)

    def test_year_validation(self):
        for year in (2009, 0, 10000, '2023', True, 2023.0, 2024):
            with self.subTest(year=year), self.assertRaises(ClientYearError):
                self.store.preview_transfer(self.cid, 2024, year)

    def test_birth_or_formation_after_target_blocks_all_copy(self):
        for kind, key in [('individual', 'date_of_birth'), ('corporation', 'formation_date')]:
            c = self.store.create_client('NEW-' + kind.upper(), kind)
            self.store.save_year(c.client_id, 2024, expected_revision=None,
                identity={'legal_name': 'New Fixture', key: '2024-06-01'}, annual={})
            with self.assertRaises(ClientYearError):
                self.store.preview_transfer(c.client_id, 2024, 2023)
            self.assertEqual(self.store.list_years(c.client_id), (2024,))

    def test_identity_validation(self):
        for identity in ({'ssn': 'synthetic'}, {'taxpayer_id_ref': '123'}, {'legal_name': ''},
                         {'formation_date': '2020-01-01'}, {'date_of_birth': '2024-02-30'},
                         {'date_of_birth': '20240101'}, {'date_of_birth': '2025-01-01'},
                         {'legal_name': 'a\nb'}):
            with self.subTest(identity=identity), self.assertRaises(ClientYearError):
                self.store.save_year(self.cid, 2024, expected_revision=1, identity=identity, annual={})
        self.assertEqual(self.store.get_year(self.cid, 2024).revision, 1)

    def test_exact_values_round_trip_and_reject_floats(self):
        annual = {'cents': 9007199254740993, 'decimal': '0.01', 'nested': [None, True, -100]}
        y = self.store.save_year(self.cid, 2024, expected_revision=1, identity=self.identity, annual=annual)
        self.assertEqual(y.annual, annual)
        for bad in ({'x': 1.2}, {'x': [float('nan')]}, {1: 1}):
            with self.assertRaises(ClientYearError):
                self.store.save_year(self.cid, 2024, expected_revision=2, identity=self.identity, annual=bad)
        self.assertEqual(self.store.get_year(self.cid, 2024).revision, 2)

    def test_client_isolation_and_no_cross_client_source(self):
        other = self.store.create_client('OTHER', 'individual')
        with self.assertRaises(ClientYearError):
            self.store.preview_transfer(other.client_id, 2024, 2023)
        self.assertEqual(self.store.list_years(other.client_id), ())
        self.assertEqual(self.store.transfer_receipts(other.client_id), ())

    def test_audit_history_retains_source_and_target_revision(self):
        r = self.transfer(2023)
        self.store.save_year(self.cid, 2024, expected_revision=1, identity={'legal_name': 'Changed'}, annual={})
        self.store.save_year(self.cid, 2023, expected_revision=1, identity={'legal_name': 'Corrected'}, annual={})
        self.assertEqual(self.store.transfer_receipts(self.cid), (r,))
        self.assertEqual(self.store.get_year(self.cid, 2024, r.source_revision).identity, self.identity)
        self.assertEqual(self.store.get_year(self.cid, 2023, r.target_revision).identity,
                         {'legal_name': self.identity['legal_name']})
        raw = self.db.execute('SELECT copied_fields_json, reviewer_ref FROM txcy_transfer').fetchone()
        self.assertEqual(raw, ('["legal_name"]', self.reviewer))

    def test_receipt_failure_rolls_back_new_snapshot(self):
        self.db.execute('''CREATE TRIGGER fail_receipt BEFORE INSERT ON txcy_transfer
                           BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END''')
        with self.assertRaises(sqlite3.IntegrityError):
            self.transfer(2023)
        self.assertNotIn(2023, self.store.list_years(self.cid))
        self.assertEqual(self.store.transfer_receipts(self.cid), ())

    def test_save_requires_current_revision(self):
        for revision in (None, 2, True, 0):
            with self.assertRaises(ClientYearError):
                self.store.save_year(self.cid, 2024, expected_revision=revision, identity={}, annual={})
        self.assertEqual(self.store.get_year(self.cid, 2024).revision, 1)

    def test_invalid_reviewer_cannot_commit(self):
        with self.assertRaises(ClientYearError):
            self.store.apply_transfer(self.cid, 2024, 2023, expected_source_revision=1,
                expected_target_revision=None, confirmed_fields=['legal_name'], reviewer_ref='not-authenticated')
        self.assertNotIn(2023, self.store.list_years(self.cid))

    def test_nested_transaction_rejected_without_rolling_back_host(self):
        self.db.execute('BEGIN')
        with self.assertRaises(ClientYearError):
            self.transfer(2023)
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()

    def test_repr_does_not_expose_values(self):
        self.assertNotIn(self.identity['legal_name'], repr(self.source))
        self.assertNotIn(self.identity['taxpayer_id_ref'], repr(self.store.preview_transfer(self.cid, 2024, 2023)))


class PersistentTests(unittest.TestCase):
    def test_explicit_autocommit_connection(self):
        # SQLite's explicit SQL COMMIT/ROLLBACK work even when the Python
        # connection has autocommit=True (Python 3.12+).
        kwargs = {'autocommit': True} if hasattr(sqlite3, 'LEGACY_TRANSACTION_CONTROL') else {'isolation_level': None}
        db = sqlite3.connect(':memory:', **kwargs)
        self.addCleanup(db.close)
        store = ClientYearStore(db)
        c = store.create_client('SYN-AUTO', 'individual')
        store.save_year(c.client_id, 2024, expected_revision=None, identity={'legal_name': 'Fixture'}, annual={})
        p = store.preview_transfer(c.client_id, 2024, 2025)
        store.apply_transfer(c.client_id, 2024, 2025, expected_source_revision=p.source_revision,
            expected_target_revision=p.target_revision, confirmed_fields=['legal_name'], reviewer_ref=str(uuid4()))
        self.assertFalse(db.in_transaction)
        with self.assertRaises(Conflict):
            store.create_client('SYN-AUTO', 'individual')
        self.assertFalse(db.in_transaction)
        self.assertEqual(store.list_years(c.client_id), (2024, 2025))

    def test_reopen_and_competing_connections(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'synthetic.aera-not-real.taxora'
            a = sqlite3.connect(path)
            b = sqlite3.connect(path)
            try:
                one, two = ClientYearStore(a), ClientYearStore(b)
                c = one.create_client('SYN-1', 'corporation')
                one.save_year(c.client_id, 2024, expected_revision=None,
                              identity={'legal_name': 'Fixture LLC', 'formation_date': '2011-01-01'}, annual={})
                p = two.preview_transfer(c.client_id, 2024, 2023)
                one.save_year(c.client_id, 2023, expected_revision=None, identity={}, annual={'x': 3})
                with self.assertRaises(Conflict):
                    two.apply_transfer(c.client_id, 2024, 2023, expected_source_revision=p.source_revision,
                        expected_target_revision=p.target_revision, confirmed_fields=['legal_name'], reviewer_ref=str(uuid4()))
                p = two.preview_transfer(c.client_id, 2024, 2023)
                r = two.apply_transfer(c.client_id, 2024, 2023, expected_source_revision=p.source_revision,
                    expected_target_revision=p.target_revision, confirmed_fields=['legal_name'], reviewer_ref=str(uuid4()))
                self.assertEqual(one.get_year(c.client_id, 2023).annual, {'x': 3})
            finally:
                a.close(); b.close()
            self.assertEqual([f.name for f in Path(d).iterdir()], [path.name])
            with sqlite3.connect(path) as reopened:
                store = ClientYearStore(reopened)
                self.assertEqual(store.client(c.client_id), c)
                self.assertEqual(store.transfer_receipts(c.client_id), (r,))
                self.assertEqual(store.get_year(c.client_id, 2023).revision, 2)
                self.assertEqual(reopened.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
                self.assertEqual(reopened.execute('PRAGMA foreign_key_check').fetchall(), [])
            reopened.close()


if __name__ == '__main__':
    unittest.main()
