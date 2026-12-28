"""Schedule M-3 (Form 1065) Parts II and III reconciliation, tax year 2025.

Line numbers and captions are quoted from Schedule M-3 (Form 1065) (Rev. December
2021), the revision used for 2025, as printed in the IRS Assurance Testing System
2025 Form 1065 packet https://www.irs.gov/pub/irs-wi/TY25-F1065-ats-scenario03.pdf
(read 2026-12-14); pinned locally as f1065sm3 (SHA-256 e4089c97...).

Form and instruction rules used:
- Part II line 23 combines lines 1 through 22 (21a-21g each count once).
- Part III line 31 combines lines 1 through 30 and is entered on Part II line 24,
  "reporting positive amounts as negative and negative amounts as positive".
- Part II line 26 combines lines 23 through 25.
- Part II line 26 column (a) must equal Part I line 11, and column (d) must equal
  line 1 of the Analysis of Net Income (Loss) (Instructions for Schedule M-3
  (Form 1065), Rev. 11/2023, Part II).
- On every row, the difference between column (a) and column (d) is the
  temporary difference (b) plus the permanent difference (c); so a+b+c=d.
- Line 25 "Other items with no differences" carries no column (b) or (c) amount.
- Line 21a column (a) holds all income statement gains and losses on the disposition
  of assets (other than inventory and pass-through entities), and that amount is
  reversed in column (b) or (c) (Instructions for Schedule M-3 (Form 1065), Rev.
  11/2023, line 21a). So line 21a column (d) is zero, and lines 21b-21g, which
  report the tax amounts, carry nothing in column (a).

Every printed row is required with all four columns (enter 0.00 for blank);
missing or unknown rows are refused rather than zeroed. Which cells the printed
form shades is not checked here. These are calculations, not a fileable form.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money
from taxora.source_registry import require_verified
from .diagnostics import refuse

FORM = "Schedule M-3 (Form 1065)"
SOURCE = "Schedule M-3 (Form 1065) (Rev. December 2021), IRS ATS 2025 packet https://www.irs.gov/pub/irs-wi/TY25-F1065-ats-scenario03.pdf"
ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c", "d")

PART2_CAPTIONS = {
    "1": "Income (loss) from equity method foreign corporations",
    "2": "Gross foreign dividends not previously taxed",
    "3": "Subpart F, QEF, and similar income inclusions",
    "4": "Gross foreign distributions previously taxed",
    "5": "Income (loss) from equity method U.S. corporations",
    "6": "U.S. dividends",
    "7": "Income (loss) from U.S. partnerships",
    "8": "Income (loss) from foreign partnerships",
    "9": "Income (loss) from other pass-through entities",
    "10": "Items relating to reportable transactions",
    "11": "Interest income (see instructions)",
    "12": "Total accrual to cash adjustment",
    "13": "Hedging transactions",
    "14": "Mark-to-market income (loss)",
    "15": "Cost of goods sold (see instructions)",
    "16": "Sale versus lease (for sellers and/or lessors)",
    "17": "Section 481(a) adjustments",
    "18": "Unearned/deferred revenue",
    "19": "Income recognition from long-term contracts",
    "20": "Original issue discount and other imputed interest",
    "21a": "Income statement gain/loss on sale, exchange, abandonment, worthlessness, or other "
           "disposition of assets other than inventory and pass-through entities",
    "21b": "Gross capital gains from Schedule D, excluding amounts from pass-through entities",
    "21c": "Gross capital losses from Schedule D, excluding amounts from pass-through entities, "
           "abandonment losses, and worthless stock losses",
    "21d": "Net gain/loss reported on Form 4797, line 17, excluding amounts from pass-through "
           "entities, abandonment losses, and worthless stock losses",
    "21e": "Abandonment losses",
    "21f": "Worthless stock losses (attach statement)",
    "21g": "Other gain/loss on disposition of assets other than inventory",
    "22": "Other income (loss) items with differences (attach statement)",
    "23": "Total income (loss) items. Combine lines 1 through 22",
    "24": "Total expense/deduction items. (From Part III, line 31) (see instructions)",
    "25": "Other items with no differences",
    "26": "Reconciliation totals. Combine lines 23 through 25",
}

PART3_CAPTIONS = {
    "1": "State and local current income tax expense",
    "2": "State and local deferred income tax expense",
    "3": "Foreign current income tax expense (other than foreign withholding taxes)",
    "4": "Foreign deferred income tax expense",
    "5": "Equity-based compensation",
    "6": "Meals and entertainment",
    "7": "Fines and penalties",
    "8": "Judgments, damages, awards, and similar costs",
    "9": "Guaranteed payments",
    "10": "Pension and profit-sharing",
    "11": "Other post-retirement benefits",
    "12": "Deferred compensation",
    "13": "Charitable contribution of cash and tangible property",
    "14": "Charitable contribution of intangible property",
    "15": "Organizational expenses as per Regulations section 1.709-2(a)",
    "16": "Syndication expenses as per Regulations section 1.709-2(b)",
    "17": "Current year acquisition/reorganization investment banking fees",
    "18": "Current year acquisition/reorganization legal and accounting fees",
    "19": "Amortization/impairment of goodwill",
    "20": "Amortization of acquisition, reorganization, and startup costs",
    "21": "Other amortization or impairment write-offs",
    "22": "Reserved for future use",
    "23a": "Depletion—oil & gas",
    "23b": "Depletion—other than oil & gas",
    "24": "Intangible drilling and development costs (IDC)",
    "25": "Depreciation",
    "26": "Bad debt expense",
    "27": "Interest expense (see instructions)",
    "28": "Purchase versus lease (for purchasers and/or lessees)",
    "29": "Research and development costs",
    "30": "Other expense/deduction items with differences (attach statement)",
    "31": "Total expense/deduction items. Combine lines 1 through 30. Enter here and on Part II, "
          "line 24, reporting positive amounts as negative and negative amounts as positive",
}

PART2_INPUT_ROWS = tuple(k for k in PART2_CAPTIONS if k not in ("23", "24", "26"))
PART3_INPUT_ROWS = tuple(k for k in PART3_CAPTIONS if k != "31")


def _amt(label, value):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise refuse(FORM, 'n/a', f"Missing {FORM} input: {label}.", f"Missing {FORM} input: {label}.")
    if isinstance(value, bool):
        raise refuse(FORM, 'n/a', f"{FORM} {label} must be an amount.", f"{FORM} {label} must be an amount.")
    return money(str(value) if isinstance(value, Decimal) else value)


def _rows(part, rows, required):
    if type(rows) is not dict:
        raise refuse(FORM, 'n/a', f"{FORM} {part} rows must be a mapping of line to columns.", f"{FORM} {part} rows must be a mapping of line to columns.")
    unknown = sorted(set(rows) - set(required))
    if unknown:
        raise refuse(FORM, 'see message', f"{FORM} {part} line {unknown[0]} is not an input line.", f"{FORM} {part} line {unknown[0]} is not an input line.")
    missing = [k for k in required if k not in rows]
    if missing:
        raise refuse(FORM, 'see message', f"{FORM} {part} line {missing[0]} is missing; enter 0.00 in each column for a blank line.", f"{FORM} {part} line {missing[0]} is missing; enter 0.00 in each column for a blank line.")
    out = {}
    for key in required:
        cols = rows[key]
        if type(cols) is not dict or set(cols) != set(COLUMNS):
            raise refuse(FORM, 'see message', f"{FORM} {part} line {key} needs exactly columns a, b, c and d.", f"{FORM} {part} line {key} needs exactly columns a, b, c and d.")
        out[key] = {c: _amt(f"{part} line {key} column ({c})", cols[c]) for c in COLUMNS}
    if part == "Part III" and out["22"] != {c: ZERO for c in COLUMNS}:
        raise refuse(FORM, '22', f"{FORM} Part III line 22 is reserved for future use; it must be zero.", f"{FORM} Part III line 22 is reserved for future use; it must be zero.")
    return out


def _sum(rows, keys):
    return {c: sum((rows[k][c] for k in keys), ZERO) for c in COLUMNS}


def _row_identity(part, rows, diagnostics):
    for key, cols in rows.items():
        if cols["a"] + cols["b"] + cols["c"] != cols["d"]:
            diagnostics.append(make(
                "blocker", FORM, f"{part} line {key}",
                f"{part} line {key}: column (a) {cols['a']} plus (b) {cols['b']} plus (c) {cols['c']} "
                f"does not equal column (d) {cols['d']}.",
                "Split the book-tax difference on this line into its temporary and permanent parts.",
            ))


def reconcile_parts2_3(*, part2_rows, part3_rows, part1_line11, analysis_line1):
    """Compute Part III line 31, Part II lines 23, 24 and 26, and the ties."""
    require_verified("f1065sm3", 2025)
    require_verified("i1065sm3", 2025)
    p2 = _rows("Part II", part2_rows, PART2_INPUT_ROWS)
    p3 = _rows("Part III", part3_rows, PART3_INPUT_ROWS)
    if p2["25"]["b"] != ZERO or p2["25"]["c"] != ZERO:
        raise refuse(FORM, '25', f"{FORM} Part II line 25 is for items with no differences; columns (b) and (c) must be zero.", f"{FORM} Part II line 25 is for items with no differences; columns (b) and (c) must be zero.")
    diagnostics = []
    if p2["21a"]["d"] != ZERO:
        diagnostics.append(make(
            "blocker", FORM, "Part II line 21a column (d)",
            f"Part II line 21a column (d) is {p2['21a']['d']}; the income statement amount on line 21a "
            "is reversed in column (b) or (c), and tax gains and losses go on lines 21b-21g.",
            "Move the tax amount to lines 21b-21g.",
        ))
    for key in ("21b", "21c", "21d", "21e", "21f", "21g"):
        if p2[key]["a"] != ZERO:
            diagnostics.append(make(
                "blocker", FORM, f"Part II line {key} column (a)",
                f"Part II line {key} column (a) is {p2[key]['a']}; income statement gains and losses on "
                "dispositions are all reported on line 21a, column (a).",
                "Move the income statement amount to line 21a, column (a).",
            ))
    _row_identity("Part III", p3, diagnostics)
    _row_identity("Part II", p2, diagnostics)
    line31 = _sum(p3, PART3_INPUT_ROWS)
    line23 = _sum(p2, [k for k in PART2_INPUT_ROWS if k != "25"])
    line24 = {c: -line31[c] for c in COLUMNS}
    line26 = {c: line23[c] + line24[c] + p2["25"][c] for c in COLUMNS}
    eleven = _amt("Part I line 11", part1_line11)
    analysis = _amt("Analysis of Net Income (Loss) line 1", analysis_line1)
    if line26["a"] != eleven:
        diagnostics.append(make(
            "blocker", FORM, "Part II line 26 column (a) / Part I line 11",
            f"Part II line 26 column (a) {line26['a']} does not equal Part I line 11 {eleven}.",
            "Correct the income statement amounts in column (a) of Parts II and III.",
        ))
    if line26["d"] != analysis:
        diagnostics.append(make(
            "blocker", FORM, "Part II line 26 column (d) / Analysis line 1",
            f"Part II line 26 column (d) {line26['d']} does not equal Analysis of Net Income (Loss) "
            f"line 1 {analysis}.",
            "Correct the tax return amounts in column (d) of Parts II and III.",
        ))
    part2 = dict(p2)
    part2.update({"23": line23, "24": line24, "26": line26})
    part3 = dict(p3)
    part3["31"] = line31
    return {"part2": part2, "part3": part3, "reconciled": not diagnostics,
            "diagnostics": diagnostics, "source": SOURCE, "tax_year": 2025,
            "source_form": FORM}
