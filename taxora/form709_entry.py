"""Headless repeatable donee-entry model for the reviewed Form 709 path."""

from collections import OrderedDict

from .diagnostics import DiagnosticError, make
from .money import money


class Form709EntryError(DiagnosticError):
    """A repeatable Form 709 donee row is missing or invalid."""


def _refused(line, message, fix):
    raise Form709EntryError(make("blocker", "Form 709", line, message, fix))


def build_donee_entry(rows):
    """Normalize repeatable ``[{"donee": ..., "gift": ...}]`` rows.

    Duplicate donees are intentionally aggregated because the reviewed annual
    exclusion applies once per donee, while row order is retained for display.
    The returned ``gifts`` mapping is ready for :func:`taxora.form709.compute`.
    """
    if not isinstance(rows, (list, tuple)) or not rows:
        _refused("donee rows", "Form 709 requires at least one donee gift row.",
                 "Add a donee and enter the reviewed present-interest gift amount.")
    gifts = OrderedDict()
    normalized = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            _refused(f"donee row {index}", "Each Form 709 donee row must be an object.",
                     "Provide a donee name and gift amount for every row.")
        if set(row) != {"donee", "gift"}:
            _refused(f"donee row {index}", "Each Form 709 donee row must contain only donee and gift.",
                     "Use the repeatable donee-entry fields without extra or missing keys.")
        donee = row["donee"]
        if not isinstance(donee, str) or not donee.strip():
            _refused(f"donee row {index}", "A Form 709 donee name is required.",
                     "Enter a stable nonblank donee identifier.")
        try:
            amount = money(row["gift"])
        except (TypeError, ValueError) as exc:
            _refused(f"donee row {index}", f"Form 709 gift amount is invalid: {exc}",
                     "Enter a reviewed dollar amount with at most two decimals.")
        if amount < 0:
            _refused(f"donee row {index}", "Form 709 gift amounts cannot be negative.",
                     "Enter a nonnegative reviewed present-interest gift amount.")
        key = donee.strip()
        gifts[key] = gifts.get(key, money("0")) + amount
        normalized.append({"donee": key, "gift": amount})
    return {"rows": tuple(normalized), "gifts": dict(gifts)}
