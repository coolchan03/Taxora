import hashlib
import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from document_intake import (
    FIELDS, Evidence, Existing, IntakeError, LocalPolicy, Review, Source, Token,
    money_cents, ollama_request, paddle_evidence, parse_selection,
    propose_with_ollama, review_draft,
)

# Deliberately synthetic reserved-format identifiers, not actual taxpayer data.
SSN = '000-00-0001'
EIN = '00-0000002'
KEY = b'synthetic-only-key-not-for-production' * 2


def fixture(changes=None, scores=None, missing=(), original=b'synthetic original',
            crop=b'synthetic crop', region=(0, 0, 500, 500)):
    values = dict(zip(FIELDS, ['W-2', '2025', SSN, EIN, '12,345.67', '101.05',
                               '12000.00', '744.00', '12000.00', '174.00']))
    values.update(changes or {})
    source = Source.from_bytes(original, crop, 1, region, 500, 500)
    tokens = tuple(Token('t' + str(i), values[k], (5, i*20+1, 150, i*20+18),
                         (scores or {}).get(k, .98)) for i, k in enumerate(FIELDS)
                   if k not in missing)
    ev = Evidence(source, tokens)
    selection = {k: None if k in missing else 't' + str(i) for i, k in enumerate(FIELDS)}
    proposal = parse_selection(ev, json.dumps(selection))
    rev = Review(proposal.digest, 'reviewer-1', 'client-1', 2025, FIELDS,
                 confirmed_blank=tuple(k for k in FIELDS[4:] if k in missing),
                 low_confidence_checked=tuple(k for k in FIELDS if k not in missing
                                              and (scores or {}).get(k, .98) < .85),
                 original_image_checked=True, single_ordinary_w2_checked=True)
    return ev, selection, proposal, rev


def approve(proposal, rev, **kwargs):
    args = dict(client_id='client-1', expected_ssn=SSN, expected_year=2025,
                duplicate_secret=KEY, existing=Existing())
    args.update(kwargs)
    return review_draft(proposal, rev, **args)


class EvidenceTests(unittest.TestCase):
    def test_source_hashes_and_coordinates(self):
        ev, *_ = fixture()
        self.assertEqual(ev.source.original_sha256, hashlib.sha256(b'synthetic original').hexdigest())
        self.assertEqual(ev.source.page, 1)
        self.assertEqual(ev.source.region, (0, 0, 500, 500))
        self.assertEqual(ev.source.crop_sha256, hashlib.sha256(b'synthetic crop').hexdigest())

    def test_source_rejects_invalid_coordinates_and_hashes(self):
        ev, *_ = fixture()
        for changes in ({'page': 0}, {'page': True}, {'width': 0},
                        {'region': (1, 1, 1, 5)}, {'original_sha256': 'fake'}):
            with self.subTest(changes=changes), self.assertRaises(IntakeError):
                replace(ev.source, **changes)

    def test_paddle_json_adapter(self):
        ev, *_ = fixture()
        data = {'res': {'page_index': None, 'rec_texts': ['W-2', '', '2025'],
                        'rec_scores': [.99, .01, .98],
                        'rec_boxes': [[0, 0, 50, 10], [0, 10, 50, 20], [0, 20, 50, 30]]}}
        result = paddle_evidence(ev.source, data)
        self.assertEqual([t.id for t in result.tokens], ['t0', 't2'])
        self.assertEqual(result.tokens[1].text, '2025')
        self.assertEqual(result.tokens[1].box, (0, 20, 50, 30))

    def test_paddle_rejects_multiform_pdf_and_misaligned_arrays(self):
        ev, *_ = fixture()
        data = {'rec_texts': ['W-2'], 'rec_scores': [.99], 'rec_boxes': [[0, 0, 5, 5]]}
        for changes in ({'page_index': 0}, {'rec_scores': []}, {'rec_boxes': []},
                        {'rec_texts': []}, {'rec_texts': 'W-2'}):
            with self.subTest(changes=changes), self.assertRaises(IntakeError):
                paddle_evidence(ev.source, {**data, **changes})

    def test_bad_tokens_and_crop_bounds(self):
        ev, *_ = fixture()
        token = ev.tokens[0]
        for changes in ({'confidence': float('nan')}, {'confidence': 2},
                        {'confidence': True}, {'text': '\n'}, {'text': ''},
                        {'id': '../unsafe'}, {'box': (0, 0, 0, 1)}):
            with self.subTest(changes=changes), self.assertRaises(IntakeError):
                replace(token, **changes)
        with self.assertRaisesRegex(IntakeError, 'token_outside_crop'):
            Evidence(ev.source, (replace(token, box=(0, 0, 501, 1)),))
        with self.assertRaisesRegex(IntakeError, 'duplicate_token'):
            Evidence(ev.source, (token, token))

    def test_digest_changes_with_token_text_geometry_and_confidence(self):
        ev, *_ = fixture()
        for change in ({'text': 'W-2c'}, {'box': (6, 1, 150, 18)}, {'confidence': .5}):
            modified = Evidence(ev.source, (replace(ev.tokens[0], **change), *ev.tokens[1:]))
            self.assertNotEqual(ev.digest, modified.digest)

    def test_repr_does_not_show_sensitive_fields(self):
        ev, _, proposal, rev = fixture()
        draft = approve(proposal, rev)
        for obj in (ev, ev.tokens[2], proposal, rev, draft):
            self.assertNotIn(SSN, repr(obj))
            self.assertNotIn(EIN, repr(obj))
            self.assertNotIn('000000002', repr(obj))


