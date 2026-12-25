"""New York 2025 Form IT-213 (Empire State child credit) and Form IT-215 (State and New York City earned income credit).

Sources (pinned in data/ny-2025-sources-sha256.json): IT-213 and IT-213-I, IT-215 and IT-215-I (2025).
  IT-213: $1,000 per qualifying child under 4 and $330 per child 4 through 16, less 1.65% of federal AGI (rounded down
  to $1,000) over $110,000 joint, $75,000 single/HOH/surviving spouse, $55,000 MFS. Full-year residents (IT-201 line 63).
  IT-215 lines 10-16: 30% of the federal credit, less the smaller of (State tax less resident and accumulation
  credits) and the household credit. Lines 18-26 (part-year residents): the part of line 16 above IT-203 line 42 and
  IT-203-ATT line 31, times New York resident-period AGI / federal AGI (four places, not above 1.0000).
  City credit (IT-215 line 27, Worksheet C): the federal credit x .30 to .10 by New York AGI (rate table and worksheet in
  IT-215-I); part-year City residents take the resident-period share of New York AGI (four places, not above 1).
Refused: unreviewed input, investment income over $11,950, no federal earned income credit, negative amounts, a
part-year resident computation that is not fully given.
Not built: the noncustodial parent credit. The child care credit is state_ny_it216.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, ratio, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES
from .diagnostics import refuse

_P = "New York"
_THRESHOLD = {"mfj": 110000, "single": 75000, "hoh": 75000, "widowed": 75000, "mfs": 55000}


def empire_state_child_credit(*, filing_status, federal_agi, children_under_4=0, children_4_to_16=0, reviewed=False):
    require_state_package("NY")
    gate_inputs(_P + " IT-213", reviewed, False)
    status(_P + " IT-213", filing_status, STATUSES)
    young = count(_P + " IT-213", "line 1", children_under_4)
    older = count(_P + " IT-213", "line 3", children_4_to_16)
    agi = signed(federal_agi)
    l = {"2": Decimal(1000 * young), "4": Decimal(330 * older)}
    l["5"] = l["2"] + l["4"]
    l["6"] = Decimal(int(agi) // 1000 * 1000) if agi > 0 else ZERO
    l["7"] = max(ZERO, l["6"] - _THRESHOLD[filing_status])
    l["8"] = whole(l["7"] * Decimal("0.0165"))
    l["9"] = max(ZERO, l["5"] - l["8"])
    return l


def it215_state(*, federal_eic, investment_income, state_tax_amount, household_credit_amount="0",
                resident_and_accumulation_credits="0", part_year=False, it203_line_42=None, it203_att_line_31="0",
                resident_period_agi=None, federal_agi=None, reviewed=False):
    require_state_package("NY")
    gate_inputs(_P + " IT-215", reviewed, False)
    n = lambda label, v: nonneg(_P + " IT-215", label, v)
    if n("line 2 investment income", investment_income) > 11950:
        raise refuse('State NY Credits', 'n/a', f"{_P} IT-215 is not allowed with investment income over $11,950.", f"{_P} IT-215 is not allowed with investment income over $11,950.")
    l = {"10": n("line 10", federal_eic)}
    if l["10"] == 0:
        raise refuse('State NY Credits', 'n/a', f"{_P} IT-215 requires a federal earned income credit.", f"{_P} IT-215 requires a federal earned income credit.")
    l["12"] = whole(l["10"] * Decimal("0.30"))
    l["13"] = max(ZERO, n("Worksheet B tax", state_tax_amount) - n("Worksheet B credits", resident_and_accumulation_credits))
    l["14"] = n("line 14", household_credit_amount)
    l["15"] = min(l["13"], l["14"])
    l["16"] = max(ZERO, l["12"] - l["15"])
    if not part_year:
        return l
    if it203_line_42 is None or resident_period_agi is None or federal_agi is None:
        raise refuse('State NY Credits', '42', f"{_P} IT-215 part-year needs IT-203 line 42, the resident-period AGI and federal AGI.", f"{_P} IT-215 part-year needs IT-203 line 42, the resident-period AGI and federal AGI.")
    l["19"] = n("line 19", it203_line_42)
    l["20"] = max(ZERO, l["16"] - l["19"])
    l["21"] = n("line 21", it203_att_line_31)
    l["22"] = max(ZERO, l["20"] - l["21"])
    l["23"], l["24"] = signed(resident_period_agi), signed(federal_agi)
    ratio = ZERO
    if l["23"] > 0:
        ratio = Decimal(1) if l["24"] <= 0 else min(Decimal(1), (l["23"] / l["24"]).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP))
    l["25"] = ratio
    l["26"] = whole(l["22"] * ratio)
    return l


def nyc_eic_rate(ny_agi):
    require_state_package("NY")
    agi = signed(ny_agi)
    for low, high, rate in ((5000, 7500, "0.30"), (15000, 17500, "0.25"), (20000, 22500, "0.20"), (40000, 42500, "0.15")):
        if low <= agi < high:                    # worksheet lines 2-6
            return Decimal(rate) - ((agi - (low - 1)) * Decimal("0.00002")).quantize(Decimal("0.0001"),
                                                                                    rounding=ROUND_HALF_UP)
    return Decimal(next((rate for top, rate in ((5000, "0.30"), (15000, "0.25"), (20000, "0.20"), (40000, "0.15"))
                         if agi < top), "0.10"))


def nyc_earned_income_credit(*, federal_eic, ny_agi, resident_period_ny_agi=None, reviewed=False):
    """IT-215 line 27. Give the resident-period New York AGI (IT-360.1 line 20, column B) for a part-year City resident."""
    require_state_package("NY")
    gate_inputs(_P + " IT-215", reviewed, False)
    l = {"10": nonneg(_P + " IT-215", "line 10", federal_eic), "rate": nyc_eic_rate(ny_agi)}
    l["27"] = whole(l["10"] * l["rate"])
    if resident_period_ny_agi is not None:
        l["28a"], l["28b"] = signed(ny_agi), signed(resident_period_ny_agi)
        l["27"] = whole(l["27"] * ratio(l["28b"], l["28a"], cap=True))
    return l
