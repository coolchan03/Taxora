"""Form 8864 (Rev. 12-2025), Biodiesel, Renewable Diesel, or Sustainable Aviation Fuels Credit: lines 7-13.

Sources (pinned): f8864, data/irs-v1b-sources-sha256.json.
  line 7 = gallons of qualified agri-biodiesel sold/used before July 1, 2025 x $0.10;
  line 8 = gallons sold/used after June 30, 2025 and before January 1, 2027 x $0.20 (cents, ROUND_HALF_UP);
  line 9 = 7 + 8 (also included in income); line 11 = 9 + 10; line 13 = line 11 - line 12 for cooperatives, estates and trusts.
Refused (ValueError): negative or non-numeric gallons and amounts; a line 12 allocation above line 11; an unreviewed input.
Lines 1-6 are "Reserved for future use" on this revision and are not built.
Entered, not computed: line 10 (flow-through credit), line 12 (allocation to patrons/beneficiaries).
Not built: the instructions' registration and eligibility rules.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
RATE_BEFORE_JULY_2025 = Decimal("0.10")
RATE_AFTER_JUNE_2025 = Decimal("0.20")


def _gal(label, v):
    d = Decimal(money(str(v)))     # refuses text, NaN and exponents
    if d < 0:
        raise refuse('Form 8864', 'n/a', f"Form 8864 {label} cannot be negative.", f"Form 8864 {label} cannot be negative.")
    return d


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8864', 'n/a', f"Form 8864 {label} cannot be negative.", f"Form 8864 {label} cannot be negative.")
    return m


def biodiesel_credit(*, gallons_before_july_2025="0", gallons_after_june_2025="0", flow_through_credit="0",
                     allocated_to_patrons_or_beneficiaries="0", cooperative_estate_or_trust=False, reviewed=False):
    if not reviewed:
        raise refuse('Form 8864', 'n/a', "Form 8864 input must be reviewed.", "Form 8864 input must be reviewed.")
    l7 = (_gal("line 7 gallons", gallons_before_july_2025) * RATE_BEFORE_JULY_2025).quantize(CENT, rounding=ROUND_HALF_UP)
    l8 = (_gal("line 8 gallons", gallons_after_june_2025) * RATE_AFTER_JUNE_2025).quantize(CENT, rounding=ROUND_HALF_UP)
    l9 = l7 + l8
    l10 = _a("line 10", flow_through_credit)
    l11 = l9 + l10
    l12 = _a("line 12", allocated_to_patrons_or_beneficiaries)
    out = {"line7": l7, "line8": l8, "line9": l9, "income_inclusion": l9, "line10": l10, "line11": l11}
    if cooperative_estate_or_trust:
        if l12 > l11:
            raise refuse('Form 8864', '12', "Form 8864 line 12 cannot exceed line 11.", "Form 8864 line 12 cannot exceed line 11.")
        out.update({"line12": l12, "line13": l11 - l12})
    elif l12 != 0:
        raise refuse('Form 8864', '12', "Form 8864 line 12 applies only to cooperatives, estates and trusts.", "Form 8864 line 12 applies only to cooperatives, estates and trusts.")
    return out
