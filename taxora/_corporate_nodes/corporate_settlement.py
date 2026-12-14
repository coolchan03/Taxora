"""2025 Form 1120 Schedule J and page-one settlement, review only.

Consumes the actual ordinary corporate tax node, rather than computing a
second regular tax. Allowed credits and penalties are reviewed inputs, not
calculations of Forms 3800, 4136 or 2220. Explicitly excludes every other tax,
credit, payment category and special election, including section 1062.
"""
from .common import InputError, Unsupported, cents, usd
from .exchange import identifier, canonical_digest
from .corporate_limits import _shape, _trusted
from .corporate_return import calculate_1120, SOURCES

VERSION = '2025.US.1120.settlement.1'
SCHEMA = 'taxora/reviewed-1120-settlement/1'
RESULT = 'taxora/1120-settlement-workpaper/1'
PAYMENT_LINES = {
    'prior_overpayment': '13', 'estimated_payments': '14', 'quick_refund': '15',
    'extension_payment': '17', 'backup_withholding': '18',
    'allowed_general_business_credit': '5c', 'allowed_fuel_credit': '20b',
}
SCOPE = ('ordinary_domestic_calendar_c_corp', 'no_other_tax_or_deferral',
         'no_other_credit_or_special_election', 'no_foreign_or_trust_payment',
         'complete_payment_inventory_reviewed', 'credit_limits_reviewed',
         'refund_and_penalty_reviewed')
ROOT = ('schema', 'tax_year', 'client_id', 'return_id', 'source_revision_id',
        'ordinary_digest', 'scope', 'allocations', 'controls', 'penalty', 'credit_election')
AUTHORITY = {'form': 'https://www.irs.gov/pub/irs-prior/f1120--2025.pdf',
             'instructions': 'https://www.irs.gov/instructions/i1120'}


def _reviewed(value):
    if value is not True:
        raise Unsupported('Explicit reviewed settlement scope and evidence required')


def _amount(value):
    # Keep money exact and bounded using the recovered shared helper.
    if type(value) is not str or not value.isascii():
        raise InputError('Expected reviewed ASCII decimal dollar amount')
    return cents(value)


def _ordinary(receipt, expected_digest, q):
    _trusted(receipt, expected_digest)
    if q['ordinary_digest'] != expected_digest:
        raise InputError('Settlement refers to a different tax calculation')
    try:
        if (type(receipt) is not dict or receipt.get('schema') != 'taxora/offline-node/1'
                or receipt.get('node') != '1120.ordinary_reviewed_chain'
                or type(receipt.get('tax_year')) is not int or receipt['tax_year'] != 2025
                or receipt.get('can_finalize') is not False or receipt.get('can_efile') is not False):
            raise InputError('Wrong ordinary corporate tax receipt')
        current = receipt['trace']['inputs']['current']
        if any(current[k] != q[k] for k in ('client_id', 'source_revision_id')):
            raise InputError('Corporate return identity or revision mismatch')
        if current['tax_year'] != 2025 or current['scope_reviewed'] is not True:
            raise InputError('Ordinary corporate tax scope is not reviewed')
        tax = _amount(receipt['outputs']['schedule_j_line1a_candidate'])
    except (KeyError, TypeError, AttributeError, IndexError):
        raise InputError('Malformed ordinary corporate tax receipt') from None
    return tax


def _payments(q):
    _shape(q['allocations'], PAYMENT_LINES)
    _shape(q['controls'], PAYMENT_LINES)
    seen = set()
    amounts = {}
    evidence = {}
    for category, line in PAYMENT_LINES.items():
        entries = q['allocations'][category]
        if type(entries) is not list or len(entries) > 1000:
            raise InputError('Explicit bounded payment allocation inventory required')
        subtotal = 0
        evidence[line] = []
        for item in entries:
            _shape(item, ('allocation_id', 'source_document_id', 'amount', 'reviewed'))
            key = identifier(item['allocation_id'])
            source = identifier(item['source_document_id'])
            _reviewed(item['reviewed'])
            if key in seen:
                raise InputError('Duplicate payment or credit allocation')
            seen.add(key)
            amount = _amount(item['amount'])
            if not amount:
                raise InputError('Zero allocations must be represented by an explicit empty inventory')
            subtotal += amount
            evidence[line].append({'allocation_id': key, 'source_document_id': source,
                                   'amount': usd(amount)})
        control = q['controls'][category]
        _shape(control, ('amount', 'source_document_id', 'reviewed'))
        _reviewed(control['reviewed'])
        source = identifier(control['source_document_id'])
        if subtotal != _amount(control['amount']):
            raise InputError('Payment allocation totals differ from independent reviewed controls')
        amounts[line] = subtotal
        evidence[line].append({'control_source_document_id': source, 'amount': usd(subtotal)})
    if amounts['15'] > amounts['13'] + amounts['14']:
        raise Unsupported('Quick refund exceeds reviewed prior-year credit and estimated payments')
    return amounts, evidence


