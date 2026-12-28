"""Schedule K-3 (Form 1065) 2025: the partner's share of Part IV, Sections 1-3 (taxora/k3_part4_partner_share.py).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf (Part IV, page 10) and
i1065s23--2025.pdf (Partnership Instructions for Schedules K-2 and K-3, Part IV intro on the partner's share,
Section 1 lines 1-8, Section 2 lines 9-12, Section 3 lines 13-16).

Rules taken from the pinned instructions:
  - Schedule K-3 "includes each partner's share": the partnership reports "the partner's share of each item
    ... in accordance with the partner's distributive share of the underlying item" (Part IV intro). The
    default rule here is therefore pro rata: partner amount = partner's distributive share x partnership amount.
  - Part IV is reported to a direct or indirect domestic corporate partner (other than REITs, RICs and S
    corporations). Any other partner kind is refused.
  - Section 2 column (d) = (a) + (b) + (c) for lines 9-11 (the form's own words), so the partner's (d) is
    the sum of its own (a)-(c). Line 12 has column (d) only and is pro rata.
  - Line 8 (QBAI): partnership QBAI is the sum of the partner's proportionate share of the partnership's
    adjusted basis and the partner-specific QBAI basis (Regulations 1.250(b)-2(g)(2), cited in the pinned
    instructions). The partner's line 8 = share x partnership line 8 + partner-specific basis. The
    partner-specific basis is not computed here; it is a required caller entry (refused when missing).
  - Line 14 (apportionment factors): "the partner whose interest in the partnership is 10% or more uses the
    partnership's inside basis". Such a partner takes lines 14A-14E as the partnership's own amounts (not
    multiplied). The pinned text gives no rule for a partner below 10% on line 14, so that case is refused.
    Line 14F is recomputed from the copied values.
  - Lines 15 and 16 (gross receipts and R&E by SIC code) are amounts, so they are pro rata; the SIC code is kept.

Not stated in the pinned instructions, so fail closed:
  - Rounding. The instructions give no rule for rounding a partner's share to the cent. A pro rata amount
    that is not an exact cent (for example 1/3 of 100.00) is refused, and the reviewer must set the amount
    by another means. (The K-2 split in taxora/k2_part2.py uses a largest-remainder rule across all partners
    and is not applied to one partner here.)
  - Partners with a share below 10% on line 14 (see above).

Not built: the partner's Form 8993 computation and FDII deduction, the GILTI or section 951A exclusions the
partner determines (instructions, Section 1 note), the apportionment itself, and printing of Schedule K-3 Part IV.

Refused (ValueError): an unreviewed input set, a partner kind other than a domestic corporation, a share that
is not a positive whole-number fraction at most 1, a missing partner-specific QBAI basis, a line-14 share below
10%, any pro rata amount that is not an exact cent, a negative partner-specific basis.
"""
from decimal import Decimal
from fractions import Fraction

from taxora.k3_part4_section1 import LINES as SECTION1_LINES
from taxora.k3_part4_section2 import COLUMNS as SECTION2_COLUMNS, LINES as SECTION2_LINES
from taxora.k3_part4_section3 import COLUMNS as SECTION3_COLUMNS
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
PARTNER_KINDS = frozenset({"domestic_corporation"})
MIN_INSIDE_BASIS_SHARE = Fraction(1, 10)
SECTION1_PRO_RATA = tuple(line for line in SECTION1_LINES if line != "8")
SECTION2_PRO_RATA_ROWS = ("9", "10", "11")
SECTION3_PRO_RATA_13 = ("13A", "13B")
SECTION3_14_COPIED = ("14A", "14B", "14C", "14D", "14E")
SECTION3_15 = ("15A", "15B", "15C")
SECTION3_16 = ("16A", "16B", "16C")
SECTION3_KEYS = frozenset({"13A", "13B", "13C", "14A", "14B", "14C", "14D", "14E", "14F",
                           "15A", "15B", "15C", "16A", "16B", "16C"})


def _share(share):
    if type(share) is not dict or set(share) != {"numerator", "denominator"} \
            or not all(type(share[k]) is int for k in share):
        raise refuse('K3 Part4 Partner Share', 'n/a', "K-3 Part IV partner share must be {numerator, denominator} as whole numbers.", "K-3 Part IV partner share must be {numerator, denominator} as whole numbers.")
    num, den = share["numerator"], share["denominator"]
    if den <= 0 or num <= 0 or num > den:
        raise refuse('K3 Part4 Partner Share', 'n/a', "K-3 Part IV partner share must be a positive fraction at most 1.", "K-3 Part IV partner share must be a positive fraction at most 1.")
    return Fraction(num, den)


def _pro_rata(amount, f, label):
    """The partner's share of one partnership amount. Refused unless the result is an exact cent amount."""
    cents = Fraction(amount) * f * 100
    if cents.denominator != 1:
        raise refuse('K3 Part4 Partner Share', 'n/a', f"K-3 Part IV partner share of {label} ({Fraction(amount) * f}) is not an exact cent amount. "
            "The pinned instructions state no rounding rule for a single partner; set the amount by "
            "another reviewed means.", f"K-3 Part IV partner share of {label} ({Fraction(amount) * f}) is not an exact cent amount. "
            "The pinned instructions state no rounding rule for a single partner; set the amount by "
            "another reviewed means.")
    return Decimal(cents.numerator) / 100


