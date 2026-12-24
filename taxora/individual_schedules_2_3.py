"""Form 1040 Schedule 2 (Additional Taxes) and Schedule 3 (Additional Credits and
Payments) totals, 2024 and 2025. Line structure from the printed 2025 PDFs
(f1040s2--2025.pdf and f1040s3--2025.pdf in the reference tree) and, for ``year=2024``, the
printed 2024 PDFs: f1040s2--2024.pdf (sha256
2efb90815ed0b92c0a30d23517258382c4087334c76fa07ac033ca70e883420e) and f1040s3--2024.pdf
(sha256 d9941e4ec1d581ac2e42cabebf8e0416dbc3c703e2142f62de17c838308ddcc8). In 2024 Schedule 3
line 6e is reserved, so it is refused. In 2025 Schedule 2 line 10 and Schedule 3 line 6e are both
reserved and refused. The Form 5329 calculation is 2025 only.

Inputs are the leaf lines as exact money strings; missing leaves are zero.
Only the arithmetic subtotals and totals are computed here. Leaf values that
come from other forms (Form 8960, Schedule SE, Form 5329, Form 6251, ...) are
supplied by the caller. Negative amounts and unknown line names are refused.
Review-only.
"""
from decimal import Decimal
from taxora.money import money, amount
from taxora.form5329 import schedule2_line8

class ScheduleError(ValueError):
    pass


def _year(year):
    if type(year) is not int or year not in (2024, 2025):
        raise ScheduleError(f"Schedules 2 and 3 are not built for tax year {year!r}; use 2024 or 2025.")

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
            raise ScheduleError(f"Unknown schedule line {key}.")
        value = money(raw)
        if value < 0:
            raise ScheduleError(f"Line {key} cannot be negative.")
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


def schedule2(lines, form5329=None, *, year=2025, form8978_adjustment=None):
    """Schedule 2 totals. When `form5329` (the merged Form 5329 part outputs) is given,
    line 8 is computed from it and must not also be entered as a leaf.

    `form8978_adjustment` is the positive amount the Negative Form 8978 Adjustment Worksheet
    (i1040 2025, Schedule 2 line 17z) lists as "Form 8978 ADJ" in parentheses on line 17z; it is
    combined with any other line 17z amount, so line 17z can then be negative."""
    _year(year)
    if form5329 is not None:
        if year != 2025:
            raise ScheduleError("The Form 5329 calculation is 2025 only; enter the reviewed 2024 line 8.")
        if "8" in lines:
            raise ScheduleError("Schedule 2 line 8 comes from Form 5329; do not enter it here too.")
        lines = {**lines, "8": schedule2_line8(form5329)}
    if year == 2025 and "10" in lines:
        raise ScheduleError("Schedule 2 line 10 is reserved for future use on the 2025 form.")
    v = _values(lines, S2_LEAVES)
    s17 = ["17" + c for c in "abcdefghijklmnopqz"]
    if form8978_adjustment is not None:
        adj = money(form8978_adjustment)
        if adj < 0:
            raise ScheduleError("The Form 8978 adjustment is entered as a positive amount.")
        v["17z"] = v.get("17z", Decimal("0")) - adj
    line1z = _sum(v, ["1a", "1b", "1c", "1d", "1e", "1f", "1y"])
    line3 = line1z + v.get("2", Decimal("0"))
    line7 = _sum(v, ["5", "6"])
    line18 = _sum(v, s17)
    line21 = (_sum(v, ["4", "8", "9", "10", "11", "12", "13", "14", "15", "16", "19"])
              + line7 + line18)
    return _result(v, {"1z": line1z, "3": line3, "7": line7, "18": line18, "21": line21})


def schedule3(lines, *, year=2025):
    _year(year)
    if "6e" in lines:
        raise ScheduleError(f"Schedule 3 line 6e is reserved for future use on the {year} form.")
    v = _values(lines, S3_LEAVES)
    line7 = _sum(v, ["6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k",
                     "6l", "6m", "6z"])
    line8 = _sum(v, ["1", "2", "3", "4", "5a", "5b"]) + line7
    line14 = _sum(v, ["13a", "13b", "13c", "13d", "13z"])
    line15 = _sum(v, ["9", "10", "11", "12"]) + line14
    return _result(v, {"7": line7, "8": line8, "14": line14, "15": line15})
