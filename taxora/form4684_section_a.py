"""Form 4684 (2025) Section A, personal-use property casualties and thefts: lines 2-12 per event, lines 13-18 across events,
with Worksheet 1-1 (losses not attributable to a federally declared disaster).

Sources (pinned): f4684--2025 and i4684 (Line 14, Worksheet 1-1, Line 15), data/irs-v1-sources-sha256.json.
  per property column: line 4 gain = line 3 - line 2 when line 3 is more (lines 5-9 skipped); otherwise line 7 = 5 - 6,
  line 8 = smaller of 2 and 7, line 9 = 8 - 3, not below zero. Line 10 = sum of line 9; line 11 = $100 ($500 when the
  qualified disaster loss rules apply); line 12 = 10 - 11, not below zero (a separate Form 4684 per event).
  line 13 = sum of line 4; line 14 = sum of line 12 (Worksheet 1-1 when losses are not from a federally declared disaster:
  W1 = those lines 12; W2 = disaster lines 12; W3 = smaller of W1 and line 13; line 14 = W2 + W3);
  line 15: line 13 more than 14 = net gain (to Schedule D, no deduction); equal = 0; line 13 less than 14 with qualified
  disaster losses = smaller of (14 - 13) and the qualified disaster line 12 total; otherwise 0;
  line 16 = 14 - (13 + 15); line 17 = 10% of AGI (Form 1040 line 11b); line 18 = 16 - 17, not below zero.
Refused (ValueError): estates and trusts (line 17 instructions); more than four properties in an event; negative amounts;
a loss in an event not marked federally declared whose Worksheet 1-1 input isn't given; line 3 or basis missing; an
unreviewed input; a qualified disaster loss not also marked federally declared.
Entered, not computed: basis, reimbursements, fair market values, AGI.
Not built: Section B and C (business property, Ponzi-type losses), the later-year reimbursement rules, the 6251 interplay.

tax_year=2026: f4684--2026.pdf (sha256 3959d42d..., data/irs-2026-pdf-sha256.json). The loss exception covers federally declared or state-declared disasters (federally_declared=True means either). A qualified disaster loss goes to Schedule A line 17b, line 18 to line 16. When line 13 is zero, other personal losses are not deductible; when line 13 and other losses are both above zero the path is refused, because Worksheet 1-1 is in the 2026 instructions, which are not pinned.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 4684', 'n/a', f"Form 4684 {label} cannot be negative.", f"Form 4684 {label} cannot be negative.")
    return m


def event(*, properties, federally_declared, qualified_disaster=False):
    """properties: list of up to four dicts {"basis","reimbursement","fmv_before","fmv_after"} (strings)."""
    if not 1 <= len(properties) <= 4:
        raise refuse('Form 4684', 'n/a', "Form 4684 Section A allows one to four properties per event.", "Form 4684 Section A allows one to four properties per event.")
    if qualified_disaster and not federally_declared:
        raise refuse('Form 4684', 'n/a', "Form 4684 a qualified disaster loss must also be attributable to a federally declared disaster.", "Form 4684 a qualified disaster loss must also be attributable to a federally declared disaster.")
    gain = loss = ZERO
    cols = []
    for p in properties:
        l2, l3 = _a("line 2", p["basis"]), _a("line 3", p["reimbursement"])
        if l3 > l2:
            l4 = l3 - l2
            gain += l4
            cols.append({"line2": l2, "line3": l3, "line4": l4})
            continue
        l5, l6 = _a("line 5", p["fmv_before"]), _a("line 6", p["fmv_after"])
        l7 = max(ZERO, l5 - l6)
        l8 = min(l2, l7)
        l9 = max(ZERO, l8 - l3)
        loss += l9
        cols.append({"line2": l2, "line3": l3, "line4": ZERO, "line7": l7, "line8": l8, "line9": l9})
    l11 = Decimal(500) if qualified_disaster else Decimal(100)
    l12 = max(ZERO, loss - l11) if loss > 0 else ZERO
    return {"cols": cols, "line4": gain, "line10": loss, "line11": l11, "line12": l12,
            "federally_declared": federally_declared, "qualified_disaster": qualified_disaster}


def summary(events, *, agi, estate_or_trust=False, reviewed, tax_year=2025):
    if reviewed is not True:
        raise refuse('Form 4684', 'n/a', "Form 4684 requires an explicitly reviewed input set.", "Form 4684 requires an explicitly reviewed input set.")
    if estate_or_trust:
        raise refuse('Form 4684', '17', "Form 4684 line 17 for estates and trusts follows its own instructions and isn't built.", "Form 4684 line 17 for estates and trusts follows its own instructions and isn't built.")
    if tax_year not in (2025, 2026):
        raise refuse('Form 4684', 'n/a', "Form 4684 is built for 2025 and 2026.", "Form 4684 is built for 2025 and 2026.")
    l13 = sum((e["line4"] for e in events), ZERO)
    fdd = sum((e["line12"] for e in events if e["federally_declared"]), ZERO)
    non_fdd = sum((e["line12"] for e in events if not e["federally_declared"]), ZERO)
    if tax_year == 2026 and non_fdd > 0 and l13 > 0:
        raise refuse('Form 4684', 'n/a', "Form 4684 2026: offsetting gains with losses from no declared disaster needs the 2026 "
                         "instructions' worksheet, which is not pinned.", "Form 4684 2026: offsetting gains with losses from no declared disaster needs the 2026 "
                         "instructions' worksheet, which is not pinned.")
    l14 = fdd + min(non_fdd, l13) if non_fdd > 0 else fdd
    r = {"line13": l13, "line14": l14}
    if l13 > l14:
        r.update(line15=ZERO, net_gain=l13 - l14, line16=ZERO, line17=ZERO, line18=ZERO)
        return r
    qdl = sum((e["line12"] for e in events if e["qualified_disaster"]), ZERO)
    l15 = min(l14 - l13, qdl) if (l13 < l14 and qdl > 0) else ZERO
    l16 = l14 - (l13 + l15)
    l17 = (_a("AGI", agi) * Decimal("0.10")).quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")
    r.update(line15=l15, line16=l16, line17=l17, line18=max(ZERO, l16 - l17))
    return r