def _entry(value, label):
    if value is None:
        raise refuse('K3 Part4 Partner Share', 'n/a', f"Missing partnership amount for {label}; enter 0.00 if none.", f"Missing partnership amount for {label}; enter 0.00 if none.")
    return money(value if isinstance(value, str) else str(value))


def part4_partner_share(*, partner_kind, share, section1, section2, section3, partner_qbai_specific, reviewed):
    """Partner's share of K-3 Part IV Sections 1-3.

    partner_kind: "domestic_corporation" (the only kind in scope).
    share: {"numerator": int, "denominator": int}, the partner's distributive share.
    section1, section2, section3: outputs of part4_section1, part4_section2 and part4_section3 for the
      partnership (reviewed inputs).
    partner_qbai_specific: the partner-specific QBAI basis (a decimal string), required for line 8.

    Returns the partner's amounts with the same keys: "1".."8", "9".."12" (each with a, b, c, d where the
    line has columns), "13A".."13C", "14A".."14F", "15A".."15C", "16A".."16C".
    """
    if reviewed is not True:
        raise refuse('K3 Part4 Partner Share', 'n/a', "K-3 Part IV partner share requires an explicitly reviewed input set.", "K-3 Part IV partner share requires an explicitly reviewed input set.")
    if partner_kind not in PARTNER_KINDS:
        raise refuse('K3 Part4 Partner Share', 'n/a', "K-3 Part IV is reported to a direct or indirect domestic corporate partner (not a REIT, RIC or "
            "S corporation); this partner kind is not in scope.", "K-3 Part IV is reported to a direct or indirect domestic corporate partner (not a REIT, RIC or "
            "S corporation); this partner kind is not in scope.")
    f = _share(share)
    if type(section1) is not dict or set(section1) != set(SECTION1_LINES):
        raise refuse('K3 Part4 Partner Share', '1', "K-3 Part IV partner share needs the Section 1 result for lines 1-8.", "K-3 Part IV partner share needs the Section 1 result for lines 1-8.")
    if type(section2) is not dict or set(section2) != set(SECTION2_LINES):
        raise refuse('K3 Part4 Partner Share', '9', "K-3 Part IV partner share needs the Section 2 result for lines 9-12.", "K-3 Part IV partner share needs the Section 2 result for lines 9-12.")
    if type(section3) is not dict or set(section3) != SECTION3_KEYS:
        raise refuse('K3 Part4 Partner Share', '13', "K-3 Part IV partner share needs the Section 3 result for lines 13-16.", "K-3 Part IV partner share needs the Section 3 result for lines 13-16.")

    out = {}
    for line in SECTION1_PRO_RATA:
        out[line] = _pro_rata(section1[line], f, f"Section 1 line {line}")

    qbai = _entry(partner_qbai_specific, "the partner-specific QBAI basis (Regulations 1.250(b)-2(g)(2))")
    if qbai < ZERO:
        raise refuse('K3 Part4 Partner Share', 'n/a', "The partner-specific QBAI basis can't be negative.", "The partner-specific QBAI basis can't be negative.")
    out["8"] = _pro_rata(section1["8"], f, "Section 1 line 8 (partnership adjusted basis)") + qbai

    for line in SECTION2_PRO_RATA_ROWS:
        cells = {c: _pro_rata(section2[line][c], f, f"Section 2 line {line} ({c})") for c in SECTION2_COLUMNS}
        out[line] = {**cells, "d": cells["a"] + cells["b"] + cells["c"]}
    out["12"] = {"d": _pro_rata(section2["12"]["d"], f, "Section 2 line 12 (d)")}

    for row in SECTION3_PRO_RATA_13:
        out[row] = {c: _pro_rata(section3[row][c], f, f"Section 3 line {row} ({c})") for c in SECTION3_COLUMNS}
    out["13C"] = {"c": _pro_rata(section3["13C"]["c"], f, "Section 3 line 13C (c)")}

    if f < MIN_INSIDE_BASIS_SHARE:
        raise refuse('K3 Part4 Partner Share', '14', "K-3 Part IV line 14 for a partner below 10%: the pinned instructions state the inside-basis rule "
            "only for a partner of 10% or more. Refused.", "K-3 Part IV line 14 for a partner below 10%: the pinned instructions state the inside-basis rule "
            "only for a partner of 10% or more. Refused.")
    for row in SECTION3_14_COPIED:
        out[row] = {c: section3[row][c] for c in SECTION3_COLUMNS}
    out["14F"] = {
        c: (out["14A"][c] + out["14B"][c]) - (out["14C"][c] + out["14D"][c] + out["14E"][c])
        for c in SECTION3_COLUMNS
    }
    for c in SECTION3_COLUMNS:
        if out["14F"][c] < ZERO:
            raise refuse('K3 Part4 Partner Share', '14F', f"K-3 Part IV line 14F ({c}) is below zero for the partner.", f"K-3 Part IV line 14F ({c}) is below zero for the partner.")

    for row in SECTION3_15:
        out[row] = {
            "sic": section3[row]["sic"],
            **{c: _pro_rata(section3[row][c], f, f"Section 3 line {row} ({c})") for c in SECTION3_COLUMNS},
        }
    for row in SECTION3_16:
        out[row] = {
            "sic": section3[row]["sic"],
            "amount": _pro_rata(section3[row]["amount"], f, f"Section 3 line {row}"),
        }
    return out
