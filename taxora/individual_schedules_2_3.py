"""Form 1040 Schedule 2 (Additional Taxes) and Schedule 3 (Additional Credits and
Payments) totals, 2025. Line structure from the printed 2025 PDFs
(f1040s2--2025.pdf and f1040s3--2025.pdf in the reference tree).

Inputs are the leaf lines as exact money strings; missing leaves are zero.
Only the arithmetic subtotals and totals are computed here. Leaf values that
come from other forms (Form 8960, Schedule SE, Form 5329, Form 6251, ...) are
supplied by the caller. Negative amounts and unknown line names are refused.
Review-only.
"""
from decimal import Decimal
from taxora.money import money, amount
from taxora.form5329 import schedule2_line8
from taxora.diagnostics import DiagnosticError, make
import json

class ScheduleError(DiagnosticError):
    """Backward-compatible structured refusal for Schedule 2/3 inputs."""


def _refused(line, message, fix):
    raise ScheduleError(make("blocker", "Schedules 2 and 3", line, message, fix))

S2_LEAVES = ("1a", "1b", "1c", "1d", "1e", "1f", "1y", "2", "4", "5", "6", "8", "9", "10",
             "11", "12", "13", "14", "15", "16", "17a", "17b", "17c", "17d", "17e", "17f",
             "17g", "17h", "17i", "17j", "17k", "17l", "17m", "17n", "17o", "17p", "17q",
             "17z", "19", "20")
S3_LEAVES = ("1", "2", "3", "4", "5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f", "6g",
             "6h", "6i", "6j", "6k", "6l", "6m", "6z", "9", "10", "11", "12", "13a", "13b",
             "13c", "13d", "13z")


def _values(lines, allowed):
    out = {}
    for key, raw in lines.items():
        if key not in allowed:
            _refused(key, f"Unknown schedule line {key}.", "Use a printed Schedule 2 or 3 line.")
        try:
            value = money(raw)
        except ValueError as exc:
            _refused(key, f"Invalid amount for schedule line {key}: {exc}", "Enter a valid reviewed dollar amount.")
        if value < 0:
            _refused(key, f"Line {key} cannot be negative.", "Enter a zero or positive reviewed amount.")
        out[key] = value
    return out


def _sum(v, keys):
    total = Decimal("0")
    for k in keys:
        total += v.get(k, Decimal("0"))
    return total


def _result(values, computed):
    out = {k: amount(v) for k, v in values.items()}
    out.update({k: amount(v) for k, v in computed.items()})
    return out


def schedule2(lines, form5329=None):
    """Schedule 2 totals. When `form5329` (the merged Form 5329 part outputs) is given,
    line 8 is computed from it and must not also be entered as a leaf."""
    if form5329 is not None:
        if "8" in lines:
            _refused("8", "Schedule 2 line 8 comes from Form 5329; do not enter it here too.", "Remove the duplicate line 8 input and supply it through Form 5329.")
        lines = {**lines, "8": schedule2_line8(form5329)}
    v = _values(lines, S2_LEAVES)
    s17 = ["17" + c for c in "abcdefghijklmnopqz"]
    line1z = _sum(v, ["1a", "1b", "1c", "1d", "1e", "1f", "1y"])
    line3 = line1z + v.get("2", Decimal("0"))
    line7 = _sum(v, ["5", "6"])
    line18 = _sum(v, s17)
    line21 = (_sum(v, ["4", "8", "9", "10", "11", "12", "13", "14", "15", "16", "19"])
              + line7 + line18)
    return _result(v, {"1z": line1z, "3": line3, "7": line7, "18": line18, "21": line21})


def schedule3(lines):
    v = _values(lines, S3_LEAVES)
    line7 = _sum(v, ["6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k",
                     "6l", "6m", "6z"])
    line8 = _sum(v, ["1", "2", "3", "4", "5a", "5b"]) + line7
    line14 = _sum(v, ["13a", "13b", "13c", "13d", "13z"])
    line15 = _sum(v, ["9", "10", "11", "12"]) + line14
    return _result(v, {"7": line7, "8": line8, "14": line14, "15": line15})


def review_schedule_record(record):
    """Validate and normalize a reviewed Schedule 2/3 record for the UI bridge."""
    if not isinstance(record, dict):
        _refused("record", "Schedule 2/3 review must be an object.", "Review the supplemental schedule data.")
    out = {}
    for key, calculator in (("schedule2", schedule2), ("schedule3", schedule3)):
        if key not in record:
            continue
        lines = record[key]
        if not isinstance(lines, dict):
            _refused(key, f"{key} review must contain line amounts.", "Provide a reviewed line map.")
        out[key] = calculator(lines)
    if not out or any(key not in ("schedule2", "schedule3") for key in record):
        _refused("record", "Schedule 2/3 review must contain only schedule2 or schedule3.", "Use the reviewed Schedule 2 and Schedule 3 line maps.")
    return {key: json.loads(json.dumps(value, sort_keys=True)) for key, value in out.items()}
