"""Schedule M-3 (Form 1120) Part II and Part III reconciliation totals. ROUGH DRAFT.

Sources (both read-only from references/federal/irs/2025):
  - f1120sm3-2025.pdf: printed form, Rev. December 2019 (the 2025 instructions say they are for use
    with the December 2019 revision). Line numbers and captions below follow that text.
  - i1120sm3--2025.pdf: Instructions for Schedule M-3 (Form 1120), Rev. June 2025.

Form rules used (stated on the form):
  - Part II line 26 = lines 1 through 25 combined; line 27 = Part III line 39 with the sign reversed
    ("reporting positive amounts as negative and negative amounts as positive"); line 28 other items;
    line 29a = 26 + 27 + 28 (non-mixed groups); line 30 = 29a + 29b + 29c.
  - Line 30 column (a) must equal Part I line 11; column (d) must equal Form 1120 page 1 line 28.
  - Part III line 39 = lines 1 through 38 combined.

Defaults chosen (not stated on the form, so flagged):
  - Line 23 (a through g) is summed as one line 23 for the line 26 total.
  - A row left out of the input is blank and counts as zero; a row present with a blank column is refused.
  - Columns (a) through (d) are not forced to satisfy a row identity; the form does not state one here.
Mixed groups (lines 29b and 29c) are not drafted; they are passed as zero.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money
from .diagnostics import refuse

FORM = "Schedule M-3 (Form 1120)"
ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c", "d")

PART2_ROWS = [str(i) for i in range(1, 23)] + ["23a", "23b", "23c", "23d", "23e", "23f", "23g", "24", "25"]
PART2_ORDER_SUM = PART2_ROWS  # lines 1 through 25 (23a-g are summed into line 23)
PART3_ROWS = [str(i) for i in range(1, 39)]


def _amt(label, value) -> Decimal:
    if value is None:
        raise refuse(FORM, 'n/a', f"Missing Schedule M-3 input: {label}.", f"Missing Schedule M-3 input: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def _row(rows: dict, key: str, part: str) -> dict:
    vals = rows.get(key)
    if vals is None:
        return {c: ZERO for c in COLUMNS}
    out = {}
    for c in COLUMNS:
        if c not in vals:
            raise refuse(FORM, 'see message', f"Missing {part} line {key} column ({c}).", f"Missing {part} line {key} column ({c}).")
        out[c] = _amt(f"{part} line {key} column ({c})", vals[c])
    return out


def _sum_rows(rows: dict, keys, part: str) -> dict:
    total = {c: ZERO for c in COLUMNS}
    for k in keys:
        r = _row(rows, k, part)
        for c in COLUMNS:
            total[c] += r[c]
    return total


def part3_totals(rows: dict) -> dict:
    """Part III line 39 per column (sum of lines 1 through 38)."""
    return _sum_rows(rows, PART3_ROWS, "Part III")


def part2_totals(rows: dict, part3_rows: dict, *, line28_rows=None, mixed_group=False) -> dict:
    """Part II lines 26, 27, 28, 29a and 30 per column.

    rows: Part II lines 1-25 (keys "1".."22", "23a".."23g", "24", "25"), each {"a":..,"b":..,"c":..,"d":..}.
    part3_rows: Part III lines 1-38, used for line 27.
    line28_rows: Part II line 28 "other items with no differences" (column (a) and (d) normally equal).
    """
    if mixed_group:
        raise refuse(FORM, '29b', "Mixed groups (Part II lines 29b, 29c) are not drafted.", "Mixed groups (Part II lines 29b, 29c) are not drafted.")
    l26 = _sum_rows(rows, PART2_ORDER_SUM, "Part II")
    p3 = part3_totals(part3_rows)
    l27 = {c: -p3[c] for c in COLUMNS}  # sign reversed per the form
    l28 = _row(line28_rows or {}, "28", "Part II")
    l29a = {c: l26[c] + l27[c] + l28[c] for c in COLUMNS}
    l30 = dict(l29a)  # 29b and 29c are blank for non-mixed groups
    return {"26": l26, "27": l27, "28": l28, "29a": l29a, "30": l30}


def tie_part2(part2: dict, *, part1_line11, form1120_page1_line28) -> list:
    """Form checks: Part II line 30 column (a) = Part I line 11; column (d) = page 1 line 28."""
    diags = []
    l11 = _amt("Part I line 11", part1_line11)
    if part2["30"]["a"] != l11:
        diags.append(make("blocker", FORM, "30 (a) / Part I 11",
                          f"Part II line 30 column (a) {part2['30']['a']} does not equal Part I line 11 {l11}.",
                          "Correct Part II rows or Part I lines so the book income totals agree."))
    p1 = _amt("Form 1120 page 1 line 28", form1120_page1_line28)
    if part2["30"]["d"] != p1:
        diags.append(make("blocker", FORM, "30 (d) / page 1 28",
                          f"Part II line 30 column (d) {part2['30']['d']} does not equal page 1 line 28 {p1}.",
                          "Correct Part II or Part III tax-return amounts so they agree with page 1 line 28."))
    return diags
