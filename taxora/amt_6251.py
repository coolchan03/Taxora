"""Form 6251 (Alternative Minimum Tax), 2025, for returns with no capital-gain or qualified-
dividend tax worksheet. Lines and amounts from the printed 2025 Form 6251
(https://www.irs.gov/pub/irs-prior/f6251--2025.pdf, sha256 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f):
exemptions $88,100 single/HOH, $137,000 MFJ, $68,500 MFS, with thresholds $626,350 / $1,252,700 / $626,350;
rates 26% and 28% with the $239,100 / $119,550 bracket and $4,782 / $2,391 subtraction.
Line 5 exemption phase-out follows the Exemption Worksheet in the printed 2025 Instructions for Form 6251
(https://www.irs.gov/pub/irs-prior/i6251--2025.pdf, sha256 b130e873...). Refused: MFS line 4 above $900,350,
capital-gain / qualified-dividend worksheet, and all other line 2 and line 3 adjustments. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make


class AmtError(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 6251 paths."""


def _refused(line, message, fix):
    raise AmtError(make("blocker", "Form 6251", line, message, fix))


EXEMPTION = {"single": (Decimal("88100"), Decimal("626350")), "hoh": (Decimal("88100"), Decimal("626350")),
             "mfj": (Decimal("137000"), Decimal("1252700")), "mfs": (Decimal("68500"), Decimal("626350"))}
BRACKET = {"single": Decimal("239100"), "hoh": Decimal("239100"), "mfj": Decimal("239100"), "mfs": Decimal("119550")}
SUBTRACT = {"single": Decimal("4782"), "hoh": Decimal("4782"), "mfj": Decimal("4782"), "mfs": Decimal("2391")}
ALLOWED_ADJ = {"2a", "2b", "2e"}


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def amt_2025(*, filing_status, agi, line14, sch1a37, salt_addback, refund, nol,
             regular_tax, other_adjustments, net_capital_gain, qualified_dividends) -> dict:
    if filing_status not in EXEMPTION:
        _refused("filing status", "Unsupported filing status for Form 6251 in this package.",
                 "Select a supported Form 6251 filing status.")
    for k in other_adjustments:
        if k not in ALLOWED_ADJ and money(other_adjustments[k]) != 0:
            _refused(k, f"Form 6251 line {k} adjustment is not built.",
                     "Complete the applicable Form 6251 adjustment workpaper before entering this line.")
    if money(net_capital_gain) != 0 or money(qualified_dividends) != 0:
        _refused("Part III", "Capital-gain or qualified-dividend tax worksheet for AMT is not built.",
                 "Complete the Form 6251 Part III worksheet before calculating AMT.")
    line1a = money(line14) - money(sch1a37)
    line1b = money(agi) - line1a
    line2a = money(salt_addback)
    line2b = -abs(money(refund))
    line2e = money(nol)
    line4 = line1b + line2a + line2b + line2e
    base, phase_start = EXEMPTION[filing_status]
    if filing_status == "mfs" and line4 > Decimal("900350"):
        _refused("4", "MFS line 4 above $900,350 needs the additional amount in the instructions.",
                 "Complete the MFS exemption worksheet before calculating Form 6251.")
    # Exemption Worksheet for line 5 (Instructions for Form 6251, 2025): 25% phase-out of excess over phase_start.
    line5 = max(Decimal("0"), base - _q(max(Decimal("0"), line4 - phase_start) * Decimal("0.25")))
    line6 = max(Decimal("0"), line4 - line5)
    bracket = BRACKET[filing_status]
    if line6 <= bracket:
        tmt = _q(line6 * Decimal("0.26"))
    else:
        tmt = _q(line6 * Decimal("0.28") - SUBTRACT[filing_status])
    line11 = max(Decimal("0"), tmt - money(regular_tax))
    f = lambda d: f"{d:.2f}"
    return {"filing_status": filing_status, "agi": f(money(agi)), "line14": f(money(line14)),
            "regular_tax": f(money(regular_tax)), "line4": f(line4), "line5": f(line5),
            "line6": f(line6), "line9": f(tmt), "line11": f(line11)}


def review_record(record):
    """Validate a reviewed Form 6251 record for desktop integration."""
    required = {"filing_status", "agi", "line14", "sch1a37", "salt_addback", "refund", "nol",
                "regular_tax", "other_adjustments", "net_capital_gain", "qualified_dividends"}
    if not isinstance(record, dict) or set(record) != required:
        _refused("record", "Form 6251 review fields are incomplete or unsupported.",
                 "Provide the complete reviewed Form 6251 input set.")
    return amt_2025(**record)
