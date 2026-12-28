"""Form 990 family filing eligibility (2025). Draft: rules only, no return computation.

Source (read-only): references/federal/irs/2025/i990--2025.pdf, "Who Must File":
  - Form 990 must be filed if gross receipts >= $200,000 or total assets >= $500,000 at year end
    (exceptions for 990-N eligible organizations and Section B organizations).
  - "If an organization normally has gross receipts of $50,000 or less, it must submit Form 990-N,
    if it chooses not to file Form 990 or 990-EZ" (exceptions: certain 509(a)(3) supporting
    organizations and certain Section B organizations).
Refused, never guessed: 509(a)(3) supporting organizations and Section B organizations, and any
case where the normal-receipts test is not supplied.
Note: the 990-EZ asset threshold and the full 990-EZ test are in i990 and are not computed here.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 990 family"
N_RECEIPTS_LIMIT = Decimal("50000.00")
FORM990_RECEIPTS = Decimal("200000.00")
FORM990_ASSETS = Decimal("500000.00")


def filing_requirement(*, gross_receipts_normally=None, gross_receipts=None, total_assets=None,
                       section_509a3=False, section_b_org=False, chooses_990_or_ez=False) -> str:
    if section_509a3 or section_b_org:
        raise refuse(FORM, 'n/a', "509(a)(3) and Section B organizations are not built; refusing.", "509(a)(3) and Section B organizations are not built; refusing.")
    if gross_receipts is None or total_assets is None or gross_receipts_normally is None:
        raise refuse(FORM, 'n/a', "Gross receipts (normally and for the year) and total assets are required.", "Gross receipts (normally and for the year) and total assets are required.")
    gr = money(str(gross_receipts))
    assets = money(str(total_assets))
    normal = money(str(gross_receipts_normally))
    if gr >= FORM990_RECEIPTS or assets >= FORM990_ASSETS:
        return "form_990"
    if normal <= N_RECEIPTS_LIMIT and not chooses_990_or_ez:
        return "form_990_n"
    return "form_990_or_ez_or_review"
