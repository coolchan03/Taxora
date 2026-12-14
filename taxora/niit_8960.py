"""Net investment income tax for individuals: Form 8960 lines 12-17 (2025).

Thresholds from the printed 2025 Form 8960 Instructions
(https://www.irs.gov/pub/irs-pdf/i8960.pdf, sha256 b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428):
$250,000 married filing jointly, $125,000 married filing separately, $200,000 single or
head of household. The 3.8% rate is from Form 8960 line 17. Qualifying surviving spouse
is not in the threshold text reviewed here, so it is refused. Half-up rounding to cents.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money


class NiitError(ValueError):
    pass


THRESHOLD = {"mfj": Decimal("250000"), "mfs": Decimal("125000"),
             "single": Decimal("200000"), "hoh": Decimal("200000")}


def net_investment_income_tax(nii: str, magi: str, status: str) -> str:
    if status not in THRESHOLD:
        raise NiitError("Filing status not supported for Form 8960 in this package.")
    line12 = money(nii)
    if line12 < 0:
        raise NiitError("Net investment income cannot be negative; enter zero.")
    line13 = money(magi)
    line15 = max(Decimal("0"), line13 - THRESHOLD[status])
    line16 = min(line12, line15)
    tax = (line16 * Decimal("0.038")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{tax:.2f}"
