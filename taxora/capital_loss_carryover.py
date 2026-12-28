"""2025 Schedule D Capital Loss Carryover Worksheet (lines 6 and 14), prior year 2024.

Transcribed line by line from the printed 2025 Instructions for Schedule D (Form 1040):
https://www.irs.gov/pub/irs-pdf/i1040sd.pdf (sha256 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002),
worksheet "Capital Loss Carryover Worksheet--Lines 6 and 14", extracted with pdftotext.
Inputs are 2024 return values. Exact cents; no rounding. Review-only.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd, guided


def _loss(v):
    # Input labelled "as a positive amount": must be zero or positive.
    n = cents(v, True)
    if n < 0:
        raise guided("Schedule D (Form 1040)", "Capital Loss Carryover Worksheet",
            "Enter the loss as a positive amount.",
            "Enter the loss as a positive amount without a minus sign.")
    return n


def _worksheet(*, f1040_line15: str, line21_loss: str, sd_line7: str, sd_line15: str) -> dict:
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

    l9 = l10 = l11 = l12 = l13 = 0
    if sd15 < 0:                                 # lines 9-13 only when line 15 is a loss
        l9 = -sd15
        l10 = max(0, sd7)
        l11 = max(0, l4 - l5)
        l12 = l10 + l11
        l13 = max(0, l9 - l12)                   # long-term carryover (line 14 of 2025)

    amounts = (l1, l2, l3, l4, l5, l6, l7, l8, l9, l10, l11, l12, l13)
    return {"lines": {str(i): usd(v) for i, v in enumerate(amounts, 1)},
            "carryover": {"line6": usd(l8), "line14": usd(l13)}}


def carryover_2025(*, f1040_line15, line21_loss, sd_line7, sd_line15):
    return _worksheet(f1040_line15=f1040_line15, line21_loss=line21_loss,
                      sd_line7=sd_line7, sd_line15=sd_line15)["carryover"]


def _loss_error(message):
    return guided("Schedule D", "Carryover", message, "Check the prior year and its loss worksheet.")


def from_return(prior, status, target_year):
    """Compute worksheet from a recalculated same-filer prior return, preserving negative line 15."""
    if target_year not in (2025, 2026) or prior.get("tax_year") != target_year - 1:
        raise _loss_error("The loss source must be the immediately preceding return.")
    form = prior["form1040"]
    sd = prior["trace"].get("schedule_d", {}).get("lines")
    if not sd or prior.get("overrides"):
        raise _loss_error("Require a calculated prior Schedule D and no overrides.")
    short, long = (cents(sd[k], True) for k in ("7", "15"))
    net = short + long
    deduction = min(max(0, -net), 150000 if status == "mfs" else 300000)
    if (net >= 0 or cents(sd["16"], True) != net or cents(sd.get("21", "0"), True) != -deduction
            or cents(form["7a"], True) != -deduction):
        raise _loss_error("Reconcile prior Schedule D lines 7, 15, 16 and 21 to the 1040 capital loss.")
    taxable = cents(form["11a"], True) - cents(form["14"])
    if max(0, taxable) != cents(form["15"]):
        raise _loss_error("Reconcile prior AGI, deductions and taxable income.")
    result = _worksheet(f1040_line15=usd(taxable), line21_loss=usd(deduction),
                        sd_line7=usd(short), sd_line15=usd(long))
    result.update(source_year=target_year-1, target_year=target_year, provisional=target_year==2026,
                  can_file=False)
    return result
