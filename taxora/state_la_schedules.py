"""Louisiana IT-540 credit schedules C, F, I and J roll-up into the IT-540 lines (state item 3 draft).

Source: references/state-local/US-LA/2025/IT540WEB-BC-2025-F.pdf printed totals:
- Schedule C line 6 = add lines 1B and 2 through 5; enter on IT-540 line 12 (nonrefundable priority 1).
- Schedule F line 9 = add lines 1 through 8; enter on IT-540 line 17 (other refundable priority 2).
- Schedule I line 6 = add lines 1 through 5; enter on IT-540 line 26 (refundable priority 4).
- Schedule J line 16 = add lines 2 through 15; enter on IT-540 line 21 (nonrefundable priority 3).
Credit amounts are explicit inputs (the schedules' credit computations are not built). Negative amounts are refused.
"""
from decimal import Decimal
from taxora.money import money


class LaScheduleError(ValueError):
    pass


def _sum(name, values):
    total = Decimal("0")
    for key, v in values.items():
        amt = money(v)
        if amt < 0:
            raise LaScheduleError(f"{name} line {key} cannot be negative.")
        total += amt
    return total


def rollup(*, schedule_c=None, schedule_f=None, schedule_i=None, schedule_j=None) -> dict:
    """Each argument is a dict of printed line keys to amounts. Returns IT-540 lines 12, 17, 21, 26."""
    c = schedule_c or {}
    f = schedule_f or {}
    i = schedule_i or {}
    j = schedule_j or {}
    c_keys = {k: v for k, v in c.items() if k in ("1B", "2", "3", "4", "5")}
    f_keys = {k: v for k, v in f.items() if k in ("1", "2", "3", "4", "5", "6", "7", "8")}
    i_keys = {k: v for k, v in i.items() if k in ("1", "2", "3", "4", "5")}
    j_keys = {k: v for k, v in j.items() if k in tuple(str(n) for n in range(2, 16))}
    for name, given, used in (("Schedule C", c, c_keys), ("Schedule F", f, f_keys),
                              ("Schedule I", i, i_keys), ("Schedule J", j, j_keys)):
        extra = set(given) - set(used)
        if extra:
            raise LaScheduleError(f"{name} has lines outside the printed total: {sorted(extra)}")
    return {"it540_line12": f"{_sum('Schedule C', c_keys):.2f}",
            "it540_line17": f"{_sum('Schedule F', f_keys):.2f}",
            "it540_line21": f"{_sum('Schedule J', j_keys):.2f}",
            "it540_line26": f"{_sum('Schedule I', i_keys):.2f}"}
