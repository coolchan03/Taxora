"""Form 990-T (2025) Exempt Organization Business Income Tax Return: Part I (lines 1-11), Part II tax
computation (corporation at 21%, or trust on the Tax Rate Schedule for Trusts), and Part III tax and payments
(lines 1a-10).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f990t--2025.pdf Parts I-III;
i990t--2025.pdf (line 8: specific deduction of $1,000, one per organization; line 9: trusts only, section
199A, entered; Part II line 1: 21%; line 2 and the Tax Rate Schedule for Trusts printed in the instructions).
  Part I: 3 = 1 + 2 (2 reserved, 0); 5 = 3 - 4; 7 = 5 - 6; 10 = 8 + 9; 11 = max(7 - 10, 0).
  Part II: 1 = 21% x Part I line 11 (corporations); 2 = trust schedule tax (trusts); 7 = 1 (or 2) + 3 + 4a +
    4b + 5 + 6. Trust schedule: to 3,150 10%; 3,150-11,450 315 + 24% over 3,150; 11,450-15,650 2,307 + 35%
    over 11,450; above 15,650 3,777 + 37% over 15,650.
  Part III: 1e = 1a + 1b + 1c + 1d; 2 = Part II line 7 - 1e; 3f = 3a + 3b + 3c + 3d + 3e; 4 = 2 + 3f;
    7 = 6a + ... + 6k; 9 = 4 + 5a + 5b + 8 - 7 when positive; 10 = 7 - (4 + 5a + 5b + 8) when positive.
Line 4 (charitable contributions), line 6 (the pre-2018 NOL deduction), line 1 (UBTI from all unrelated
businesses, built up by Schedule A) and every Part II/III entry line are caller inputs. The line 4 limitation
(Appendix B) and the NOL limits aren't computed: the caller states they were applied.

Refused (ValueError): negative entries; a reserved line with an amount; credits above the tax (Part III line
2 below zero); a trust that uses Schedule D (Form 1041) rates for capital gains and dividends (not built);
an organization type other than "corporation" or "trust"; section 199A on a corporation; a missing entry;
an unreviewed input set or limits not stated as applied.
Not built: Schedules A, B, C, E, F, G, I, J, K, M, N; Form 8995 for the 199A amount; the proxy tax
computation; the AMT; the multiple-line payment credit detail.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
RATE_CORP = Decimal("0.21")
SPECIFIC_DEDUCTION = Decimal("1000.00")
TRUST_BRACKETS = (  # (over, base tax, rate)
    (Decimal("0"), Decimal("0"), Decimal("0.10")),
    (Decimal("3150"), Decimal("315"), Decimal("0.24")),
    (Decimal("11450"), Decimal("2307"), Decimal("0.35")),
    (Decimal("15650"), Decimal("3777"), Decimal("0.37")),
)
PAYMENT_LINES = ("6a", "6b", "6c", "6d", "6e", "6f", "6g", "6h", "6i", "6j", "6k")


def _amt(label, value):
    if value is None:
        raise refuse('Form 990T', 'n/a', f"Missing Form 990-T entry: {label}; enter 0 if none.", f"Missing Form 990-T entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('Form 990T', 'n/a', f"Form 990-T {label} can't be negative.", f"Form 990-T {label} can't be negative.")
    return amount


def trust_tax(taxable):
    over, base, rate = [b for b in TRUST_BRACKETS if taxable >= b[0]][-1]
    return (base + rate * (taxable - over)).quantize(CENT, rounding=ROUND_HALF_UP)


def form990t(*, org_type, line1, line4, line6, line9_199a="0", proxy_tax="0", line4a="0",
             line4b="0", amt="0", line6_tax="0", credits, line3_amounts, line5a="0", line5b="0",
             payments, line8_penalty="0", uses_schedule_d=False, limits_applied, reviewed):
    """credits: {"1a","1b","1c","1d"}; line3_amounts: {"3a","3b","3c","3d","3e"}; payments: {"6a".."6k"}."""
    if reviewed is not True:
        raise refuse('Form 990T', 'n/a', "Form 990-T requires an explicitly reviewed input set.", "Form 990-T requires an explicitly reviewed input set.")
    if limits_applied is not True:
        raise refuse('Form 990T', '4', "Form 990-T: state that the line 4 charitable limit and the line 6 NOL "
                         "limits were applied (limits_applied=True); they aren't computed here.", "Form 990-T: state that the line 4 charitable limit and the line 6 NOL "
                         "limits were applied (limits_applied=True); they aren't computed here.")
    if org_type not in ("corporation", "trust"):
        raise refuse('Form 990T', 'n/a', "Form 990-T org_type must be 'corporation' or 'trust'.", "Form 990-T org_type must be 'corporation' or 'trust'.")
    if uses_schedule_d:
        raise refuse('Form 990T', '2', "Form 990-T Part II line 2 using Schedule D (Form 1041) isn't built.", "Form 990-T Part II line 2 using Schedule D (Form 1041) isn't built.")
    l1, l4, l6 = _amt("Part I line 1", line1), _amt("Part I line 4", line4), _amt("Part I line 6", line6)
    l3 = l1  # line 2 is reserved for future use
    l5 = l3 - l4
    if l5 < 0:
        raise refuse('Form 990T', '4', "Form 990-T Part I line 4 can't be more than line 3.", "Form 990-T Part I line 4 can't be more than line 3.")
    l7 = l5 - l6
    if l7 < 0:
        raise refuse('Form 990T', '6', "Form 990-T Part I line 6 can't be more than line 5.", "Form 990-T Part I line 6 can't be more than line 5.")
    l9 = _amt("Part I line 9", line9_199a)
    if l9 and org_type != "trust":
        raise refuse('Form 990T', '9', "Form 990-T Part I line 9 (section 199A) is for trusts only.", "Form 990-T Part I line 9 (section 199A) is for trusts only.")
    l10 = SPECIFIC_DEDUCTION + l9
    l11 = max(l7 - l10, ZERO)
    if org_type == "corporation":
        base = (l11 * RATE_CORP).quantize(CENT, rounding=ROUND_HALF_UP)
    else:
        base = trust_tax(l11)
    p2_7 = base + _amt("Part II line 3", proxy_tax) + _amt("Part II line 4a", line4a) \
        + _amt("Part II line 4b", line4b) + _amt("Part II line 5", amt) \
        + _amt("Part II line 6", line6_tax)
    cr = {k: _amt(f"Part III line {k}", credits.get(k)) for k in ("1a", "1b", "1c", "1d")}
    l1e = sum(cr.values(), ZERO)
    p3_2 = p2_7 - l1e
    if p3_2 < 0:
        raise refuse('Form 990T', '1e', "Form 990-T Part III credits (line 1e) can't be more than Part II line 7.", "Form 990-T Part III credits (line 1e) can't be more than Part II line 7.")
    l3f = sum((_amt(f"Part III line {k}", line3_amounts.get(k)) for k in
               ("3a", "3b", "3c", "3d", "3e")), ZERO)
    p3_4 = p3_2 + l3f
    pay = sum((_amt(f"Part III line {k}", payments.get(k)) for k in PAYMENT_LINES), ZERO)
    owed = p3_4 + _amt("Part III line 5a", line5a) + _amt("Part III line 5b", line5b) \
        + _amt("Part III line 8", line8_penalty)
    return {"part1": {"3": l3, "5": l5, "7": l7, "10": l10, "11": l11},
            "part2": {"1_or_2": base, "7": p2_7},
            "part3": {"1e": l1e, "2": p3_2, "3f": l3f, "4": p3_4, "7": pay,
                      "9": owed - pay if owed > pay else ZERO,
                      "10": pay - owed if pay > owed else ZERO}}
