"""Form 4684 (2025) Section B, business and income-producing property, for individual filers: Part I lines 19-28 (one
casualty or theft, up to four properties, each figured separately) and Part II lines 29-39 (all casualties combined).

Sources (pinned): f4684--2025.pdf (sha256 in data/irs-v1-sources-sha256.json) and the 2025 Instructions for Form 4684,
Section B lines 21-38b (https://www.irs.gov/pub/irs-prior/i4684--2025.pdf).
  per property: line 22 gain = line 21 - line 20 when line 21 is more; otherwise line 25 = 23 - 24, line 26 = smaller of 20 and
  25 (line 20 when totally destroyed or stolen), line 27 = 26 - 21, not below zero; line 28 = sum of line 27.
  Part II: short-term (held one year or less) gains on line 29 column (c), losses on column (b)(i) trade/business/rental/royalty
  or (b)(ii) income-producing; line 30 totals, 31 = (c) - (b)(i), 32 = (b)(ii); long-term: 33 from Form 4797 line 32, 34 as
  above, 35 losses, 36 = 33 + gains, 37 = losses; if 37 > 36: 38a = 36 - (b)(i) and 38b = (b)(ii); otherwise 39 = 36 - 37.
Routing: line 31 and 38a to Form 4797 line 14 (or Schedule 1 line 4 when Form 4797 is not otherwise required), line 39 to
Form 4797 line 3, lines 32 and 38b to Schedule A line 16 (not for property used as an employee).
Refused (ValueError): partnerships, S corporations, estates and trusts; Section C (Ponzi-type) losses; more than four
properties in a casualty; a gain on property held over one year that may be recaptured (Form 4797 Part III line 33 applies);
negative amounts; an unreviewed input. Entered, not computed: basis, reimbursements, fair market values, line 33.

tax_year=2024: f4684--2024.pdf (pinned) prints the same Section B lines 19-39 and routing.

tax_year=2026: f4684--2026.pdf (sha256 3959d42d..., data/irs-2026-pdf-sha256.json). Lines 19-39 are the same arithmetic. Lines 31 and 38a go to Form 4797 line 15, line 33 comes from Form 4797 line 34, line 39 goes to Form 4797 line 3, and lines 32 and 38b to Schedule A line 17d, as printed.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
KINDS = ("business", "income_producing")
HELD = ("short", "long")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 4684', 'n/a', f"Form 4684 {label} cannot be negative.", f"Form 4684 {label} cannot be negative.")
    return m


def casualty(properties):
    """Part I for one casualty or theft: returns lines 20-27 per property, line 28 and the Part II amounts."""
    if not 1 <= len(properties) <= 4:
        raise refuse('Form 4684', 'n/a', "Form 4684 Section B Part I has room for one to four properties per casualty.", "Form 4684 Section B Part I has room for one to four properties per casualty.")
    rows, line28 = [], ZERO
    gains = {"short": ZERO, "long": ZERO}
    losses = {(h, k): ZERO for h in HELD for k in KINDS}
    for p in properties:
        if p.get("reviewed") is not True:
            raise refuse('Form 4684', 'n/a', "Every Form 4684 property must be reviewed before it is used.", "Every Form 4684 property must be reviewed before it is used.")
        if p.get("held") not in HELD or p.get("kind") not in KINDS:
            raise refuse('Form 4684', 'n/a', "Say whether each property is held one year or less or longer, and whether it is business or income-producing.", "Say whether each property is held one year or less or longer, and whether it is business or income-producing.")
        if p.get("recapture_may_apply"):
            raise refuse('Form 4684', '33', "A gain on property held over one year may be section 1245/1250 recapture; use Form 4797 Part III and line 33.", "A gain on property held over one year may be section 1245/1250 recapture; use Form 4797 Part III and line 33.")
        l20, l21 = _a("line 20", p["basis"]), _a("line 21", p["reimbursement"])
        row = {"20": l20, "21": l21}
        if l21 > l20:
            row["22"] = l21 - l20
            gains[p["held"]] += row["22"]
            row["27"] = ZERO
        else:
            l23, l24 = _a("line 23", p["fmv_before"]), _a("line 24", p["fmv_after"])
            l25 = max(ZERO, l23 - l24)
            l26 = l20 if p.get("totally_destroyed") is True else min(l20, l25)
            row.update({"23": l23, "24": l24, "25": l25, "26": l26})
            row["27"] = max(ZERO, l26 - l21)
            losses[(p["held"], p["kind"])] += row["27"]
        line28 += row["27"]
        rows.append(row)
    return {"properties": rows, "line28": line28, "gains": gains, "losses": losses}


def part2(casualties, *, line33="0.00", filer="individual", tax_year=2025):
    """Part II lines 29-39 across all Part I results."""
    if tax_year not in (2024, 2025, 2026):
        raise refuse('Form 4684', 'n/a', "Form 4684 Section B is built for 2024, 2025 and 2026.", "Form 4684 Section B is built for 2024, 2025 and 2026.")
    if filer != "individual":
        raise refuse('Form 4684', 'n/a', "Partnerships, S corporations, estates and trusts route Section B differently and are not built.", "Partnerships, S corporations, estates and trusts route Section B differently and are not built.")
    c_short = sum((c["gains"]["short"] for c in casualties), ZERO)
    c_long = sum((c["gains"]["long"] for c in casualties), ZERO)
    s_bi = sum((c["losses"][("short", "business")] for c in casualties), ZERO)
    s_bii = sum((c["losses"][("short", "income_producing")] for c in casualties), ZERO)
    l_bi = sum((c["losses"][("long", "business")] for c in casualties), ZERO)
    l_bii = sum((c["losses"][("long", "income_producing")] for c in casualties), ZERO)
    l31 = c_short - s_bi
    l32 = s_bii
    l36 = _a("line 33", line33) + c_long
    l37 = l_bi + l_bii
    if l37 > l36:
        l38a, l38b, l39 = l36 - l_bi, l_bii, ZERO
    else:
        l38a = l38b = ZERO
        l39 = l36 - l37
    r4797 = "to_form_4797_line_15" if tax_year == 2026 else "to_form_4797_line_14"
    sch_a = "to_schedule_a_line_17d" if tax_year == 2026 else "to_schedule_a_line_16"
    return {"tax_year": tax_year, "lines": {"30b_i": s_bi, "30b_ii": s_bii, "30c": c_short, "31": l31, "32": l32, "35b_i": l_bi, "35b_ii": l_bii,
                      "36": l36, "37": l37, "38a": l38a, "38b": l38b, "39": l39},
            r4797: l31 + l38a, "to_form_4797_line_3": l39,
            sch_a: l32 + l38b}
