"""Bounded 2026 U.S. individual regular-tax schedule calculations.

IRS Publication 1040 (2026) provides exact bracket worksheet arithmetic for
taxable income of $100,000 or more. The published tax table below that amount
is graphic-only in the IRS HTML publication and is intentionally not inferred.
This module does not implement credits, preferential income, AMT, or other
special tax methods.
"""

from .individual_payroll import WorkpaperError, cents, rate

TAX_YEAR = 2026
VERSION = "2026.US.1040.regular-income-tax.0.1.0"
SOURCES = {
    "tax_computation_worksheet": "https://www.irs.gov/publications/p1040",
    "rate_schedules": "https://www.irs.gov/publications/p505",
    "rate_schedules_pdf": "https://www.irs.gov/pub/irs-pdf/f1040es.pdf",
}
SOURCE_HASHES = {
    "form1040es_pdf_sha256": "396ffad25baa737b33a67d27624f7444be3ac4e7245d287aebe5f89864f90b54",
}

# (upper bound in whole dollars, rate percent, subtraction in cents).
# Values transcribed from the 2026 Tax Computation Worksheet, sections A-E.
WORKSHEET = {
    "single": ((105700, 22, 528800), (201775, 24, 740200),
               (256225, 32, 2354400), (640600, 35, 3123075),
               (None, 37, 4404275)),
    "mfj": ((100800, 12, 49600), (211400, 22, 1057600),
            (403550, 24, 1480400), (512450, 32, 4708800),
            (768700, 35, 6246150), (None, 37, 7783550)),
    "mfs": ((105700, 22, 528800), (201775, 24, 740200),
            (256225, 32, 2354400), (384350, 35, 3123075),
            (None, 37, 3891775)),
    "hoh": ((105700, 22, 709900), (201750, 24, 921300),
            (256200, 32, 2535300), (640600, 35, 3303900),
            (None, 37, 4585100)),
    "qss": ((100800, 12, 49600), (211400, 22, 1057600),
            (403550, 24, 1480400), (512450, 32, 4708800),
            (768700, 35, 6246150), (None, 37, 7783550)),
}
STATUSES = tuple(WORKSHEET)


def regular_tax(taxable_income, filing_status):
    """Return line 16 regular tax in cents for a worksheet-supported case.

    taxable_income is an exact-cent integer. Publication 1040 requires its
    Tax Table below $100,000, which this bounded implementation rejects.
    """
    if type(taxable_income) is not int or taxable_income < 0:
        raise WorkpaperError("Nonnegative exact-cent taxable income required.")
    if filing_status not in WORKSHEET:
        raise WorkpaperError("Unsupported 2026 individual filing status.")
    if taxable_income < 10_000_000:
        raise WorkpaperError("2026 tax table lookup is not implemented; only the published Tax Computation Worksheet for taxable income of $100,000 or more is supported.")
    dollars, cents = divmod(taxable_income, 100)
    if cents:
        raise WorkpaperError("IRS worksheet bracket thresholds require whole-dollar taxable income.")
    for upper, percent, subtraction in WORKSHEET[filing_status]:
        if upper is None or dollars <= upper:
            return rate(taxable_income, percent, 100) - subtraction
    raise WorkpaperError("No matching 2026 tax computation worksheet row.")


def tax_from_dollars(taxable_income, filing_status):
    """Convenience wrapper accepting a decimal dollar string; returns cents."""
    return regular_tax(cents(taxable_income), filing_status)
