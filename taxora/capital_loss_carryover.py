"""2025 Schedule D Capital Loss Carryover Worksheet (lines 6 and 14), prior year 2024.

Transcribed line by line from the printed 2025 Instructions for Schedule D (Form 1040):
https://www.irs.gov/pub/irs-pdf/i1040sd.pdf (sha256 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002),
worksheet "Capital Loss Carryover Worksheet--Lines 6 and 14", extracted with pdftotext.
Inputs are 2024 return values. Exact cents; no rounding. Review-only.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd
from taxora.diagnostics import DiagnosticError, make


class CapitalLossDiagnosticError(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for invalid carryover inputs."""


def _loss(v):
    # Input labelled "as a positive amount": must be zero or positive.
    n = cents(v, True)
    if n < 0:
        raise CapitalLossDiagnosticError(make(
            "blocker", "Schedule D", "Capital Loss Carryover Worksheet",
            "The prior-year Schedule D line 21 loss cannot be negative.",
            "Enter the loss as a positive amount or zero.",
        ))
    return n


def carryover_2025(*, f1040_line15: str, line21_loss: str, sd_line7: str, sd_line15: str) -> dict:
    """Return {"line6": short-term carryover, "line14": long-term carryover} for 2025."""
    l1 = cents(f1040_line15, True)               # 2024 Form 1040 line 15 (negative if loss)
    l2 = _loss(line21_loss)                      # 2024 Schedule D line 21 loss, positive
    l3 = max(0, l1 + l2)
    l4 = min(l2, l3)
    sd7 = cents(sd_line7, True)
    sd15 = cents(sd_line15, True)

    l5 = -sd7 if sd7 < 0 else 0                  # 2024 Schedule D line 7 loss, positive
    l6 = max(0, sd15)                            # 2024 Schedule D line 15 gain
    l7 = l4 + l6
    l8 = max(0, l5 - l7)                         # short-term carryover (line 6 of 2025)

    l13 = 0
    if sd15 < 0:                                 # lines 9-13 only when line 15 is a loss
        l9 = -sd15
        l10 = max(0, sd7)
        l11 = max(0, l4 - l5)
        l12 = l10 + l11
        l13 = max(0, l9 - l12)                   # long-term carryover (line 14 of 2025)

    return {"line6": usd(l8), "line14": usd(l13)}

def review_record(record):
    """Validate and calculate a reviewed Schedule D carryover record."""
    if not isinstance(record, dict) or set(record) != {"inputs"}:
        raise CapitalLossDiagnosticError(make("blocker", "Schedule D", "Capital Loss Carryover Worksheet",
            "Reviewed carryover requires an inputs field.",
            "Provide exactly the reviewed prior-year carryover inputs."))
    inputs=record["inputs"]
    if not isinstance(inputs, dict) or set(inputs) != {"f1040_line15","line21_loss","sd_line7","sd_line15"}:
        raise CapitalLossDiagnosticError(make("blocker", "Schedule D", "Capital Loss Carryover Worksheet",
            "Carryover inputs are incomplete or contain unsupported fields.",
            "Provide all four reviewed worksheet amounts exactly once."))
    return carryover_2025(**inputs)
