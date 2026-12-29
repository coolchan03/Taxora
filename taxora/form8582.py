"""Form 8582 (Passive Activity Loss Limitations), 2025, Parts I to III core computation.

Lines from the printed 2025 Form 8582 (https://www.irs.gov/pub/irs-prior/f8582--2025.pdf,
sha256 d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537). Special allowance:
$150,000 MAGI threshold, 50% phase-out, $25,000 maximum. Losses are negative; income positive.
Married filing separately (instructions, lines 5, 8 and the CRD worksheet, sha256 of
i8582--2025.pdf 76787e11...): if the spouses lived together at any time in the year Part II is
not completed (no special allowance); if they lived apart all year line 5 is $75,000, line 8 is
capped at $12,500 and worksheet line A starts from $12,500. Line 3 subtracts any prior-year
unallowed CRD, as the printed line says. The per-activity allocation is in
taxora/form8582_allocation.py. Review-only.

tax_year=2026: f8582--2026.pdf (sha256 0eb48cf44c26...), i8582--2026.pdf (sha256 c0375945d7a0...): the same lines and the same $150,000,
$75,000, $25,000 and $12,500 amounts.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal
from taxora.money import money


class Form8582Error(DiagnosticError):
    default_form = 'Form 8582'
    default_fix = 'Correct the Form 8582 input named in the message, then recalculate.'
    pass


def form8582(*, filing_status, magi, rental_income, rental_loss, rental_prior,
             other_income, other_loss, other_prior, lived_with_spouse=False, crd=None,
             prior_crd="0.00", tax_year=2025) -> dict:
    if type(tax_year) is not int or tax_year not in (2025, 2026):
        raise Form8582Error("Form 8582 is built for 2025 and 2026.")
    if crd not in (None, "0", "0.00"):
        raise Form8582Error("Enter prior-year unallowed CRD as prior_crd (a positive amount).")
    if filing_status not in ("single", "mfj", "mfs", "hoh", "qss"):
        raise Form8582Error("Unsupported filing status.")
    ri = money(rental_income); rl = money(rental_loss); rp = money(rental_prior)
    oi = money(other_income); ol = money(other_loss); op = money(other_prior)
    if rl > 0 or rp > 0 or ol > 0 or op > 0:
        raise Form8582Error("Loss inputs must be entered as negative amounts.")
    if ri < 0 or oi < 0:
        raise Form8582Error("Income inputs must be zero or positive.")
    mag = money(magi)
    if mag < 0:
        mag = Decimal("0")

    prior_crd_v = money(prior_crd)
    if prior_crd_v < 0:
        raise Form8582Error("Prior-year unallowed CRD must be positive.")
    line1d = ri + rl + rp
    line2d = oi + ol + op
    line3 = line1d + line2d - prior_crd_v      # "subtract any prior year unallowed CRD"
    out = {"line1d": f"{line1d:.2f}", "line2d": f"{line2d:.2f}", "line3": f"{line3:.2f}", "tax_year": tax_year}
    if line3 >= 0:
        out.update(line4="0.00", line9="0.00", crd_allowed="0.00", line10=f"{max(Decimal('0'), ri + oi):.2f}",
                   unallowed="0.00", all_allowed=True)
        return out

    line10 = ri + oi
    if filing_status == "mfs" and lived_with_spouse:
        # Caution above Part II: go to line 10; no special allowance, none for CRD either.
        out.update(line9="0.00", line10=f"{line10:.2f}", unallowed=f"{-line3:.2f}",
                   crd_allowed="0.00", all_allowed=False, part2_skipped=True)
        return out
    cap = Decimal("12500") if filing_status == "mfs" else Decimal("25000")
    line4 = min(-line1d, -line3) if line1d < 0 else Decimal("0")
    line4 = max(Decimal("0"), line4)
    line5 = Decimal("75000") if filing_status == "mfs" else Decimal("150000")
    line7 = line5 - mag
    line8 = min(max(Decimal("0"), line7) * Decimal("0.5"), cap)
    base9 = min(line4, line8)
    # Worksheet for Special Allowance for Prior Unallowed CRD (2025 instructions, Part II line 9).
    line_a = cap - base9
    line_b = -line3
    line_c = line_b - base9
    crd_allowed = min(prior_crd_v, line_a, line_c)
    crd_allowed = max(Decimal("0"), crd_allowed)
    line9 = base9 + crd_allowed
    unallowed = -line3 - line9
    out.update(line4=f"{line4:.2f}", line5=f"{line5:.2f}", line7=f"{line7:.2f}", line8=f"{line8:.2f}",
               line9=f"{line9:.2f}", line10=f"{line10:.2f}", unallowed=f"{max(Decimal('0'), unallowed):.2f}",
               crd_allowed=f"{crd_allowed:.2f}", all_allowed=False)
    return out
