"""Social Security lump-sum worksheets: Publication 915 (2025), Worksheets 2, 3 and 4.

Source: https://www.irs.gov/pub/irs-prior/p915--2025.pdf (sha256
44c4053dab046c737e4eadff7cf8a8d23fe55d6147bde995c6055b55af6db22b), pages 17-19 (blank
Worksheets 2, 3, 4) and pages 13-15 (filled-in examples used as hand traces in the tests).
Worksheet 1 (taxable_benefits in taxora/social_security_taxable.py) supplies the inputs
to Worksheet 4 as explicit values. Married filing separately while living with a spouse
is refused (its worksheets skip lines and are not built). Review-only; no return output.

Interpretation: Worksheet 2 line 21 and Worksheet 3 line 14 are printed without a floor;
the value is returned as computed. Negative results are not clamped.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money


class LumpSumError(ValueError):
    pass


CENT = Decimal("0.01")


def _pct(value, rate):
    return (value * rate).quantize(CENT, rounding=ROUND_HALF_UP)


def _nonneg(name, v):
    if v < 0:
        raise LumpSumError(f"{name} cannot be negative.")
    return v


def _earlier_status(status):
    """Earlier-year base amounts: (base, adjustment base). MFJ 32,000 / 12,000; others 25,000 / 9,000."""
    if status not in ("single", "hoh", "qss", "mfj", "mfs_apart"):
        raise LumpSumError("Married filing separately while living with spouse is not built here.")
    if status == "mfj":
        return Decimal("32000"), Decimal("12000")
    return Decimal("25000"), Decimal("9000")


def worksheet2(*, lump_total, agi, exclusions="0.00", tax_exempt="0.00", previously_reported="0.00",
               status, prior_taxable) -> str:
    """Worksheet 2, additional taxable benefits from a lump sum for a year after 1993.

    lump_total: box 5 total for the earlier year plus the lump sum received after that year (line 1).
    prior_taxable: taxable benefits for the earlier year as previously reported (line 20).
    Returns line 21 as a money string.
    """
    l1 = money(lump_total)
    l3 = _nonneg("AGI (earlier year)", money(agi))
    l4 = _nonneg("exclusions", money(exclusions))
    l5 = _nonneg("tax-exempt interest", money(tax_exempt))
    l7 = _nonneg("previously reported", money(previously_reported))
    l20 = _nonneg("prior taxable benefits", money(prior_taxable))
    base, adj_base = _earlier_status(status)
    if l1 <= 0:
        return "0.00"
    l2 = _pct(l1, Decimal("0.50"))
    l6 = l2 + l3 + l4 + l5
    l8 = l6 - l7
    if not l8 > base:
        return "0.00"
    l10 = l8 - base
    l12 = max(Decimal("0"), l10 - adj_base)
    l13 = min(l10, adj_base)
    l14 = _pct(l13, Decimal("0.50"))
    l15 = min(l2, l14)
    l16 = _pct(l12, Decimal("0.85"))
    l17 = l15 + l16
    l18 = _pct(l1, Decimal("0.85"))
    l19 = min(l17, l18)
    return f"{(l19 - l20):.2f}"


def worksheet3(*, lump_total, agi, exclusions="0.00", tax_exempt="0.00", previously_reported="0.00",
               status, prior_taxable) -> str:
    """Worksheet 3, additional taxable benefits from a lump sum for a year before 1994. Returns line 14."""
    l1 = money(lump_total)
    l3 = _nonneg("AGI (earlier year)", money(agi))
    l4 = _nonneg("exclusions", money(exclusions))
    l5 = _nonneg("tax-exempt interest", money(tax_exempt))
    l7 = _nonneg("previously reported", money(previously_reported))
    l13 = _nonneg("prior taxable benefits", money(prior_taxable))
    if status == "mfj":
        base = Decimal("32000")
    elif status in ("single", "hoh", "qss", "mfs_apart"):
        base = Decimal("25000")
    else:
        raise LumpSumError("Married filing separately while living with spouse is not built here.")
    if l1 <= 0:
        return "0.00"
    l2 = _pct(l1, Decimal("0.50"))
    l6 = l2 + l3 + l4 + l5
    l8 = l6 - l7
    if not l8 > base:
        return "0.00"
    l10 = l8 - base
    l11 = _pct(l10, Decimal("0.50"))
    l12 = min(l2, l11)
    return f"{(l12 - l13):.2f}"


def worksheet4(*, box5_total, lump_prior_years, w1_line3, w1_line4, w1_line5, w1_line7,
               status, w1_line19, earlier_totals) -> dict:
    """Worksheet 4, taxable benefits under the lump-sum election method.

    box5_total: 2025 box 5 total (Worksheet 1 line 1). lump_prior_years: lump sums for years before 2025.
    w1_line3/4/5/7: Worksheet 1 lines 3, 4, 5, 7. w1_line19: Worksheet 1 line 19 (regular method).
    earlier_totals: sum of Worksheet 2 line 21 and Worksheet 3 line 14 over all earlier years.
    Returns the lines plus 'elect' (line 21 smaller than Worksheet 1 line 19) and, when electing and
    line 21 is nonzero, the Form 1040 line 6a and 6b amounts.
    """
    base, adj_base = _earlier_status(status)
    box5 = money(box5_total)
    lump = _nonneg("lump-sum payments for years before 2025", money(lump_prior_years))
    l3 = money(w1_line3); l4 = money(w1_line4); l5 = money(w1_line5); l7 = money(w1_line7)
    prior_total = money(earlier_totals)
    w1_19 = money(w1_line19)
    for name, v in (("Worksheet 1 line 3", l3), ("Worksheet 1 line 4", l4), ("Worksheet 1 line 5", l5),
                    ("Worksheet 1 line 7", l7)):
        _nonneg(name, v)
    l1 = box5 - lump
    l19 = Decimal("0")
    if l1 > 0:
        l2 = _pct(l1, Decimal("0.50"))
        l6 = l2 + l3 + l4 + l5
        l8 = l6 - l7
        if l8 > base:
            l10 = l8 - base
            l12 = max(Decimal("0"), l10 - adj_base)
            l13 = min(l10, adj_base)
            l14 = _pct(l13, Decimal("0.50"))
            l15 = min(l2, l14)
            l16 = _pct(l12, Decimal("0.85"))
            l17 = l15 + l16
            l18 = _pct(l1, Decimal("0.85"))
            l19 = min(l17, l18)
    else:
        l2 = l6 = l8 = Decimal("0")
    l21 = l19 + prior_total
    elect = l21 < w1_19
    out = {"line1": f"{l1:.2f}", "line19": f"{l19:.2f}", "line20": f"{prior_total:.2f}",
           "line21": f"{l21:.2f}", "worksheet1_line19": f"{w1_19:.2f}", "elect": elect}
    if elect and l21 != 0:
        out["form1040_line6a"] = f"{box5:.2f}"
        out["form1040_line6b"] = f"{l21:.2f}"
    return out
