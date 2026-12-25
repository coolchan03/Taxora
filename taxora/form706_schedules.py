"""Form 706 deduction schedules J, K, L and O: line totals feeding Part V (2025). Draft.

Sources (read-only, references/federal/irs/2025, Rev. 8-2025):
  - f706sj--2025.pdf (Schedule J): line 3 = column (iv) items; 4 = Schedule(s) W; 5 = 3 + 4;
    7 = column (iii) administration items; 9 = column (iv) miscellaneous items; 10 = Schedule W;
    11 = 7 + 9 + 10; 12 = 5 + 11 -> Form 706 Part V item 14.
  - f706sk--2025.pdf (Schedule K): 4 = column (iii) debts; 5 = Schedule W; 6 = 4 + 5 -> Part V item 15;
    8 = mortgages and liens items; 9 = Schedule W; 10 = 8 + 9 -> Part V item 16.
  - f706sl--2025.pdf (Schedule L): 2 = net losses items; 3 = Schedule W; 4 = 2 + 3 -> Part V item 19;
    6 = administration items not subject to claims; 7 = Schedule W; 8 = 6 + 7 -> Part V item 20.
  - f706so--2025.pdf (Schedule O): 4 = gifts items; 5 = Schedule W; 6 = 4 + 5; 7d = 7a + 7b + 7c;
    8 = 6 - 7d -> Part V item 22.
Schedule W and attached statements are caller inputs (not inferred). Items are entered as lists of
amounts; a blank amount is refused. Exact Decimal money.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _items(name, values) -> Decimal:
    total = ZERO
    for v in values:
        if v is None:
            raise refuse('Form 706', 'n/a', f"Missing amount in {name}; enter 0 if none.", f"Missing amount in {name}; enter 0 if none.")
        total += money(str(v))
    return total


def _w(name, value) -> Decimal:
    if value is None:
        raise refuse('Form 706', 'n/a', f"Missing {name} (Schedule W total); enter 0 if none.", f"Missing {name} (Schedule W total); enter 0 if none.")
    return money(str(value))


def schedule_j(*, funeral_items, admin_items, misc_items, w_funeral="0", w_misc="0") -> dict:
    l3 = _items("Schedule J funeral items", funeral_items)
    l4 = _w("Schedule J line 4", w_funeral)
    l5 = l3 + l4
    l7 = _items("Schedule J administration items", admin_items)
    l9 = _items("Schedule J miscellaneous items", misc_items)
    l10 = _w("Schedule J line 10", w_misc)
    l11 = l7 + l9 + l10
    return {"5": l5, "7": l7, "9": l9, "11": l11, "12": l5 + l11}


def schedule_k(*, debt_items, mortgage_items, w_debts="0", w_mortgages="0") -> dict:
    l4 = _items("Schedule K debts", debt_items)
    l6 = l4 + _w("Schedule K line 5", w_debts)
    l8 = _items("Schedule K mortgages", mortgage_items)
    l10 = l8 + _w("Schedule K line 9", w_mortgages)
    return {"6": l6, "8": l8, "10": l10}


def schedule_l(*, loss_items, admin_not_claims_items, w_losses="0", w_admin="0") -> dict:
    l2 = _items("Schedule L net losses", loss_items)
    l4 = l2 + _w("Schedule L line 3", w_losses)
    l6 = _items("Schedule L administration items", admin_not_claims_items)
    l8 = l6 + _w("Schedule L line 7", w_admin)
    return {"4": l4, "6": l6, "8": l8}


def schedule_o(*, gift_items, w_gifts="0", line7a="0", line7b="0", line7c="0") -> dict:
    l4 = _items("Schedule O gifts", gift_items)
    l6 = l4 + _w("Schedule O line 5", w_gifts)
    l7d = money(str(line7a)) + money(str(line7b)) + money(str(line7c))
    return {"6": l6, "7d": l7d, "8": l6 - l7d}
