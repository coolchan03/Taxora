"""Net investment income tax for individuals: Form 8960 lines 12-17 (2025).

Thresholds from the printed 2025 Form 8960 Instructions
(https://www.irs.gov/pub/irs-pdf/i8960.pdf, sha256 b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428):
$250,000 married filing jointly, $125,000 married filing separately, $200,000 single or
head of household. The 3.8% rate is from Form 8960 line 17. Qualifying surviving spouse
is not in the threshold text reviewed here, so it is refused. Half-up rounding to cents.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class NiitError(DiagnosticError):
    pass


THRESHOLD = {"mfj": Decimal("250000"), "mfs": Decimal("125000"),
             "single": Decimal("200000"), "hoh": Decimal("200000")}


def _refused(line: str, message: str, fix: str):
    raise NiitError(make("blocker", "Form 8960", line, message, fix))


def net_investment_income_tax(nii: str, magi: str, status: str) -> str:
    if status not in THRESHOLD:
        _refused("12", "Filing status is not supported for Form 8960 in this package.", "Select a supported filing status.")
    try:
        line12 = money(nii)
    except (TypeError, ValueError):
        _refused("12", "Net investment income must be a valid amount.", "Enter a dollar amount for net investment income.")
    if line12 < 0:
        _refused("12", "Net investment income cannot be negative.", "Enter zero or a positive amount for net investment income.")
    try:
        line13 = money(magi)
    except (TypeError, ValueError):
        _refused("13", "Modified adjusted gross income must be a valid amount.", "Enter a dollar amount for modified adjusted gross income.")
    line15 = max(Decimal("0"), line13 - THRESHOLD[status])
    line16 = min(line12, line15)
    tax = (line16 * Decimal("0.038")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{tax:.2f}"


def review_record(record):
    """Validate a reviewed Form 8960 record for desktop integration."""
    if not isinstance(record, dict) or set(record) != {"nii", "magi", "status"}:
        _refused("record", "Form 8960 review requires nii, magi and status.",
                 "Provide the three reviewed Form 8960 inputs.")
    return {"line17": net_investment_income_tax(record["nii"], record["magi"], record["status"])}
