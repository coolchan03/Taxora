"""Schedule M-3 (Form 1120), Part III: reconciliation of net income (loss) per income statement of includible
corporations with taxable income per return, expense/deduction items.

Sources and licence:
- Captions and line numbers: the printed Schedule M-3 (Form 1120), Rev. 12-2019, in
  references/federal/irs/2025/f1120sm3--rev-2019-12.pdf (the revision the 2025 instructions i1120sm3--rev.pdf
  name for 2025 filing). U.S. government work.
- OpenTaxSolver has no Schedule M-3 code; nothing is copied from it.

Columns: (a) expense per income statement, (b) temporary differences, (c) permanent differences,
(d) deduction per tax return. Line 29 is printed as "Reserved" and takes no entry.

Rules enforced here:
- Only printed line keys are accepted; unknown keys are refused.
- A line with no value prints MISSING, never 0.00.
- Line 39 is the total of lines 1 through 38. The printed caption says it is entered on Part II, line 27 with
  the sign reversed (positive amounts shown as negative there). check_part2_line_27 applies that rule per column.
  A mismatch is reported, never overwritten. Line 39 itself is entered, not computed here.
"""
from taxora.money import money

PART3_COLUMNS = ("(a) Expense per income statement", "(b) Temporary differences", "(c) Permanent differences",
                 "(d) Deduction per tax return")

PART3_LINES = (
    ("1", "U.S. current income tax expense"),
    ("2", "U.S. deferred income tax expense"),
    ("3", "State and local current income tax expense"),
    ("4", "State and local deferred income tax expense"),
    ("5", "Foreign current income tax expense (other than foreign withholding taxes)"),
    ("6", "Foreign deferred income tax expense"),
    ("7", "Foreign withholding taxes"),
    ("8", "Interest expense (see instructions)"),
    ("9", "Stock option expense"),
    ("10", "Other equity-based compensation"),
    ("11", "Meals and entertainment"),
    ("12", "Fines and penalties"),
    ("13", "Judgments, damages, awards, and similar costs"),
    ("14", "Parachute payments"),
    ("15", "Compensation with section 162(m) limitation"),
    ("16", "Pension and profit-sharing"),
    ("17", "Other post-retirement benefits"),
    ("18", "Deferred compensation"),
    ("19", "Charitable contribution of cash and tangible property"),
    ("20", "Charitable contribution of intangible property"),
    ("21", "Charitable contribution limitation/carryforward"),
    ("22", "Domestic production activities deduction (see instructions)"),
    ("23", "Current year acquisition or reorganization investment banking fees"),
    ("24", "Current year acquisition or reorganization legal and accounting fees"),
    ("25", "Current year acquisition/reorganization other costs"),
    ("26", "Amortization/impairment of goodwill"),
    ("27", "Amortization of acquisition, reorganization, and start-up costs"),
    ("28", "Other amortization or impairment write-offs"),
    ("29", "Reserved"),
    ("30", "Depletion"),
    ("31", "Depreciation"),
    ("32", "Bad debt expense"),
    ("33", "Corporate owned life insurance premiums"),
    ("34", "Purchase versus lease (for purchasers and/or lessees)"),
    ("35", "Research and development costs"),
    ("36", "Section 118 exclusion (attach statement)"),
    ("37", "Section 162(r)--FDIC premiums paid by certain large financial institutions (see instructions)"),
    ("38", "Other expense/deduction items with differences (attach statement)"),
    ("39", "Total expense/deduction items. Combine lines 1 through 38. Enter here and on Part II, line 27, "
           "reporting positive amounts as negative and negative amounts as positive"),
)

_KEYS = {k for k, _ in PART3_LINES}
RESERVED = frozenset({"29"})


class M3Part3Error(ValueError):
    """Raised for an unknown line, a reserved line with an entry, or a malformed column entry."""


def _money(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _cells(value):
    if isinstance(value, dict):
        return tuple(value.get(c) for c in "abcd")
    if len(value) != 4:
        raise M3Part3Error("Part III lines take four column values (a), (b), (c), (d).")
    return tuple(value)


def check_part2_line_27(part3_line_39, part2_line_27):
    """Compare Part II line 27 with Part III line 39, column by column, with the printed sign reversal.

    Returns a list of mismatch messages. Empty means agreement or nothing to compare.
    """
    if part3_line_39 is None or part2_line_27 is None:
        return []
    problems = []
    p3 = _cells(part3_line_39)
    p2 = _cells(part2_line_27)
    for col, a, b in zip("abcd", p2, p3):
        if a is None or b is None:
            continue
        if _money(a) != -_money(b):
            problems.append(f"Part II line 27 column ({col}) is {a} but Part III line 39 column ({col}) is {b}; "
                            f"they must be equal and opposite.")
    return problems


def render_part3(values, *, entity_name, ein, part2_line_27=None):
    """Return printable text for Schedule M-3 (Form 1120), Part III. values maps printed keys to 4-tuples."""
    unknown = [k for k in values if k not in _KEYS]
    if unknown:
        raise M3Part3Error(f"Schedule M-3 Part III line {unknown[0]!r} is not a printed line; refusing it.")
    for k in RESERVED:
        if k in values:
            raise M3Part3Error(f"Schedule M-3 Part III line {k} is reserved; it takes no entry.")
    out = [
        "Schedule M-3 (Form 1120) (Rev. 12-2019) - Part III: Reconciliation of Net Income (Loss) per Income Statement "
        "with Taxable Income per Return--Expense/Deduction Items",
        f"Name of corporation: {entity_name}    Employer identification number: {ein}",
        "-" * 130,
        f"{'Line':>5}  {'Caption':<70}" + "".join(f"{c:>18}" for c in ("(a)", "(b)", "(c)", "(d)")),
    ]
    for key, caption in PART3_LINES:
        if key in RESERVED:
            out.append(f"{key:>5}  {caption:<70}" + "".join(f"{'':>18}" for _ in range(4)))
            continue
        if key in values:
            cells = _cells(values[key])
            shown = ["MISSING" if c is None else format(_money(c), ".2f") for c in cells]
        else:
            shown = ["MISSING"] * 4
        out.append(f"{key:>5}  {caption:<70}" + "".join(f"{s:>18}" for s in shown))
    problems = check_part2_line_27(values.get("39"), part2_line_27)
    out.extend(f"CHECK: {p}" for p in problems)
    return "\n".join(out) + "\n"
