"""Checks persisted calculation results against a fresh deterministic calculation."""

from .model import CalculationResult


class ResultEvidenceError(ValueError):
    """A stored result differs from the freshly computed evidence."""


def verify_result_evidence(actual, expected):
    """Reject stale or modified results; return True only for exact evidence matches.

    ``expected`` must be freshly produced from the active package and input request.
    Comparing the complete serialized result covers the package/input digests, source
    catalog, trace, calculated lines, diagnostics, and filing gate together.
    """
    if not isinstance(actual, CalculationResult) or not isinstance(expected, CalculationResult):
        raise ResultEvidenceError("Calculation evidence must use CalculationResult objects.")
    actual_data = actual.to_dict()
    expected_data = expected.to_dict()
    if actual_data != expected_data:
        changed = sorted(key for key in expected_data if actual_data.get(key) != expected_data[key])
        raise ResultEvidenceError(
            "Calculation result does not match fresh evidence in: " + ", ".join(changed) + ".")
    return True
