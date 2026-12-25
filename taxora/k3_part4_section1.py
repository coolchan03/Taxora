"""Schedule K-3 (Form 1065) 2025: Part IV Section 1, lines 1-8 (DEI and QBAI for Form 8993)
(taxora/k3_part4_section1.py).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf (Part IV Section 1,
page 10, one amount column) and i1065s23--2025.pdf (Partnership Instructions for Schedules K-2 and K-3,
"Section 1 - Information To Determine Deduction Eligible Income (DEI) and Qualified Business Asset
Investment (QBAI) on Form 8993", lines 1-8).

Lines and the rule each one states in the pinned instructions:
  1   Net income (loss). May equal Analysis of Net Income (Loss) line 1. Signed (a loss is allowed).
  2a  DEI gross receipts. Gross, not negative.
  2b  DEI COGS attributable to line 2a. Not negative.
  2c  DEI properly allocated and apportioned deductions, without interest and R&E (those go on
      Section 3 lines 13 and 16). Not negative.
  3a  Net income and gain from sale or other disposition of intangible property, before interest and
      R&E, after June 16, 2025. Net amount, signed.
  3b  Net income and gain from sale or other disposition of other depreciable/amortizable/depletable
      property, before interest and R&E, after June 16, 2025. Net amount, signed.
  4   CFC dividends (partner is a U.S. shareholder), excluding amounts attributable to PTEP. Not negative.
  5   Net financial services income (section 904(d)(2)(D)), before interest and R&E. Signed.
  6   Net domestic oil and gas extraction income (section 907(c)(1)), before interest and R&E. Signed.
  7   Net foreign branch income (section 904(d)(2)(J)), before interest and R&E. Signed.
  8   Partnership QBAI, "the amount, if any": average of quarter-end adjusted bases in specified tangible
      property under Regulations section 1.250(b)-2. Not negative.

Not built: the QBAI computation itself (ADS basis, quarter-end averages and the partner-specific basis
rules are in Regulations sections 1.250(b)-2(b), (e) and (g), which are not pinned), and the
classification of income into lines 3a-7 (Regulations 1.250(b)-1 and 1.250(b)-6). Those amounts are
reviewed caller inputs. Lines 1-8 are entered per line, zero explicit, and no line is derived from
another. Partner-level exclusions (GILTI, lines 3-7 for the partner's own return) are not reported here
per the instructions.

Refused (ValueError): an unreviewed input set, a missing or unknown line, a blank entry, a negative entry
on a line that is not signed, a non-numeric or more-than-two-decimal entry.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
LINES = ("1", "2a", "2b", "2c", "3a", "3b", "4", "5", "6", "7", "8")
SIGNED = frozenset({"1", "3a", "3b", "5", "6", "7"})
NONNEGATIVE = frozenset({"2a", "2b", "2c", "4", "8"})


def part4_section1(*, lines, reviewed):
    """lines: {"1": x, "2a": x, ..., "8": x} with x a decimal string (or None, refused).

    Returns {line: Decimal} for every line 1-8, two decimal places.
    """
    if reviewed is not True:
        raise refuse('K3 Part4 Section1', 'n/a', "K-3 Part IV Section 1 requires an explicitly reviewed input set.", "K-3 Part IV Section 1 requires an explicitly reviewed input set.")
    unknown = sorted(set(lines) - set(LINES))
    if unknown:
        raise refuse('K3 Part4 Section1', '1', f"K-3 Part IV Section 1 has no line {', '.join(unknown)}; use lines 1-8.", f"K-3 Part IV Section 1 has no line {', '.join(unknown)}; use lines 1-8.")
    missing = [line for line in LINES if line not in lines]
    if missing:
        raise refuse('K3 Part4 Section1', 'see message', "K-3 Part IV Section 1 needs lines " + ", ".join(LINES) + "; missing "
            + ", ".join(missing) + ". Enter 0.00 if none.", "K-3 Part IV Section 1 needs lines " + ", ".join(LINES) + "; missing "
            + ", ".join(missing) + ". Enter 0.00 if none.")
    out = {}
    for line in LINES:
        value = lines[line]
        label = f"Part IV Section 1 line {line}"
        if value is None:
            raise refuse('K3 Part4 Section1', 'n/a', f"Missing K-3 {label}; enter 0.00 if none.", f"Missing K-3 {label}; enter 0.00 if none.")
        amount = money(value if isinstance(value, str) else str(value))
        if line in NONNEGATIVE and amount < ZERO:
            raise refuse('K3 Part4 Section1', 'n/a', f"K-3 {label} can't be negative.", f"K-3 {label} can't be negative.")
        out[line] = amount
    return out