class MoneyTests(unittest.TestCase):
    def test_exact_values(self):
        for text, cents in [('0.00', 0), ('0.01', 1), ('12,345.67', 1234567),
                            ('999999999999.99', 99999999999999), ('1,000,000.01', 100000001)]:
            self.assertEqual(money_cents(text), cents)

    def test_ambiguous_or_invalid_values(self):
        for text in ['1.0', '1', '-1.00', '1e3', 'NaN', '1,00.00', '$1.00',
                     'O.00', '1.001', ' 1.00', '1.00 ', '01.00', '１２.００', 1.0]:
            with self.subTest(text=text), self.assertRaises(IntakeError):
                money_cents(text)


class ProposalTests(unittest.TestCase):
    def test_model_cannot_invent_value_or_reuse_token(self):
        ev, selection, *_ = fixture()
        for value in ('not-a-token', 1234, {'amount': 0}, selection['2']):
            with self.subTest(value=value), self.assertRaises(IntakeError):
                parse_selection(ev, json.dumps({**selection, '1': value}))

    def test_strict_json_keys_and_shape(self):
        ev, selection, *_ = fixture()
        invalid = [json.dumps({**selection, 'extra': 't0'}), '[]', '{}',
                   json.dumps(selection)[:-1] + ',"1":"t4"}', 'null', '{"1":NaN}',
                   'x'*65537, '{']
        for raw in invalid:
            with self.subTest(raw=raw[:80]), self.assertRaises(IntakeError):
                parse_selection(ev, raw)

    def test_selection_requires_exact_form_fields(self):
        ev, selection, *_ = fixture()
        del selection['6']
        with self.assertRaisesRegex(IntakeError, 'invalid_selection_fields'):
            parse_selection(ev, json.dumps(selection))


