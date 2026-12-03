import sys
import unittest
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from taxora._k1_links import (Key, Source, Destination, Approval, LinkError,
                      approve, transfer, check_current, reconcile_allocations)


def source(owner='owner_one', form='1065', rev=1, doc='doc_one', **kw):
    fields = kw.pop('fields', (('1', 123456, 'evidence_one'),
                              ('5' if form == '1065' else '4', 1200, 'evidence_two')))
    return Source(Key('issuer_one', owner, form, 2025), 'business_return',
                  doc, rev, fields, **kw)


def dest():
    return Destination('personal_return', ('owner_one', 'owner_two'), 2025)


def apply(d, s, **kw):
    return transfer(d, s, approve(d, s, 'reviewer_one', **kw),
                    current_source_fingerprint=s.fingerprint)


class SourceTests(unittest.TestCase):
    def test_year_not_inferred(self):
        for year in (2009, 2024, 2026, True, '2025'):
            with self.subTest(year=year), self.assertRaisesRegex(LinkError, 'UNSUPPORTED_YEAR'):
                Key('issuer_one', 'owner_one', '1065', year)

    def test_form_not_inferred(self):
        with self.assertRaisesRegex(LinkError, 'UNSUPPORTED_FORM'):
            Key('issuer_one', 'owner_one', '1041', 2025)

    def test_opaque_identity(self):
        with self.assertRaisesRegex(LinkError, 'INVALID_OPAQUE_ID'):
            Key('123456789', 'owner_one', '1065', 2025)

    def test_canonical_storage_uuid_identifiers(self):
        owner="00000000-0000-4000-8000-000000000001"
        issuer="10000000-0000-4000-8000-000000000002"
        rid="20000000-0000-4000-8000-000000000003"
        k=Key(issuer,owner,"1065",2025)
        s=Source(k,"30000000-0000-4000-8000-000000000004","doc_one",1,
                 (("1",100,"evidence_one"),))
        d=Destination(rid,(owner,),2025)
        self.assertEqual(apply(d,s).entries[0].source.key,k)
        for bad in ("123456789","123-45-6789","12-3456789",
                    "00000000-0000-4000-0000-000000000001",
                    "00000000-0000-0000-8000-000000000001"):
            with self.subTest(bad=bad),self.assertRaisesRegex(LinkError,"INVALID_OPAQUE_ID"):
                Key(bad,owner,"1065",2025)
    def test_self_link(self):
        with self.assertRaisesRegex(LinkError, 'SELF_LINK'):
            Key('owner_one', 'owner_one', '1065', 2025)

    def test_fiscal_rejected(self):
        with self.assertRaisesRegex(LinkError, 'UNSUPPORTED_FISCAL'):
            source(calendar_year=False)

    def test_nonindividual_rejected(self):
        with self.assertRaisesRegex(LinkError, 'UNSUPPORTED_OWNER'):
            source(owner_type='trust')

    def test_no_float_bool_or_string(self):
        for amount in (1.0, True, '100', 10**19):
            with self.subTest(amount=amount), self.assertRaisesRegex(LinkError, 'INVALID_CENTS'):
                source(fields=(('1', amount, 'evidence_one'),))

    def test_duplicate_box(self):
        with self.assertRaisesRegex(LinkError, 'DUPLICATE_BOX'):
            source(fields=(('1', 1, 'evidence_one'), ('1', 2, 'evidence_two')))

    def test_empty_document(self):
        with self.assertRaisesRegex(LinkError, 'MISSING_FIELDS'):
            source(fields=())

    def test_negative_interest_rejected(self):
        with self.assertRaisesRegex(LinkError, 'NEGATIVE_INCOME_BOX'):
            source(fields=(('5', -1, 'evidence_one'),))

    def test_qualified_subset_both_forms(self):
        for form, ordinary, qualified in [('1065','6a','6b'), ('1120S','5a','5b')]:
            with self.subTest(form=form), self.assertRaisesRegex(LinkError, 'QUALIFIED_DIVIDENDS_NOT_SUBSET'):
                source(form=form, fields=((ordinary, 100, 'evidence_one'),
                                          (qualified, 101, 'evidence_two')))

    def test_guaranteed_total(self):
        s = source(fields=(('4a', 1200, 'evidence_one'), ('4b', 300, 'evidence_two'),
                           ('4c', 1500, 'evidence_three')))
        rows = apply(dest(), s).entries[0].lines
        self.assertEqual([(r.category, r.amount_cents) for r in rows],
                         [('guaranteed_services',1200),('guaranteed_capital',300),('guaranteed_total',1500)])
        with self.assertRaisesRegex(LinkError, 'GUARANTEED_TOTAL_MISMATCH'):
            replace(s, fields=s.fields[:2] + (('4c', 1499, 'evidence_three'),))

    def test_fingerprint_order_independent(self):
        s = source(statements=('stmt_one','stmt_two'))
        self.assertEqual(s.fingerprint, replace(s, fields=s.fields[::-1], statements=s.statements[::-1]).fingerprint)
        self.assertNotEqual(s.fingerprint, replace(s, revision=2).fingerprint)
        self.assertNotEqual(s.fingerprint, replace(s, statements=('stmt_one',)).fingerprint)


