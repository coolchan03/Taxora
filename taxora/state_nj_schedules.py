"""New Jersey 2025 schedules shared by Forms NJ-1040, NJ-1040NR and NJ-1041.

Sources (pinned in data/nj-2025-sources-sha256.json): resbus1, resbus2, nonresbus1, nonresbus2, schedulenjcoj, schedulenjdop-wcc (each -2025.pdf).
  NJ-BUS-1: the net result of each business category; NJ-BUS-2: 9 = regular income 7 - alternative income 8 (losses and the carryforward netted,
  not below 0), 11 = 50%, 12 = the loss carried to 2026. NJ-DOP: 4 = 1 + 2 + 3. NJ-WWC: 3 = $675 or line 1, 5 = line 3 x the share of the care.
NJ-DOP line 4 is floored at zero, as the form says.
Refused: unknown lines, negative amounts where the form takes none, a share above 100%.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, whole
from taxora.release_scope import require_state_package


def business_schedules(prefix, amounts):
    """Lines 1-4 = the four categories in the order of the form (losses allowed), 5 = the 2024 loss carryforward."""
    require_state_package("NJ")
    x = Sheet(prefix + " Schedule NJ-BUS-1", "x").typed(amounts, "5", "1 2 3 4", label="line")
    w = Sheet(prefix + " Schedule NJ-BUS-2", "w")
    if any(x(n) < 0 for n in "1234") or x("5"):
        for n in "1234":
            w[f"w{n}a"], w[f"w{n}b"] = max(x(n), ZERO), x(n)
        w["w5b"] = x("5")
        w["w7"] = w.total("6a", "1a 2a 3a 4a")
        w["w8"] = max(w.total("6b", "1b 2b 3b 4b -5b"), ZERO)
        w.total("9", "7 -8", least=0)
        w["w11"], w["w12"] = whole(w["w9"] / 2), max(-w["w6b"], ZERO)
    return {**x, **w}


def dispositions(prefix, amounts):
    """Schedule NJ-DOP: 1 = net of the sales listed, 2 = capital gain distributions, 3 = other net gains."""
    require_state_package("NJ")
    s = Sheet(prefix + " Schedule NJ-DOP").typed(amounts, "2", "1 3", label="line")
    s.total("4", "1 2 3", least=0)  # Schedule NJ-DOP line 4: if a loss, enter zero
    return dict(s)


def caregiver_credit(prefix, amounts):
    """Schedule NJ-WWC: 1 = federal disability compensation, 4 = share of the care expenses in percent (100 when left out)."""
    require_state_package("NJ")
    s = Sheet(prefix + " Schedule NJ-WWC").typed(amounts, "1 4", label="line")
    share = s("4") or Decimal(100)
    if share > 100:
        raise ValueError(f"{prefix} Schedule NJ-WWC line 4 is at most 100 percent.")
    s["3"] = min(s("1"), Decimal(675))
    s["5"] = whole(s["3"] * share / 100)
    return dict(s)