class ReviewTests(unittest.TestCase):
    def test_approved_partial_draft_exact_values_and_source_trace(self):
        ev, _, prop, rev = fixture()
        draft = approve(prop, rev)
        self.assertEqual(dict(draft.amounts), {'1': 1234567, '2': 10105, '3': 1200000,
                                             '4': 74400, '5': 1200000, '6': 17400})
        self.assertEqual(draft.source, ev.source)
        self.assertEqual(draft.employer_ein, '000000002')
        self.assertEqual(draft.tax_year, 2025)
        self.assertEqual(draft.proposal_digest, prop.digest)
        self.assertEqual(draft.evidence_locations[4], ('1', 't4', ev.tokens[4].box))
        self.assertFalse(hasattr(draft, 'ssn'))

    def test_reject_wrong_year_and_unsupported_year(self):
        _, _, prop, rev = fixture(changes={'year': '2024'})
        with self.assertRaisesRegex(IntakeError, 'year_mismatch'):
            approve(prop, rev)
        with self.assertRaisesRegex(IntakeError, 'unsupported_year'):
            approve(prop, rev, expected_year=2024)

    def test_reject_corrected_or_territory_form(self):
        for form in ['W-2c', 'W-2GU', 'W-2AS', '1099-NEC']:
            _, _, prop, rev = fixture(changes={'form': form})
            with self.assertRaisesRegex(IntakeError, 'unsupported_form'):
                approve(prop, rev)

    def test_missing_identity_evidence(self):
        for name in FIELDS[:4]:
            _, _, prop, rev = fixture(missing=(name,))
            with self.assertRaisesRegex(IntakeError, 'missing_identity_evidence'):
                approve(prop, rev)

    def test_full_ssn_mismatch_and_ein_validation(self):
        _, _, prop, rev = fixture(changes={'a': '000-00-0003'})
        with self.assertRaisesRegex(IntakeError, 'identity_mismatch'):
            approve(prop, rev)
        _, _, prop, rev = fixture(changes={'b': 'Applied For'})
        with self.assertRaisesRegex(IntakeError, 'invalid_employer_ein'):
            approve(prop, rev)

    def test_masked_ssn_requires_independent_confirmation(self):
        for text in ['***-**-0001', 'XXX-XX-0001', '*****0001']:
            _, _, prop, rev = fixture(changes={'a': text})
            with self.assertRaisesRegex(IntakeError, 'masked_identity_review_required'):
                approve(prop, rev)
            self.assertEqual(approve(prop, replace(rev, identity_independently_checked=True)).client_id,
                             'client-1')
        _, _, prop, rev = fixture(changes={'a': 'XXX-XX-0003'})
        with self.assertRaisesRegex(IntakeError, 'identity_mismatch'):
            approve(prop, replace(rev, identity_independently_checked=True))

    def test_blank_is_not_zero_and_needs_review(self):
        _, _, prop, rev = fixture(changes={'2': '0.00'}, missing=('1', '3'))
        with self.assertRaisesRegex(IntakeError, 'blank_review_required'):
            approve(prop, replace(rev, confirmed_blank=()))
        values = dict(approve(prop, rev).amounts)
        self.assertIsNone(values['1'])
        self.assertIsNone(values['3'])
        self.assertEqual(values['2'], 0)

    def test_low_confidence_requires_review(self):
        _, _, prop, rev = fixture(scores={'1': .3, 'a': .84, '2': .85})
        with self.assertRaisesRegex(IntakeError, 'low_confidence_review_required'):
            approve(prop, replace(rev, low_confidence_checked=()))
        self.assertEqual(dict(approve(prop, rev).amounts)['1'], 1234567)

    def test_review_required_and_stale_digest(self):
        _, _, prop, rev = fixture()
        for change in ({'original_image_checked': False}, {'single_ordinary_w2_checked': False},
                       {'checked_fields': FIELDS[:-1]}, {'proposal_digest': 'wrong'},
                       {'reviewer_id': ''}):
            with self.subTest(change=change), self.assertRaises(IntakeError):
                approve(prop, replace(rev, **change))
        _, _, new, _ = fixture(changes={'1': '9.99'})
        with self.assertRaisesRegex(IntakeError, 'stale_review'):
            approve(new, rev)

    def test_review_bound_to_client_and_tax_year(self):
        _, _, prop, rev = fixture()
        with self.assertRaisesRegex(IntakeError, 'review_scope_mismatch'):
            approve(prop, rev, client_id='other-client')
        with self.assertRaisesRegex(IntakeError, 'review_scope_mismatch'):
            approve(prop, replace(rev, tax_year=2024))

    def test_review_does_not_override_bad_amount(self):
        _, _, prop, rev = fixture(changes={'1': 'I234.00'})
        with self.assertRaisesRegex(IntakeError, 'invalid_money'):
            approve(prop, rev)

    def test_duplicate_key_secret_and_scope(self):
        _, _, prop, rev = fixture()
        with self.assertRaisesRegex(IntakeError, 'invalid_duplicate_key'):
            approve(prop, rev, duplicate_secret=b'short')
        a = approve(prop, rev)
        b = approve(prop, rev, duplicate_secret=b'x'*32)
        self.assertNotEqual(a.semantic_key, b.semantic_key)
        self.assertNotEqual(a.employer_key, b.employer_key)
        self.assertNotEqual(a.source_key, b.source_key)

    def test_duplicate_original_region_and_crop(self):
        _, _, prop, rev = fixture()
        first = approve(prop, rev)
        prior = Existing(source_keys=frozenset([first.source_key]), crop_keys=frozenset([first.crop_key]))
        for original, crop in [(b'synthetic original', b'rerendered'), (b'new original', b'synthetic crop')]:
            _, _, p2, r2 = fixture(original=original, crop=crop)
            with self.assertRaisesRegex(IntakeError, 'duplicate_source'):
                approve(p2, r2, existing=prior)

    def test_duplicate_same_values_different_scan(self):
        _, _, prop, rev = fixture()
        first = approve(prop, rev)
        _, _, p2, r2 = fixture(original=b'different scan', crop=b'different crop')
        prior = Existing(semantic_keys=frozenset([first.semantic_key]))
        with self.assertRaisesRegex(IntakeError, 'possible_identical_w2'):
            approve(p2, replace(r2, same_employer_reviewed=True), existing=prior)

    def test_same_employer_different_values_requires_review(self):
        _, _, prop, rev = fixture()
        first = approve(prop, rev)
        _, _, p2, r2 = fixture(changes={'1': '999.99'}, original=b'other original', crop=b'other crop')
        prior = Existing(employer_keys=frozenset([first.employer_key]))
        with self.assertRaisesRegex(IntakeError, 'same_employer_review_required'):
            approve(p2, r2, existing=prior)
        second = approve(p2, replace(r2, same_employer_reviewed=True), existing=prior)
        self.assertNotEqual(first.semantic_key, second.semantic_key)
        self.assertEqual(first.employer_key, second.employer_key)

    def test_errors_do_not_echo_values(self):
        _, _, prop, rev = fixture(changes={'a': '000-00-0003'})
        try:
            approve(prop, rev)
        except IntakeError as exc:
            self.assertEqual(str(exc), 'identity_mismatch')
        else:
            self.fail('expected identity mismatch')