def _penalty(record):
    _shape(record, ('mode', 'amount', 'form2220_attached', 'source_document_id', 'reviewed'))
    identifier(record['source_document_id']); _reviewed(record['reviewed'])
    if type(record['form2220_attached']) is not bool:
        raise InputError('Explicit Form 2220 attachment decision required')
    if record['mode'] == 'irs_to_compute':
        if record['amount'] is not None or record['form2220_attached']:
            raise InputError('IRS-computed penalty must remain blank without an attached Form 2220')
        return None
    if record['mode'] != 'reviewed_amount':
        raise Unsupported('Unknown estimated tax penalty treatment')
    return _amount(record['amount'])


def calculate_settlement(request, expected_digest, ordinary, ordinary_digest):
    """Assemble Schedule J and lines 31-37; require trusted reviewed digests.

    The ordinary receipt must come from the deterministic calculation engine
    or independently reviewed storage. This function is not an authentication
    boundary. Prefer prepare_ordinary_settlement(), which recomputes it.
    """
    _shape(request, ROOT); _trusted(request, expected_digest)
    q = request
    if (q['schema'] != SCHEMA or type(q['tax_year']) is not int or q['tax_year'] != 2025):
        raise Unsupported('Only reviewed 2025 ordinary Form 1120 settlement is supported')
    for key in ('client_id', 'return_id', 'source_revision_id'):
        identifier(q[key])
    _shape(q['scope'], SCOPE)
    for value in q['scope'].values(): _reviewed(value)
    tax = _ordinary(ordinary, ordinary_digest, q)
    amounts, evidence = _payments(q)
    penalty = _penalty(q['penalty'])
    if amounts['5c'] > tax:
        raise Unsupported('Allowed general business credit exceeds regular corporate tax')
    j = {key: 0 for key in ('1a','1b','1c','1d','1e','1f','1g','1z','2','3','4',
                             '5a','5b','5c','5d','5e','5f','6','7','8','9a','9b','9c',
                             '9d','9e','9f','9g','9z','10','11a','11b','11c','12',
                             '13','14','15','17','18','19','20a','20b','20c','20z','21',
                             '22a','22b','23')}
    j.update(amounts); j['15'] = -amounts['15']
    j['1a'] = j['2'] = j['4'] = tax
    j['6'] = j['5c']
    j['7'] = j['4'] - j['6']
    j['11a'] = j['12'] = j['7']
    j['19'] = sum(j[k] for k in ('13','14','15','17','18'))
    j['21'] = j['20b']; j['23'] = j['19'] + j['21']
    # Section 1062 excluded; if IRS computes penalty, line 34 remains blank.
    owed = max(0, j['12'] + (penalty or 0) - j['23'])
    overpaid = max(0, j['23'] - j['12'] - (penalty or 0))
    election = q['credit_election']
    _shape(election, ('amount', 'source_document_id', 'reviewed'))
    identifier(election['source_document_id']); _reviewed(election['reviewed'])
    credit = _amount(election['amount'])
    if credit > overpaid:
        raise InputError('Next-year credit election exceeds calculated overpayment')
    page = {'31': j['12'], '32': 0, '33': j['23'], '34': penalty, '35': owed,
            '36': overpaid, '37a': credit, '37b': overpaid-credit}
    required = [form for key, form in (('5c','3800'),('20b','4136')) if j[key]]
    if q['penalty']['form2220_attached']: required.append('2220')
    issues = [{'code': '1120.SETTLEMENT.REVIEW', 'severity': 'critical',
               'message': 'Review complete credit, tax, payment, penalty, attachment and return eligibility; filing disabled.'}]
    if penalty is None:
        issues.append({'code': '1120.PENALTY.IRS', 'severity': 'review',
                       'message': 'IRS to determine any penalty; line 34 remains blank and settlement excludes it.'})
    return {'schema': RESULT, 'version': VERSION, 'tax_year': 2025,
            'client_id': q['client_id'], 'return_id': q['return_id'],
            'source_revision_id': q['source_revision_id'], 'ordinary_digest': ordinary_digest,
            'input_digest': expected_digest, 'schedule_j_line_candidates': {k: usd(v) for k,v in j.items()},
            'page1_line_candidates': {k: None if v is None else usd(v) for k,v in page.items()},
            'form2220_attached_candidate': q['penalty']['form2220_attached'],
            'penalty_uncomputed': penalty is None, 'source_evidence': evidence,
            'required_support_candidates': required, 'sources': dict(AUTHORITY),
            'diagnostics': issues, 'can_finalize': False, 'can_file': False, 'can_efile': False}


def prepare_ordinary_settlement(ordinary_records, ordinary_trusted, settlement, settlement_digest):
    """Recompute existing 1120 income, limits and tax, then bind settlement."""
    _shape(ordinary_records, SOURCES); _shape(ordinary_trusted, SOURCES)
    ordinary = calculate_1120(2025, **ordinary_records, trusted=ordinary_trusted)
    paid = calculate_settlement(settlement, settlement_digest, ordinary, canonical_digest(ordinary))
    return {'schema': 'taxora/1120-ordinary-settlement-chain/1', 'tax_year': 2025,
            'ordinary': ordinary, 'settlement': paid,
            'page1_line_candidates': {**ordinary['outputs']['page1_line_candidates'],
                                      **paid['page1_line_candidates']},
            'required_support_candidates': list(dict.fromkeys(ordinary['outputs']['required_support_candidates'] +
                                                               paid['required_support_candidates'])),
            'can_finalize': False, 'can_file': False, 'can_efile': False}
