"""Form 8582 (Passive Activity Loss Limitations), 2025, Parts I to III core computation.

Lines from the printed 2025 Form 8582 (https://www.irs.gov/pub/irs-prior/f8582--2025.pdf,
sha256 d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537). Special allowance:
$150,000 MAGI threshold, 50% phase-out, $25,000 maximum. Losses are negative; income positive.
Not built, refused rather than guessed: MFS living with spouse (Part II not used), prior
year CRD (line 3), and the Part VI to VIII per-activity allocation. Review-only.
"""
from decimal import Decimal
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make


class Form8582Error(ValueError):
    pass


class Form8582DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 8582 paths."""


def _refused(line, message, fix):
    raise Form8582DiagnosticError(make("blocker", "Form 8582", line, message, fix))


def form8582(*, filing_status, magi, rental_income, rental_loss, rental_prior,
             other_income, other_loss, other_prior, lived_with_spouse=False, crd=None,
             prior_crd="0.00") -> dict:
    if crd not in (None, "0", "0.00"):
        _refused("3", "Credit carryover (CRD) on line 3 is not built in the allocation path.",
                 "Review and allocate prior-year CRD before entering Form 8582 line 3.")
    if filing_status == "mfs":
        raise Form8582Error("MFS special-allowance rules (lived apart, line 5 and line 8) are not built.")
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

    line1d = ri + rl + rp
    line2d = oi + ol + op
    line3 = line1d + line2d
    out = {"line1d": f"{line1d:.2f}", "line2d": f"{line2d:.2f}", "line3": f"{line3:.2f}"}
    prior_crd_v = money(prior_crd)
    if prior_crd_v < 0:
        raise Form8582Error("Prior-year unallowed CRD must be positive.")
    if line3 >= 0:
        out.update(line4="0.00", line9="0.00", crd_allowed="0.00", line10=f"{max(Decimal('0'), ri + oi):.2f}",
                   unallowed="0.00", all_allowed=True)
        return out

    line4 = min(-line1d, -line3) if line1d < 0 else Decimal("0")
    line4 = max(Decimal("0"), line4)
    line5 = Decimal("150000")
    line7 = line5 - mag
    line8 = min(max(Decimal("0"), line7) * Decimal("0.5"), Decimal("25000"))
    base9 = min(line4, line8)
    # Worksheet for Special Allowance for Prior Unallowed CRD (2025 instructions, Part II line 9).
    line_a = Decimal("25000") - base9
    line_b = -line3
    line_c = line_b - base9
    crd_allowed = min(prior_crd_v, line_a, line_c)
    crd_allowed = max(Decimal("0"), crd_allowed)
    line9 = base9 + crd_allowed
    line10 = ri + oi
    unallowed = -line3 - line9
    out.update(line4=f"{line4:.2f}", line5="150000.00", line7=f"{line7:.2f}", line8=f"{line8:.2f}",
               line9=f"{line9:.2f}", line10=f"{line10:.2f}", unallowed=f"{max(Decimal('0'), unallowed):.2f}",
               crd_allowed=f"{crd_allowed:.2f}", all_allowed=False)
    return out
