"""Form 1040 Schedule 2 (Additional Taxes) and Schedule 3 (Additional Credits and
Payments) totals, 2024, 2025 and 2026. Line structure from the printed 2025 PDFs
(f1040s2--2025.pdf and f1040s3--2025.pdf in the reference tree), the printed 2024 PDFs
(f1040s2--2024.pdf sha256 2efb90815ed0b92c0a30d23517258382c4087334c76fa07ac033ca70e883420e;
f1040s3--2024.pdf sha256 d9941e4ec1d581ac2e42cabebf8e0416dbc3c703e2142f62de17c838308ddcc8)
and the final 2026 form faces checked on irs.gov on 2026-12-25:
f1040s2--2026.pdf (sha256 f77ecdf5d4cd5096e544e4f93c3263bbb0bd444f4dc20b08c627b6d01190ae88)
and f1040s3--2026.pdf (sha256 86c6d0c15c80a287c61cbc01fa9c15690aaa4bec6f4d5a918eef2c3b1703f92c).
The 2026 instructions (i1040gi 2026) are still a draft, so 2026 supports the printed
line arithmetic only; the data path decides which 2026 leaf lines are built.

In 2024 Schedule 3 line 6e is reserved, so it is refused. In 2025 Schedule 2 line 10 and
Schedule 3 line 6e are both reserved and refused. In 2026 Schedule 3 lines 5b and 6e are
reserved and refused. The Form 5329 calculation passed as `form5329` is 2025 only; for 2026
the caller passes the printed results of taxora.form5329.schedule2_lines_2026 as lines 5 and 18.

2026 layout: Schedule 2 line 3 = lines 1a-1y + line 2 (Form 1040 line 17); line 14 = lines
13a-13z; line 15 = lines 4-11 and 14; line 16c = 16a + 16b; line 17d = 17a + 17b + 17c;
line 19c = 19a + 19b; line 20 = 16c + 17d + 18 + 19c; line 21 = 15 + 20 (Form 1040 line 23).
Schedule 3 line 7 = 6a-6z; line 8 = 1-4 + 5a + 7 (Form 1040 line 20); line 14 = 13a-13z;
line 15 = 9-12 + 14 (Form 1040 line 31).

Inputs are the leaf lines as exact money strings; missing leaves are zero.
Only the arithmetic subtotals and totals are computed here. Leaf values that
come from other forms (Form 8960, Schedule SE, Form 5329, Form 6251, ...) are
supplied by the caller. Negative amounts and unknown line names are refused.
Review-only.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora.money import money, amount
from taxora.form5329 import schedule2_line8

class ScheduleError(DiagnosticError):
    default_form = 'Schedule 2/3 (Form 1040)'
    default_fix = 'Use tax year 2024, 2025 or 2026, then recalculate.'
    pass


def _year(year):
    if type(year) is not int or year not in (2024, 2025, 2026):
        raise ScheduleError(f"Schedules 2 and 3 are not built for tax year {year!r}; use 2024, 2025 or 2026.")

S2_LEAVES = ("1a", "1b", "1c", "1d", "1e", "1f", "1y", "2", "4", "5", "6", "8", "9", "10",
             "11", "12", "13", "14", "15", "16", "17a", "17b", "17c", "17d", "17e", "17f",
             "17g", "17h", "17i", "17j", "17k", "17l", "17m", "17n", "17o", "17p", "17q",
             "17z", "19", "20")
S3_LEAVES = ("1", "2", "3", "4", "5a", "5b", "6a", "6b", "6c", "6d", "6e", "6f", "6g",
             "6h", "6i", "6j", "6k", "6l", "6m", "6z", "9", "10", "11", "12", "13a", "13b",
             "13c", "13d", "13z")

# Printed 2026 Schedule 2 (Form 1040) lines. Row names and check boxes are not amounts.
S2_LEAVES_2026 = (
    "1a", "1b", "1c", "1d", "1e", "1f", "1y", "2",
    "4", "5", "6", "7", "8", "9", "10", "11", "12",
    "13a", "13b", "13c", "13d", "13e", "13f", "13g", "13h", "13i", "13j", "13k", "13l",
    "13m", "13n", "13o", "13z",
    "16a", "16b", "17a", "17b", "17c", "18", "19a", "19b",
)
S2_COMPUTED_2026 = ("1z", "3", "14", "15", "16c", "17d", "19c", "20", "21")
# Printed 2026 Schedule 3 (Form 1040) lines. Lines 5b and 6e are reserved.
S3_LEAVES_2026 = (
    "1", "2", "3", "4", "5a",
    "6a", "6b", "6c", "6d", "6f", "6g", "6h", "6i", "6j", "6k", "6l", "6m", "6z",
    "9", "10", "11", "12", "13a", "13b", "13c", "13d", "13e", "13z",
)
S3_COMPUTED_2026 = ("7", "8", "14", "15")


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


def schedule2(lines, form5329=None, *, year=2025):
    """Schedule 2 totals. When `form5329` (the merged Form 5329 part outputs) is given,
    line 8 (2024/2025) is computed from it and must not also be entered as a leaf."""
    _year(year)
    if year == 2026:
        if form5329 is not None:
            raise ScheduleError("Schedule 2 for 2026 takes the Form 5329 lines 5 and 18 as leaves; "
                                "use taxora.form5329.schedule2_lines_2026.")
        v = _values(lines, S2_LEAVES_2026)
        line1z = _sum(v, ["1a", "1b", "1c", "1d", "1e", "1f", "1y"])
        line3 = line1z + v.get("2", Decimal("0"))
        line14 = _sum(v, ["13" + c for c in "abcdefghijklmnoz"])
        line15 = _sum(v, ["4", "5", "6", "7", "8", "9", "10", "11"]) + line14
        line16c = _sum(v, ["16a", "16b"])
        line17d = _sum(v, ["17a", "17b", "17c"])
        line19c = _sum(v, ["19a", "19b"])
        line20 = line16c + line17d + v.get("18", Decimal("0")) + line19c
        line21 = line15 + line20
        return _result(v, {"1z": line1z, "3": line3, "14": line14, "15": line15, "16c": line16c,
                           "17d": line17d, "19c": line19c, "20": line20, "21": line21})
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
    line1z = _sum(v, ["1a", "1b", "1c", "1d", "1e", "1f", "1y"])
    line3 = line1z + v.get("2", Decimal("0"))
    line7 = _sum(v, ["5", "6"])
    line18 = _sum(v, s17)
    line21 = (_sum(v, ["4", "8", "9", "10", "11", "12", "13", "14", "15", "16", "19"])
              + line7 + line18)
    return _result(v, {"1z": line1z, "3": line3, "7": line7, "18": line18, "21": line21})


def schedule3(lines, *, year=2025):
    _year(year)
    if year == 2026:
        for reserved in ("5b", "6e"):
            if reserved in lines:
                raise ScheduleError(f"Schedule 3 line {reserved} is reserved for future use on the 2026 form.")
        v = _values(lines, S3_LEAVES_2026)
        line7 = _sum(v, ["6" + c for c in "abcdefghijklmz"])
        line8 = _sum(v, ["1", "2", "3", "4", "5a"]) + line7
        line14 = _sum(v, ["13" + c for c in "abcdez"])
        line15 = _sum(v, ["9", "10", "11", "12"]) + line14
        return _result(v, {"7": line7, "8": line8, "14": line14, "15": line15})
    if "6e" in lines:
        raise ScheduleError(f"Schedule 3 line 6e is reserved for future use on the {year} form.")
    v = _values(lines, S3_LEAVES)
    line7 = _sum(v, ["6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k",
                     "6l", "6m", "6z"])
    line8 = _sum(v, ["1", "2", "3", "4", "5a", "5b"]) + line7
    line14 = _sum(v, ["13a", "13b", "13c", "13d", "13z"])
    line15 = _sum(v, ["9", "10", "11", "12"]) + line14
    return _result(v, {"7": line7, "8": line8, "14": line14, "15": line15})
