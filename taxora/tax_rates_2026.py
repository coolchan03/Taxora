"""Bounded 2026 U.S. individual ordinary regular-tax calculations.

Uses the IRS tax table below $100,000 and the published computation worksheet
at or above $100,000. Preferential income, credits, AMT and special tax methods
remain outside this ordinary-tax workpaper.
"""

from bisect import bisect_right
from .individual_payroll import WorkpaperError, cents, rate
from .tax_table_2026 import TABLE, TABLE_SHA256, HTML_SHA256, SOURCE
import hashlib
import json

TAX_YEAR = 2026
VERSION = "2026.US.1040.regular-income-tax.0.2.0"
SOURCES = {
    "tax_computation_worksheet": "https://www.irs.gov/publications/p1040",
    "rate_schedules": "https://www.irs.gov/publications/p505",
    "rate_schedules_pdf": "https://www.irs.gov/pub/irs-pdf/f1040es.pdf",
}
SOURCE_HASHES = {
    "tax_table_html_sha256": HTML_SHA256,
    "tax_table_sha256": TABLE_SHA256,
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
TABLE_COLUMNS = {"single": 2, "mfj": 3, "mfs": 4, "hoh": 5, "qss": 3}
TABLE_LOWER = tuple(row[0] * 100 for row in TABLE)


def validate_table():
    if type(TABLE) is not tuple or len(TABLE) != 2062:
        raise WorkpaperError("The 2026 IRS tax table is incomplete.")
    actual_hash = hashlib.sha256(json.dumps(TABLE, separators=(",", ":")).encode()).hexdigest()
    if actual_hash != TABLE_SHA256:
        raise WorkpaperError("The 2026 IRS tax table integrity check failed.")
    cursor = 0
    for row in TABLE:
        if (type(row) is not tuple or len(row) != 6
                or any(type(value) is not int or value < 0 for value in row)
                or row[0] != cursor or row[1] <= row[0]):
            raise WorkpaperError("The 2026 IRS tax table has an invalid or discontinuous row.")
        cursor = row[1]
    if cursor != 100000:
        raise WorkpaperError("The 2026 IRS tax table does not end at $100,000.")
    return True


validate_table()


def regular_tax_details(taxable_income, filing_status):
    """Return ordinary tax and method evidence from the exact IRS table/worksheet."""
    if type(taxable_income) is not int or taxable_income < 0:
        raise WorkpaperError("Nonnegative exact-cent taxable income required.")
    if type(filing_status) is not str or filing_status not in WORKSHEET:
        raise WorkpaperError("Unsupported 2026 individual filing status.")
    if taxable_income < 10_000_000:
        index = bisect_right(TABLE_LOWER, taxable_income) - 1
        row = TABLE[index]
        if not row[0] * 100 <= taxable_income < row[1] * 100:
            raise WorkpaperError("The 2026 IRS tax table lookup did not find a covering income band.")
        return {
            "tax_cents": row[TABLE_COLUMNS[filing_status]] * 100,
            "method": "irs_tax_table",
            "table_range_dollars": [row[0], row[1]],
            "filing_status_column": "mfj" if filing_status == "qss" else filing_status,
        }
    dollars, cents = divmod(taxable_income, 100)
    if cents:
        raise WorkpaperError("IRS worksheet bracket thresholds require whole-dollar taxable income.")
    for upper, percent, subtraction in WORKSHEET[filing_status]:
        if upper is None or dollars <= upper:
            return {
                "tax_cents": rate(taxable_income, percent, 100) - subtraction,
                "method": "irs_tax_computation_worksheet",
                "taxable_income_upper_inclusive_dollars": upper,
                "rate_percent": percent,
                "subtraction_cents": subtraction,
            }
    raise WorkpaperError("No matching 2026 tax computation worksheet row.")


def regular_tax(taxable_income, filing_status):
    """Return 2026 ordinary regular tax in cents."""
    return regular_tax_details(taxable_income, filing_status)["tax_cents"]


def tax_from_dollars(taxable_income, filing_status):
    """Convenience wrapper accepting a decimal dollar string; returns cents."""
    return regular_tax(cents(taxable_income), filing_status)