class TransferTests(unittest.TestCase):
    def test_exact_and_immutable(self):
        d = dest(); s = source(fields=(('1', -123456, 'evidence_one'), ('2', None, 'evidence_two'),
            ('3', 0, 'evidence_three'), ('20:ZZ', 42, 'evidence_four')), statements=('stmt_one',))
        result = apply(d, s)
        self.assertEqual(d.entries, ())
        self.assertEqual(result.revision, 2)
        entry = result.entries[0]
        self.assertEqual([r.amount_cents for r in entry.lines], [-123456, None, 42, 0])
        self.assertEqual(entry.lines[2].category, 'unsupported_box')
        self.assertEqual(entry.source.statements, ('stmt_one',))
        self.assertTrue(entry.needs_special_review)
        self.assertEqual(entry.disposition, 'reviewed_source_only')

    def test_form_specific_mapping(self):
        for form, interest in [('1065','5'), ('1120S','4')]:
            d = apply(dest(), source(form=form))
            self.assertEqual([(x.box,x.category,x.amount_cents) for x in d.entries[0].lines],
                             [('1','ordinary_business',123456),(interest,'interest',1200)])

    def test_two_owners_joint_return(self):
        d = apply(dest(), source())
        d = apply(d, source(owner='owner_two', doc='doc_two'))
        self.assertEqual(len(d.entries), 2)
        self.assertEqual(d.revision, 3)

    def test_wrong_owner(self):
        with self.assertRaisesRegex(LinkError, 'WRONG_DESTINATION'):
            apply(dest(), source(owner='owner_three'))

    def test_wrong_return(self):
        with self.assertRaisesRegex(LinkError, 'SELF_RETURN_LINK'):
            apply(dest(), replace(source(), return_id='personal_return'))

    def test_idempotent_repeat(self):
        s = source(); d = apply(dest(), s)
        self.assertIs(apply(d, s), d)

    def test_no_unapproved_import(self):
        s = source()
        with self.assertRaisesRegex(LinkError, 'MISSING_APPROVAL'):
            transfer(dest(), s, None, current_source_fingerprint=s.fingerprint)

    def test_stale_approval(self):
        s = source(); d = dest(); a = approve(d,s,'reviewer_one')
        d = apply(d,source(owner='owner_two',doc='doc_two'))
        with self.assertRaisesRegex(LinkError, 'STALE_APPROVAL'):
            transfer(d,s,a,current_source_fingerprint=s.fingerprint)

    def test_changed_source_after_review(self):
        d = dest(); s = source(); a = approve(d,s,'reviewer_one'); amended = replace(s, revision=2)
        with self.assertRaisesRegex(LinkError, 'STALE_SOURCE'):
            transfer(d,s,a,current_source_fingerprint=amended.fingerprint)
        with self.assertRaisesRegex(LinkError, 'STALE_APPROVAL'):
            transfer(d,amended,a,current_source_fingerprint=amended.fingerprint)

    def test_destination_approval_binding(self):
        d = dest(); s = source(); a = approve(d,s,'reviewer_one')
        with self.assertRaisesRegex(LinkError, 'STALE_APPROVAL'):
            transfer(replace(d,return_id='another_return'),s,a,current_source_fingerprint=s.fingerprint)

    def test_amendment_requires_replacement(self):
        s = source(); d = apply(dest(),s)
        amended = replace(s,revision=2,fields=(('1', 900, 'evidence_new'),))
        with self.assertRaisesRegex(LinkError,'EXPLICIT_REPLACEMENT_REQUIRED'):
            apply(d,amended)
        new = apply(d,amended,replace_existing=True)
        self.assertEqual(len(new.entries),1)
        self.assertEqual(new.entries[0].lines[0].amount_cents,900)
        self.assertEqual(d.entries[0].lines[0].amount_cents,123456)

    def test_amendment_cannot_rollback(self):
        d = apply(dest(),source(rev=2))
        with self.assertRaisesRegex(LinkError,'NONINCREASING_SOURCE_REVISION'):
            apply(d,source(),replace_existing=True)

    def test_external_duplicate_blocked(self):
        d = apply(dest(),source(origin='external'))
        with self.assertRaisesRegex(LinkError,'SOURCE_IDENTITY_CONFLICT'):
            apply(d,source(doc='doc_linked'),replace_existing=True)

    def test_document_reused_for_other_owner(self):
        d = apply(dest(),source())
        with self.assertRaisesRegex(LinkError,'DOCUMENT_ALREADY_LINKED'):
            apply(d,source(owner='owner_two'))

    def test_tampered_entry_rejected(self):
        d = apply(dest(),source())
        with self.assertRaisesRegex(LinkError,'INVALID_WORKPAPER'):
            replace(d,entries=(replace(d.entries[0],lines=()),))

    def test_review_status(self):
        s = source(); d = apply(dest(),s)
        self.assertEqual(check_current(d,[s]),())
        s2 = source(owner='owner_two',doc='doc_two')
        issues = check_current(d,[replace(s,revision=2),s2])
        self.assertEqual([code for code,_ in issues],['SOURCE_CHANGED','SOURCE_NOT_TRANSFERRED'])
        self.assertEqual(check_current(d,[]),(('SOURCE_REMOVED',s.key),))

    def test_roster_duplicate(self):
        s=source()
        with self.assertRaisesRegex(LinkError,'DUPLICATE_EXPECTED_SOURCE'):
            check_current(dest(),[s,s])


