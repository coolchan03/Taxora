"""Schedule M-3 (Form 1120), Part II: reconciliation of net income (loss) per income statement of includible
corporations with taxable income per return.

Sources and licence:
- Captions and line numbers: the printed Schedule M-3 (Form 1120), Rev. 12-2019, in
  references/federal/irs/2025/f1120sm3--rev-2019-12.pdf (the revision the 2025 instructions i1120sm3--rev.pdf
  name for 2025 filing). U.S. government work.
- OpenTaxSolver has no Schedule M-3 code; nothing is copied from it.

Columns: (a) income (loss) per income statement, (b) temporary differences, (c) permanent differences,
(d) income (loss) per tax return. The sign convention of each column is set by the instructions, which this
module does not restate; amounts are printed as entered, never recomputed across columns.

Rules enforced here:
- Only printed line keys are accepted; unknown keys are refused. Lines 23a through 23g are printed separately.
- A line with no value prints MISSING, never 0.00.
- Line 30 is checked against the printed notes: column (a) must equal Part I, line 11, and column (d) must equal
  Form 1120, page 1, line 28. A mismatch is reported, never overwritten.
- Line 26 (total of lines 1 through 25) and line 27 (from Part III, line 39) are entered, not computed here.
  Part III is a separate module.
"""
from taxora.money import money

PART2_COLUMNS = ("(a) Income (loss) per income statement", "(b) Temporary differences",
                 "(c) Permanent differences", "(d) Income (loss) per tax return")

# (key, caption). Captions are printed text, dot leaders removed.
PART2_LINES = (
    ("1", "Income (loss) from equity method foreign corporations"),
    ("2", "Gross foreign dividends not previously taxed"),
    ("3", "Subpart F, QEF, and similar income inclusions"),
    ("4", "Gross-up for foreign taxes deemed paid"),
    ("5", "Gross foreign distributions previously taxed"),
    ("6", "Income (loss) from equity method U.S. corporations"),
    ("7", "U.S. dividends not eliminated in tax consolidation"),
    ("8", "Minority interest for includible corporations"),
    ("9", "Income (loss) from U.S. partnerships"),
    ("10", "Income (loss) from foreign partnerships"),
    ("11", "Income (loss) from other pass-through entities"),
    ("12", "Items relating to reportable transactions"),
    ("13", "Interest income (see instructions)"),
    ("14", "Total accrual to cash adjustment"),
    ("15", "Hedging transactions"),
    ("16", "Mark-to-market income (loss)"),
    ("17", "Cost of goods sold (see instructions)"),
    ("18", "Sale versus lease (for sellers and/or lessors)"),
    ("19", "Section 481(a) adjustments"),
    ("20", "Unearned/deferred revenue"),
    ("21", "Income recognition from long-term contracts"),
    ("22", "Original issue discount and other imputed interest"),
    ("23a", "Income statement gain/loss on sale, exchange, abandonment, worthlessness, or other disposition of "
            "assets other than inventory and pass-through entities"),
    ("23b", "Gross capital gains from Schedule D, excluding amounts from pass-through entities"),
    ("23c", "Gross capital losses from Schedule D, excluding amounts from pass-through entities, abandonment "
            "losses, and worthless stock losses"),
    ("23d", "Net gain/loss reported on Form 4797, line 17, excluding amounts from pass-through entities, "
            "abandonment losses, and worthless stock losses"),
    ("23e", "Abandonment losses"),
    ("23f", "Worthless stock losses (attach statement)"),
    ("23g", "Other gain/loss on disposition of assets other than inventory"),
    ("24", "Capital loss limitation and carryforward used"),
    ("25", "Other income (loss) items with differences (attach statement)"),
    ("26", "Total income (loss) items. Combine lines 1 through 25"),
    ("27", "Total expense/deduction items (from Part III, line 39)"),
    ("28", "Other items with no differences"),
    ("29a", "Mixed groups, see instructions. All others, combine lines 26 through 28"),
    ("29b", "PC insurance subgroup reconciliation totals"),
    ("29c", "Life insurance subgroup reconciliation totals"),
    ("30", "Reconciliation totals. Combine lines 29a through 29c"),
)

_KEYS = {k for k, _ in PART2_LINES}


class M3Part2Error(ValueError):
    """Raised for an unknown line or a malformed column entry."""


def _money(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _cells(value):
    """A line has four cells; a missing cell is None. Accepts a 4-tuple or a dict with keys a/b/c/d."""
    if isinstance(value, dict):
        return tuple(value.get(c) for c in "abcd")
    if len(value) != 4:
        raise M3Part2Error("Part II lines take four column values (a), (b), (c), (d).")
    return tuple(value)


def check_line_30(values, part1_line_11=None, form1120_line_28=None):
    """Return a list of mismatch messages for line 30; an empty list means the printed notes agree or cannot be checked."""
    problems = []
    row = values.get("30")
    if row is None:
        return problems
    a, _, _, d = _cells(row)
    if part1_line_11 is not None and a is not None and _money(a) != _money(part1_line_11):
        problems.append(f"Line 30 column (a) is {a} but Part I, line 11 is {part1_line_11}.")
    if form1120_line_28 is not None and d is not None and _money(d) != _money(form1120_line_28):
        problems.append(f"Line 30 column (d) is {d} but Form 1120, page 1, line 28 is {form1120_line_28}.")
    return problems


def render_part2(values, *, entity_name, ein, part1_line_11=None, form1120_line_28=None):
    """Return printable text for Schedule M-3 (Form 1120), Part II. values maps printed keys to 4-tuples."""
    unknown = [k for k in values if k not in _KEYS]
    if unknown:
        raise M3Part2Error(f"Schedule M-3 Part II line {unknown[0]!r} is not a printed line; refusing it.")
    out = [
        "Schedule M-3 (Form 1120) (Rev. 12-2019) - Part II: Reconciliation of Net Income (Loss) per Income Statement "
        "with Taxable Income per Return",
        f"Name of corporation: {entity_name}    Employer identification number: {ein}",
        "-" * 130,
        f"{'Line':>5}  {'Caption':<70}" + "".join(f"{c[:16]:>18}" for c in ("(a)", "(b)", "(c)", "(d)")),
    ]
    for key, caption in PART2_LINES:
        if key in values:
            cells = _cells(values[key])
            shown = ["MISSING" if c is None else format(_money(c), ".2f") for c in cells]
        else:
            shown = ["MISSING"] * 4
        out.append(f"{key:>5}  {caption:<70}" + "".join(f"{s:>18}" for s in shown))
    problems = check_line_30(values, part1_line_11, form1120_line_28)
    out.extend(f"CHECK: {p}" for p in problems)
    return "\n".join(out) + "\n"
