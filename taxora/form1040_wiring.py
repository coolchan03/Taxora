"""Adapter: Form 1040 chain (lines 9-37) fed from the reviewed regular-tax workpaper.

Inputs come from three places, each already reviewed upstream:
- income_lines: income workpaper "1040_line_candidates" (1z, 2b, 3b, 4b, 5b, 6b, 7a, 8, and the
  Schedule 1 adjustments total on line 10);
- regular: regular-tax workpaper (taxora/individual_regular_tax.calculate or compose), whose
  "1040_line_candidates" give lines 12e, 13a, 13b and 16, and whose line 11a/14/15 are checked
  against the chain result;
- other_lines: caller-supplied lines 17, 19, 20, 25d, 26, 27a, 28, 29, 30, 31 (required, never
  defaulted), and schedule2 (Schedule 2 result, which supplies line 23).

The adapter refuses a workpaper that is not a 2025 regular-tax workpaper, a missing or extra input,
and any disagreement between the chain and the regular-tax workpaper on 11a, 14 or 15. It does not
recompute tax; line 16 is taken from the regular-tax workpaper.
"""
from taxora.form1040_chain import chain, ChainError
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

REGULAR_SCHEMA = "taxora/regular-tax-workpaper/1"
INCOME_LINES = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10")
REGULAR_LINES = ("12e", "13a", "13b", "16")
OTHER_LINES = ("17", "19", "20", "25d", "26", "27a", "28", "29", "30", "31")


class WiringError(DiagnosticError):
    pass


def _refused(line, message, fix):
    raise WiringError(make("blocker", "Form 1040", line, message, fix))


def _take(source, keys, label):
    out = {}
    for k in keys:
        if k not in source:
            _refused(k, f"{label} line {k} is required.",
                     f"Provide the reviewed {label.lower()} workpaper amount for Form 1040 line {k}.")
        out[k] = source[k]
    return out


def chain_from_regular_tax(*, regular, income_lines, other_lines, schedule2):
    if not isinstance(regular, dict) or regular.get("schema") != REGULAR_SCHEMA:
        _refused("regular tax", "Form 1040 wiring needs a 2025 regular-tax workpaper.",
                 "Provide the reviewed 2025 regular-tax workpaper.")
    if regular.get("tax_year") != 2025 or not regular.get("input_digests"):
        _refused("regular tax", "Regular-tax workpaper must be a digest-bound 2025 workpaper.",
                 "Recompute and provide a digest-bound 2025 regular-tax workpaper.")
    if set(other_lines) - set(OTHER_LINES):
        line = sorted(set(other_lines) - set(OTHER_LINES))[0]
        _refused(line, f"Unknown Form 1040 line {line} in other_lines.",
                 "Use only the verified Form 1040 other-line inputs.")
    reg = regular["1040_line_candidates"]
    lines = {}
    lines.update(_take(income_lines, INCOME_LINES, "Income"))
    lines.update(_take(reg, REGULAR_LINES, "Regular tax"))
    lines.update(_take(other_lines, OTHER_LINES, "Other 1040"))
    result = chain(lines, schedule2=schedule2)
    for key, expected in (("11a", reg["11a"]), ("14", reg["14"]), ("15", reg["15"])):
        if money(result[key]) != money(expected):
            _refused(key, f"Form 1040 line {key} differs from the regular-tax workpaper.",
                     "Reconcile the income, deduction, and regular-tax workpapers before wiring the return.")
    return {"chain": result, "inputs": lines, "regular_tax_digests": dict(regular["input_digests"])}

def review_record(record):
    """Validate and wire a reviewed Form 1040 line-chain record."""
    if not isinstance(record, dict) or set(record) != {"regular", "income_lines", "other_lines", "schedule2"}:
        _refused("review record", "Form 1040 wiring requires regular, income_lines, other_lines and schedule2 fields.",
                 "Provide exactly the reviewed Form 1040 wiring inputs.")
    if not all(isinstance(record[k], dict) for k in record):
        _refused("review record", "Form 1040 wiring review record has invalid field types.",
                 "Provide object values for each reviewed wiring input.")
    return chain_from_regular_tax(regular=record["regular"], income_lines=record["income_lines"],
                                 other_lines=record["other_lines"], schedule2=record["schedule2"])
