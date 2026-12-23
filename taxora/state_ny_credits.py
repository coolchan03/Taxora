"""New York 2025 Form IT-213 (Empire State child credit) and the State part of Form IT-215 (earned income credit).

Sources (pinned in data/ny-2025-sources-sha256.json): IT-213 and IT-213-I, IT-215 and IT-215-I (2025).
  IT-213: $1,000 per qualifying child under 4 and $330 per child 4 through 16, less 1.65% of federal AGI (rounded down
  to $1,000) over $110,000 joint, $75,000 single/HOH/surviving spouse, $55,000 MFS. Full-year residents (IT-201 line 63).
  IT-215 lines 10-16: 30% of the federal credit, less the smaller of (State tax less resident and accumulation
  credits) and the household credit. Lines 18-26 (part-year residents): the part of line 16 above IT-203 line 42 and
  IT-203-ATT line 31, times New York resident-period AGI / federal AGI (four places, not above 1.0000).
Refused: unreviewed input, investment income over $11,950, no federal earned income credit, negative amounts, a
part-year resident computation that is not fully given.
Not built: the New York City earned income credit (Worksheet C), noncustodial credit, IT-216.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ny_it201 import STATUSES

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
        raise ValueError(f"{_P} IT-215 is not allowed with investment income over $11,950.")
    l = {"10": n("line 10", federal_eic)}
    if l["10"] == 0:
        raise ValueError(f"{_P} IT-215 requires a federal earned income credit.")
    l["12"] = whole(l["10"] * Decimal("0.30"))
    l["13"] = max(ZERO, n("Worksheet B tax", state_tax_amount) - n("Worksheet B credits", resident_and_accumulation_credits))
    l["14"] = n("line 14", household_credit_amount)
    l["15"] = min(l["13"], l["14"])
    l["16"] = max(ZERO, l["12"] - l["15"])
    if not part_year:
        return l
    if it203_line_42 is None or resident_period_agi is None or federal_agi is None:
        raise ValueError(f"{_P} IT-215 part-year needs IT-203 line 42, the resident-period AGI and federal AGI.")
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