class OllamaTests(unittest.TestCase):
    def test_request_uses_structured_token_selection_and_no_tools(self):
        ev, *_ = fixture()
        request = ollama_request(ev, 'local-test:1b')
        self.assertFalse(request['stream'])
        self.assertEqual(request['format']['required'], list(FIELDS))
        self.assertFalse(request['format']['additionalProperties'])
        self.assertNotIn('tools', request)
        self.assertEqual(request['messages'][0]['role'], 'system')
        self.assertEqual(request['messages'][1]['role'], 'user')

    @patch('document_intake.http.client.HTTPConnection')
    def test_default_disabled_and_egress_required(self, connection):
        ev, *_ = fixture()
        for policy in (LocalPolicy(), LocalPolicy(('local-test:1b',), True, False),
                       LocalPolicy(('other',), True, True)):
            with self.assertRaisesRegex(IntakeError, 'local_inference_not_authorized'):
                propose_with_ollama(ev, 'local-test:1b', policy)
        connection.assert_not_called()

    @patch('document_intake.http.client.HTTPConnection')
    def test_cloud_model_rejected_even_if_allowlisted(self, connection):
        ev, *_ = fixture()
        with self.assertRaisesRegex(IntakeError, 'invalid_local_model'):
            propose_with_ollama(ev, 'example:cloud', LocalPolicy(('example:cloud',), True, True))
        connection.assert_not_called()

    @patch('document_intake.http.client.HTTPConnection')
    def test_mocked_loopback_request_and_response(self, connection):
        ev, selection, prop, _ = fixture()
        conn = connection.return_value
        resp = conn.getresponse.return_value
        resp.status = 200
        resp.read.return_value = json.dumps({'done': True, 'message': {
            'role': 'assistant', 'content': json.dumps(selection)}}).encode()
        actual = propose_with_ollama(ev, 'local-test:1b', LocalPolicy(('local-test:1b',), True, True))
        self.assertEqual(actual.digest, prop.digest)
        connection.assert_called_once_with('127.0.0.1', 11434, timeout=45)
        self.assertEqual(conn.request.call_args.args, ('POST', '/api/chat'))
        conn.close.assert_called_once()

    @patch('document_intake.http.client.HTTPConnection')
    def test_redirect_and_bad_response_rejected(self, connection):
        ev, *_ = fixture()
        policy = LocalPolicy(('local-test:1b',), True, True)
        conn = connection.return_value
        resp = conn.getresponse.return_value
        for status, raw in [(302, b''), (200, b'x'*65537), (200, b'{"done":false}'),
                            (200, b'{"done":true,"message":{"role":"assistant","tool_calls":[{}]}}'),
                            (200, b'{"done":true,"message":{"role":"assistant","content":"{}"}}')]:
            resp.status = status
            resp.read.return_value = raw
            with self.subTest(status=status, raw=raw[:80]), self.assertRaises(IntakeError):
                propose_with_ollama(ev, 'local-test:1b', policy)
        self.assertEqual(conn.close.call_count, 5)

    @patch('document_intake.http.client.HTTPConnection')
    def test_transport_failure_does_not_leak_response(self, connection):
        ev, *_ = fixture()
        connection.return_value.request.side_effect = OSError('private OCR text')
        with self.assertRaisesRegex(IntakeError, '^local_inference_unavailable$'):
            propose_with_ollama(ev, 'local-test:1b', LocalPolicy(('local-test:1b',), True, True))
        connection.return_value.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