class ReconcileTests(unittest.TestCase):
    def batch(self):
        return [source(fields=(('1', 600001,'evidence_one'),('5', 0,'evidence_two'))),
                source(owner='owner_two',doc='doc_two',fields=(('1',399999,'evidence_three'),('5', 51,'evidence_four')))]

    def check(self, sources, totals=None, owners=('owner_one','owner_two')):
        return reconcile_allocations('issuer_one','1065',2025,owners,sources,
                                     {'1':1000000,'5':51} if totals is None else totals)

    def test_exact_independent_totals(self):
        self.assertEqual(self.check(self.batch()),())
        self.assertEqual(self.check(self.batch(),{'1':999999,'5':50}),
                         (('1',999999,1000000),('5',50,51)))

    def test_missing_owner(self):
        with self.assertRaisesRegex(LinkError,'INCOMPLETE_OWNER_ROSTER'):
            self.check(self.batch()[:1])

    def test_duplicate_owner(self):
        s = self.batch()[0]
        with self.assertRaisesRegex(LinkError,'INVALID_OWNER_ALLOCATION'):
            self.check([s,replace(s,document_id='doc_two')])

    def test_duplicate_document(self):
        a,b = self.batch()
        with self.assertRaisesRegex(LinkError,'DUPLICATE_SOURCE'):
            self.check([a,replace(b,document_id=a.document_id)])

    def test_mixed_revision(self):
        a,b = self.batch()
        with self.assertRaisesRegex(LinkError,'MIXED_ISSUER_REVISION'):
            self.check([a,replace(b,revision=2)])

    def test_blank_not_zero(self):
        a,b = self.batch()
        with self.assertRaisesRegex(LinkError,'MISSING_ALLOCATION_AMOUNT'):
            self.check([replace(a,fields=(a.fields[0],('5',None,'evidence_two'))),b])

    def test_no_external_allocation(self):
        a,b = self.batch()
        with self.assertRaisesRegex(LinkError,'NOT_ISSUER_ALLOCATION'):
            self.check([a,replace(b,origin='external')])

    def test_unsupported_box(self):
        with self.assertRaisesRegex(LinkError,'UNSUPPORTED_RECONCILIATION_BOX'):
            self.check(self.batch(),{'20:ZZ':1})

    def test_signed_allocations(self):
        a,b = self.batch()
        a=replace(a,fields=(('1',-700,'evidence_one'),)); b=replace(b,fields=(('1',-300,'evidence_two'),))
        self.assertEqual(self.check([a,b],{'1':-1000}),())


if __name__ == '__main__':
    unittest.main()
