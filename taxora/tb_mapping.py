"""Trial balance mapping from source account IDs to stable Taxora account IDs.

Every source account must map to a non-empty stable ID; unmapped or blank amounts are
refused, never treated as zero. Amounts are exact Decimal via the money module.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora.money import money


class MappingError(DiagnosticError):
    default_form = 'Trial balance mapping'
    default_fix = 'Use a source account with a stable Taxora account ID, as named in the message.'
    pass


def map_trial_balance(rows, mapping):
    totals = {}
    for source_id, amount in rows:
        stable = mapping.get(source_id)
        if not stable or not str(stable).strip():
            raise MappingError(f"Source account {source_id!r} has no stable account ID.")
        try:
            value = money(amount)
        except ValueError as exc:
            raise MappingError(f"Source account {source_id!r}: {exc}") from None
        totals[stable] = totals.get(stable, Decimal("0")) + value
    return totals
