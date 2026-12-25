"""Form 706 Part V recapitulation (items 11, 13, 17, 24) and Part VI Section C DSUE (lines 1-10).

Source (read-only): references/federal/irs/2025/f706--2025.pdf (Rev. 8-2025):
  - Part V items 11 (sum of items 1-10), 12 (qualified conservation easement exclusion input),
    13 = 11 - 12; items 14-16 are schedule totals (inputs), 17 = 14 + 15 + 16, item 18 is the
    allowable amount (input, see instructions), 19-23 are inputs, 24 = 18 + 19 + 20 + 21 + 22 + 23.
  - Part VI Section C lines 1-10 (DSUE portable to surviving spouse): 3 = 1 + 2; 5 = line 4 / 0.40
    (zero or less = 0); 6 = 3 - 5; 8 = max(6 - 7, 0); 10 = smaller of 8 or 9.
Schedules A-O are not built; their totals are inputs. Part II line 9a/9d and line 10 feed Section C.
Exact Decimal money. Blank required inputs are refused.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 706"
ZERO = Decimal("0.00")
FORTY_PCT = Decimal("0.40")


def _amt(key, inputs):
    if key not in inputs or inputs[key] is None:
        raise refuse(FORM, 'n/a', f"Missing Form 706 item {key}; enter 0 if none.", f"Missing Form 706 item {key}; enter 0 if none.")
    return money(str(inputs[key]))


def part5(inputs: dict) -> dict:
    items_1_to_10 = sum((_amt(str(i), inputs) for i in range(1, 11)), ZERO)
    item11 = items_1_to_10
    item12 = _amt("12", inputs)
    item13 = item11 - item12
    item17 = _amt("14", inputs) + _amt("15", inputs) + _amt("16", inputs)
    item18 = _amt("18", inputs)
    item24 = item18 + sum((_amt(k, inputs) for k in ("19", "20", "21", "22", "23")), ZERO)
    return {"11": item11, "13": item13, "17": item17, "24": item24}


def dsue_portable(inputs: dict) -> dict:
    """Part VI Section C lines 1-10 (DSUE portable to surviving spouse)."""
    l1 = _amt("1", inputs)
    l2 = _amt("2", inputs)
    l3 = l1 + l2
    l4 = _amt("4", inputs)
    l5 = max(l4 / FORTY_PCT, ZERO)
    l6 = l3 - l5
    l7 = _amt("7", inputs)
    l8 = max(l6 - l7, ZERO)
    l9 = _amt("9", inputs)
    l10 = min(l8, l9)
    return {"3": l3, "5": l5, "6": l6, "8": l8, "10": l10}
