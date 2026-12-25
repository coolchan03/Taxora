"""Form 7205

Sources (read-only, references/federal/irs/2025):
  - f7205-2025.pdf: Form 7205 (Rev. December 2023), sha256 fe61e0c1e5797859d00e03306f22d988c1de9086fed75ffa56b3dc7ca8b33ae1.
  - i7205-2025.pdf: Instructions for Form 7205 (Rev. December 2025), sha256 78ecddf3c82c17234d9e80cf0a8098fa5f68d1204de7749b2ef712d8b96694dd.
    Its text says tax years 2025 use the December 2023 form revision.

Scope: one building, owner only (designer allocation Part IV is refused). Computes the Part I column (f)
potential amount from the 2025 worksheet, then Part II columns (a) through (k) and line 3.
Refused: energy savings below 25%; more than one building in one call. Designer path (Part IV) is drafted: column 2(j) is caller input.
Defaults chosen (flagged): money is rounded to cents at column (i) and (k) only; amounts are not
inflation-indexed beyond the 2025 figures printed in the instructions.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money
from taxora.source_registry import require_verified
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0")
MAX_FULL_2025 = Decimal("5.81")     # Maximum full amount allowed, tax years beginning 2025 (box 1(d) checked)
MAX_PARTIAL_2025 = Decimal("1.16")  # Maximum partial amount allowed, 2025 (box 1(d) not checked)


def _amt(label, value) -> Decimal:
    if value is None:
        raise refuse('Form 7205', 'n/a', f"Missing Form 7205 input: {label}.", f"Missing Form 7205 input: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def potential_per_sqft(*, energy_savings_pct, box_1d_checked) -> dict:
    """Worksheet for Form 7205, Line 1, Column (f), 2025 tax years.

    energy_savings_pct: a percentage such as 54 (54%); the worksheet rounds it to two decimals as a fraction.
    Returns the worksheet lines 2b through 5 as Decimals.
    """
    require_verified("f7205", 2025)
    require_verified("i7205", 2025)
    with localcontext(arithmetic_context()):
        if type(box_1d_checked) is not bool:
            raise refuse('Form 7205', 'n/a', "Form 7205 box 1(d) must be an explicit boolean selection.", "Form 7205 box 1(d) must be an explicit boolean selection.")
        pct = _amt("Part I line 1(c) energy savings percentage", energy_savings_pct) / 100
        if pct < Decimal("0.25") or pct > Decimal("1"):
            raise refuse('Form 7205', 'n/a', "Energy savings percentage must be from 25 through 100 percent.", "Energy savings percentage must be from 25 through 100 percent.")
        l2a = pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        l2b = l2a - Decimal("0.25")
        l2c = l2b * 2
        l2d = l2c + Decimal("0.58")
        l3 = min(l2d, Decimal("1.16"))
        if box_1d_checked:
            l4a = l2b
            l4b = l4a * 12
            l4c = l4b + Decimal("2.90")
            l4d = min(l4c, Decimal("5.81"))
            l5 = l4d
        else:
            l4c = None
            l4d = None
            l5 = l3
        return {"2b": l2b, "3": l3, "4c": l4c, "4d": l4d, "5": l5}


def building_deduction(*, energy_savings_pct, box_1d_checked, building_sqft, prior_claimed_total="0",
                       eep_cost, owner_share_pct="100", designer=False,
                       designer_allocated_amount=None) -> dict:
    """Part I and Part II for one building. Owners: column 2(k) = column 2(i) (owner share applied).
    Designers (Form 7205 Part IV): column 2(j) is the amount the building owner allocated to the designer;
    column 2(k) = the lesser of 2(i) or 2(j) (instructions, line 2 column (k)). The designer path
    does not apply the owner percentage.
    """
    with localcontext(arithmetic_context()):
        if type(designer) is not bool:
            raise refuse('Form 7205', 'n/a', "Form 7205 designer status must be an explicit boolean selection.", "Form 7205 designer status must be an explicit boolean selection.")
        sqft = _amt("Part I column 1(g) building square footage", building_sqft)
        if sqft <= 0 or sqft != sqft.to_integral_value():
            raise refuse('Form 7205', 'n/a', "Building square footage must be a positive whole number.", "Building square footage must be a positive whole number.")
        prior = _amt("Part II column 2(a) prior claimed total", prior_claimed_total)
        cost = _amt("Part II column 2(g) cost of EEP placed in service", eep_cost)
        share_pct = _amt("owner share percentage", owner_share_pct)
        if prior < 0 or cost < 0:
            raise refuse('Form 7205', 'n/a', "Prior claimed total and placed-in-service cost cannot be negative.", "Prior claimed total and placed-in-service cost cannot be negative.")
        if not designer and not Decimal("0") <= share_pct <= Decimal("100"):
            raise refuse('Form 7205', 'n/a', "Owner share percentage must be from zero through 100.", "Owner share percentage must be from zero through 100.")
        share = share_pct / 100
        ws = potential_per_sqft(energy_savings_pct=energy_savings_pct, box_1d_checked=box_1d_checked)
        col1f = ws["5"]
        col1h = col1f * sqft
        # Part II
        col2a = prior / sqft
        max_amt = MAX_FULL_2025 if box_1d_checked else MAX_PARTIAL_2025
        col2b = max_amt - col2a
        col2c = col2b >= col1f
        if col2c:
            col2d = col1h
            col2e = False
            col2f = ZERO
        else:
            col2d = ZERO
            col2e = col2b < col1f
            col2f = col2b * sqft if col2e else ZERO
        col2g = cost
        col2h = max(col2d, col2f)
        if designer:
            col2i = min(col2g, col2h).quantize(CENT, rounding=ROUND_HALF_UP)
            col2j = _amt("Part II column 2(j) designer allocated amount", designer_allocated_amount)
            if col2j < 0:
                raise refuse('Form 7205', 'n/a', "Designer allocated amount cannot be negative.", "Designer allocated amount cannot be negative.")
            col2k = min(col2i, col2j)
        else:
            if designer_allocated_amount is not None:
                raise refuse('Form 7205', 'n/a', "Designer allocation must be omitted when designer status is false.", "Designer allocation must be omitted when designer status is false.")
            col2i = (min(col2g, col2h) * share).quantize(CENT, rounding=ROUND_HALF_UP)
            col2j = None
            col2k = col2i
        line3 = col2k
        return {"1f": col1f, "1h": col1h, "2a": col2a, "2b": col2b, "2c": col2c, "2d": col2d,
                "2e": col2e, "2f": col2f, "2g": col2g, "2h": col2h, "2i": col2i, "2j": col2j,
                "2k": col2k, "line3": line3}
