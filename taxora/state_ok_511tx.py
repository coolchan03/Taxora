"""Oklahoma 2025 Form 511-TX, credit for tax paid to another state (one form for each state).

Source (pinned in data/ok-2025-sources-sha256.json): 511-TX-2025.pdf (the form and its page 2 instructions).
  1 = income for personal services taxed by the other state and by Oklahoma (a part-year resident: only what is in the
  Oklahoma Amount column); 2 = Oklahoma AGI (Form 511 line 7, 511-NR line 6); 3 = 1 / 2, at most 100%; 4 = the Oklahoma
  income tax (Form 511 line 14, 511-NR line 18); 5 = 4 x 3; 6 = the other state's tax on the line 1 income: line 1 /
  the other state's total income x its total tax (not withholding); 7 = the smaller of 5 and 6, to Form 511 line 16 or
  511-NR line 19 (all states together).
Readings: line 3 kept to two decimals of a percent like the 511's other percentages; lines 5 and 6 in whole dollars.
  Both line 6 examples in the instructions come out (Bill $137, Beth $566).
Refused: a nonresident (no credit); a claim with no other-state total income.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, whole
from taxora._state_sheet import ratio
from taxora.release_scope import require_state_package

_P = "Oklahoma Form 511-TX"


def compute_511tx(*, oklahoma_agi, oklahoma_tax, states, nonresident=False):
    """states: [{"state", "personal_services", "other_state_income", "other_state_tax"}, ...] (or rows in that order, as the
    state screen gives them), one Form 511-TX each."""
    require_state_package("OK")
    if nonresident:
        raise ValueError(f"{_P}: a nonresident does not qualify for this credit.")
    agi, tax = Decimal(oklahoma_agi), Decimal(oklahoma_tax)
    forms, total = [], ZERO
    keys = ("state", "personal_services", "other_state_income", "other_state_tax")
    for row in states:
        row = dict(row) if isinstance(row, dict) else dict(zip(keys, row))
        unknown = set(row) - {"state", "personal_services", "other_state_income", "other_state_tax"}
        if unknown:
            raise ValueError(f"{_P}: unknown entries {', '.join(sorted(unknown))}.")
        name = str(row.get("state") or "").strip()
        f = {"state": name, "1": nonneg(_P, "line 1", str(row.get("personal_services") or "0"))}
        income = nonneg(_P, "other state's total income", str(row.get("other_state_income") or "0"))
        other_tax = nonneg(_P, "other state's total tax", str(row.get("other_state_tax") or "0"))
        if f["1"] and not income:
            raise ValueError(f"{_P} line 6 ({name or 'other state'}): enter the other state's total income.")
        if f["1"] > income:
            raise ValueError(f"{_P} line 1 ({name or 'other state'}) cannot be more than the other state's total income.")
        f["2"], f["4"] = agi, tax
        f["3"] = ratio(f["1"], agi, 4) * 100
        f["5"] = whole(tax * f["3"] / 100)
        f["6"] = whole(f["1"] * other_tax / income) if income else ZERO
        f["7"] = min(f["5"], f["6"])
        forms.append(f)
        total += f["7"]
    if total > tax:
        raise ValueError(f"{_P}: the credits together cannot be more than the Oklahoma tax.")
    return {"forms": forms, "total": total}
