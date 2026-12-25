"""Form 7203 Part I shareholder stock basis roll-forward (lines 1-15). ROUGH DRAFT.

Source (read-only): references/federal/irs/2025/f7203--2025.pdf (Form 7203, Rev. December 2022,
sha256 e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d). Lines used:
  line 4 = 3a..3m; line 5 = 1 + 2 + 4; line 6 distributions (excluding dividend distributions);
  line 7 = 5 - 6, zero or less enters -0- and skips 8-14; line 9 = 8a + 8b + 8c;
  line 10 = 7 - 9 (zero or less enters -0-); line 14 = 11 + 12 + 13; line 15 = 10 - 14 (zero or less = -0-).
  Form note: if line 6 exceeds line 5, the excess is a capital gain on Form 8949 and Schedule D.

Scope: stock basis only. Part II debt basis and Part III line 47 loss ordering (lines 35-47) are
not built; the allowable loss on line 11 must be supplied by the caller and is not computed here.
Exact Decimal money. Blank required inputs are refused, never zeroed.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 7203"
ZERO = Decimal("0.00")
INCREASE_LINES = ("3a", "3b", "3c", "3d", "3e", "3f", "3g", "3h", "3i", "3j", "3k", "3l", "3m")
NONDEDUCTIBLE_LINES = ("8a", "8b", "8c")


def _req(key, inputs):
    if key not in inputs or inputs[key] is None:
        raise refuse(FORM, 'see message', f"Missing {FORM} input: line {key}; enter 0 if none.", f"Missing {FORM} input: line {key}; enter 0 if none.")
    return money(str(inputs[key]))


def stock_basis(inputs: dict) -> dict:
    """Return Part I lines 4 through 15 plus the excess distribution (gain) on line 6 over line 5."""
    beginning = _req("1", inputs)
    contributions = _req("2", inputs)
    increases = sum((_req(k, inputs) for k in INCREASE_LINES), ZERO)
    l4 = increases
    l5 = beginning + contributions + l4
    l6 = _req("6", inputs)
    if l6 < ZERO:
        raise refuse(FORM, '6', "Form 7203 line 6 distributions must not be negative.", "Form 7203 line 6 distributions must not be negative.")
    l7_raw = l5 - l6
    gain_on_distribution = max(ZERO, l6 - l5)
    if l7_raw <= ZERO:
        return {"4": l4, "5": l5, "6": l6, "7": ZERO, "9": ZERO, "10": ZERO,
                "11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO,
                "gain_on_distribution": gain_on_distribution}
    l9 = sum((_req(k, inputs) for k in NONDEDUCTIBLE_LINES), ZERO)
    l10 = max(ZERO, l7_raw - l9)
    if l10 == ZERO:
        return {"4": l4, "5": l5, "6": l6, "7": l7_raw, "9": l9, "10": ZERO,
                "11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO,
                "gain_on_distribution": gain_on_distribution}
    l11 = _req("11", inputs)
    l12 = _req("12", inputs)
    l13 = _req("13", inputs)
    l14 = l11 + l12 + l13
    l15 = max(ZERO, l10 - l14)
    return {"4": l4, "5": l5, "6": l6, "7": l7_raw, "9": l9, "10": l10,
            "11": l11, "12": l12, "13": l13, "14": l14, "15": l15,
            "gain_on_distribution": gain_on_distribution}
