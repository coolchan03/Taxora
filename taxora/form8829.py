"""Form 8829 (2025) Expenses for Business Use of Your Home, Parts I-IV.

Line structure from the printed 2025 form (f8829--2025.pdf, Sequence No. 176; Rev. 10/2/25).
Inputs are exact money strings or percentages entered by the caller; Schedule C line 29 is
passed as line 8. Blank optional inputs are zero; negative inputs are refused. Area and days
lines are used exactly and rounded to cents only on the printed amounts, so the business
percentage is not rounded before it multiplies an expense.

Not computed here: daycare percentage lines 4-6 unless entered, the casualty-loss Form 4684
linkage (line 35 is an input), and the Schedule C line 30 total (the caller passes line 36).
Review-only.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money, amount
from taxora.diagnostics import DiagnosticError, make

ZERO = Decimal("0")
ROW_A = ("9", "10", "11", "16", "17", "18", "19", "20", "21", "22")   # lines 9-22, columns (a) and (b)
INPUT_LINES = ("1", "2", "4", "5", "8", "25", "29", "31", "35", "37", "38", "41")
EXPENSE_LINES = tuple(f"{n}{c}" for n in ROW_A for c in "ab")
ALL_INPUTS = set(INPUT_LINES) | set(EXPENSE_LINES)


class Form8829Error(DiagnosticError):
    """Structured refusal for invalid Form 8829 inputs."""

    def __init__(self, message):
        super().__init__(make("blocker", "Form 8829", "workpaper", str(message),
                              "Correct the reviewed Form 8829 input and recalculate."))


def _in(values, key):
    if key not in values:
        return ZERO
    try:
        v = money(values[key])
    except ValueError as exc:
        raise Form8829Error(f"Form 8829 line {key}: {exc}") from None
    if v < 0:
        raise Form8829Error(f"Form 8829 line {key} cannot be negative.")
    return v


_PCT = re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,4})?\Z")


def _percent(values, key):
    """Depreciation percentage as a decimal string with up to four decimals (line 41)."""
    if key not in values:
        return ZERO
    raw = values[key]
    if not isinstance(raw, str) or not _PCT.fullmatch(raw):
        raise Form8829Error(f"Form 8829 line {key} must be a percentage with at most four decimals.")
    return Decimal(raw)


def form8829(values):
    """Return printed Form 8829 lines as cent strings.

    values: dict of printed line keys ("1", "2", "9a", "9b", ...). Unknown keys are refused.
    Line 41 is the depreciation percentage as a percent (for example "2.651").
    """
    unknown = set(values) - ALL_INPUTS
    if unknown:
        raise Form8829Error(f"Unknown Form 8829 line {sorted(unknown)[0]}.")
    area = _in(values, "1")
    total = _in(values, "2")
    if total <= 0:
        raise Form8829Error("Form 8829 line 2 (total area of home) must be greater than zero.")
    if area > total:
        raise Form8829Error("Form 8829 line 1 cannot exceed line 2.")
    line3 = area / total                                     # exact fraction of home

    days_hours = _in(values, "4")
    hours_year = _in(values, "5") or Decimal("8760")
    if days_hours:
        line6 = days_hours / hours_year
        line7 = line6 * line3
    else:
        line7 = line3

    line8 = _in(values, "8")
    col_a = {n: _in(values, n + "a") for n in ROW_A}
    col_b = {n: _in(values, n + "b") for n in ROW_A}

    line12a = col_a["9"] + col_a["10"] + col_a["11"]
    line12b = col_b["9"] + col_b["10"] + col_b["11"]
    line13 = line12b * line7
    line14 = line12a + line13
    line15 = max(ZERO, line8 - line14)

    line23a = sum((col_a[n] for n in ("16", "17", "18", "19", "20", "21", "22")), ZERO)
    line23b = sum((col_b[n] for n in ("16", "17", "18", "19", "20", "21", "22")), ZERO)
    line24 = line23b * line7
    line25 = _in(values, "25")
    line26 = line23a + line24 + line25
    line27 = min(line15, line26)
    line28 = line15 - line27
    line29 = _in(values, "29")

    line37 = _in(values, "37")
    line38 = _in(values, "38")
    if line38 > line37:
        raise Form8829Error("Form 8829 line 38 (land) cannot exceed line 37.")
    line39 = line37 - line38
    line40 = line39 * line7
    line41 = _percent(values, "41")
    if line41 > Decimal("100"):
        raise Form8829Error("Form 8829 line 41 is a percentage and cannot exceed 100.")
    line42 = line40 * line41 / Decimal("100")
    line30 = line42

    line31 = _in(values, "31")
    line32 = line29 + line30 + line31
    line33 = min(line28, line32)
    line34 = line14 + line27 + line33
    line35 = _in(values, "35")
    line36 = line34 - line35
    line43 = max(ZERO, line26 - line27)
    line44 = max(ZERO, line32 - line33)

    rounded = {
        "3": line3 * 100, "7": line7 * 100,                 # business percentages, as percent
        "12a": line12a, "12b": line12b, "13": line13, "14": line14, "15": line15,
        "23a": line23a, "23b": line23b, "24": line24, "26": line26, "27": line27,
        "28": line28, "30": line30, "32": line32, "33": line33, "34": line34,
        "36": line36, "39": line39, "40": line40, "42": line42, "43": line43, "44": line44,
    }
    out = {}
    for key, value in rounded.items():
        q = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        out[key] = format(abs(q) if q == 0 else q, ".2f")
    return out
