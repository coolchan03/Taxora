"""One reviewed preparation composition for 2025 Form 1120.

The original ordinary tax node is recomputed from reviewed records; the
existing Taxora detailed L/M-1/M-2 workpaper and new Schedule J settlement
must agree with the same client, return, revision, and actual line 28.
Neither caller-supplied calculated totals nor filing readiness are trusted.
"""
from .individual_payroll import guided
from ._corporate_nodes.common import InputError
from ._corporate_nodes.corporate_return import SOURCES
from ._corporate_nodes.corporate_settlement import prepare_ordinary_settlement

VERSION = '2025.US.1120.ordinary-return-chain.1'
SCHEMA = 'taxora/reviewed-corporate-return-chain/1'
ROOT = ('schema', 'tax_year', 'client_id', 'return_id', 'revision_id', 'records', 'trusted')
KEYS = (*SOURCES, 'reconciliation', 'settlement')


def calculate(request, expected_digest):
    # Use the existing application's strict shape/money/digest helpers and
    # detailed corporate calculation, not the older aggregate book bridge.
    from taxora.individual_payroll import WorkpaperError, shape, ident, digest, cents
    from taxora.corporate_workpapers import calculate as detailed_reconciliation
    shape(request, ROOT)
    q = request
    if (q['schema'] != SCHEMA or type(q['tax_year']) is not int or q['tax_year'] != 2025):
        raise guided("Return chain", "Scope",
            'Unsupported exact corporate return chain scope.',
            "Use the corporate return chain schema and its supported tax year.")
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 1120", "Source digest",
            'Reviewed corporate return chain digest mismatch.',
            "Recompute the digest from the reviewed request, or restore the request that matches it.")
    for key in ('client_id', 'return_id', 'revision_id'):
        ident(q[key])
    records, trusted = q['records'], q['trusted']
    shape(records, KEYS); shape(trusted, KEYS)
    current = records['current']; book = records['reconciliation']; settlement = records['settlement']
    try:
        if any(type(v) is not dict for v in (current, book, settlement)):
            raise guided("Form 1120", "Source records",
                'Explicit reviewed corporate source records required.',
                "Supply each listed source record with its review.")
        if any(v.get('client_id') != q['client_id'] for v in (current, book, settlement)):
            raise guided("Form 1120", "Client identity",
                'Corporate source client mismatch.',
                "Use the same client id in every source record.")
        if (current.get('source_revision_id') != q['revision_id']
                or book.get('revision_id') != q['revision_id']
                or settlement.get('source_revision_id') != q['revision_id']):
            raise guided("Form 1120", "Revision",
                'Corporate source revision mismatch.',
                "Use the same revision id in every source record.")
        if any(v.get('return_id') != q['return_id'] for v in (book, settlement)):
            raise guided("Form 1120", "Return identity",
                'Corporate source return mismatch.',
                "Use the same return id in every source record.")
        # Calculate both sides independently. An old, independently reviewed
        # line 28 control is never overwritten to manufacture reconciliation.
        chain = prepare_ordinary_settlement({k:records[k] for k in SOURCES},
            {k:trusted[k] for k in SOURCES}, settlement, trusted['settlement'])
        reconciliation = detailed_reconciliation(book, trusted['reconciliation'])
        page = chain['page1_line_candidates']
        if cents(book['return_line_28']['amount'], signed=True) != cents(page['28'], signed=True):
            raise guided("Schedule M-1", "Line 28 control",
                'Independent Schedule M-1 control differs from calculated Form 1120 line 28.',
                "Reconcile the independent Schedule M-1 control with Form 1120 line 28.")
    except InputError as exc:
        # The recovered node exceptions may include field names from an
        # untrusted record. Keep this app boundary error non-sensitive.
        raise guided("Form 1120", "Tax and settlement records",
            'Corporate tax or settlement record is unsupported or inconsistent.',
            "Correct the unsupported or inconsistent tax or settlement record.") from exc
    except (KeyError, TypeError, AttributeError, IndexError):
        raise guided("Form 1120", "Source records",
            'Malformed corporate return source record.',
            "Correct the fields and types of the return source records.") from None
    paid = chain['settlement']; ordinary = chain['ordinary']
    supports = list(dict.fromkeys(chain['required_support_candidates'] +
        ['Schedule L line '+k+' statement' for k in reconciliation['required_l_statements']] +
        ['Schedule M-2 line '+k+' itemization' for k in reconciliation['m2_itemization_required']]))
    return {'schema': 'taxora/corporate-return-chain-workpaper/1', 'version': VERSION,
            'tax_year': 2025, 'client_id': q['client_id'], 'return_id': q['return_id'],
            'revision_id': q['revision_id'], 'input_digest': expected_digest,
            'input_digests': dict(trusted), 'page1_line_candidates': page,
            'schedule_j_line_candidates': paid['schedule_j_line_candidates'],
            'schedule_l': reconciliation['schedule_l'], 'schedule_m1': reconciliation['schedule_m1'],
            'schedule_m2': reconciliation['schedule_m2'],
            'difference_totals': reconciliation['difference_totals'],
            'component_reconciled': reconciliation['component_reconciled'],
            'required_l_statements': reconciliation['required_l_statements'],
            'm2_itemization_required': reconciliation['m2_itemization_required'],
            'required_support_candidates': supports, 'ordinary': ordinary,
            'settlement': paid, 'reconciliation': reconciliation,
            'diagnostics': ordinary['diagnostics'] + paid['diagnostics'] + reconciliation['diagnostics'],
            'sources': {**reconciliation['sources'], **paid['sources']},
            'can_finalize': False, 'can_file': False, 'can_efile': False}
