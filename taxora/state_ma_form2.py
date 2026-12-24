"""Massachusetts 2025 Form 2, fiduciary income tax return, lines 1-61.

Sources (pinned in data/ma-2025-sources-sha256.json): 2025 Form 2 (the return), 2025 Form 2 instructions (with the
2025 tax table at the 5.0% rate and the line 30 worksheet) and 2025 Schedule 4% Surtax.
  Part B: 7 = 1 to 6; 9 = 7 - 8; 11 = 9 - 10, not below zero; 13 = 11 - 12, not below zero.
  Part A interest and dividends: 16 = 14 + 15; 18 = 16 - 17, not below zero; 20 = 18 - 19, not below zero;
  21 = 13 + 20; 22 = the tax table to $24,000 (the Form 1 table: 5% of the middle of each $50 row, $1 from $10 to $50,
  zero under $10), 5% above.
  Part A capital gains: 25 = 23 + 24; 27 = 25 - 26 and 29 = 27 - 28, not below zero; 30 = 8.5% of line 29, or, with
  collectibles (the line 30 worksheet), 12% of the net Part A 12% gain (worksheet line 7) plus 8.5% of the rest.
  Part C: 33 = 31 + 32; 35 = 33 - 34 and 37 = 35 - 36, not below zero; 38 = 5% of 37.
  41a = 22 + 30 + 38 + 39 + 40; 41b = Schedule 4% Surtax (4% of lines 21 + 29 + 37 over $1,083,150); 41 = 41a + 41b;
  44 = 42 + 43; 46 = 44 - 45; 47 = 41 - 46; 49 = 47 + 48; 57 = 50 to 56; 58 = 57 - 49; 60 = 58 - 59; 61 = 49 - 57.
Readings: whole dollars; line 47 not below zero (credits remaining with the fiduciary cannot make the tax negative).
Refused: unreviewed input; the optional 5.85% rate; a line 30 worksheet 12% amount above line 29; credits passed
  through (45) above total credits (44); line 59 above line 58; unknown lines.
Entered, not computed: Schedules B, D, D-IS, E, IDD (the income distribution deductions), the nonresident/charitable
  deductions, decedents' deductions, Schedules CRS, OJC, CMS, payments. Not built: Schedule 2K-1, printing and a screen.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ma_form1 import tax_on_5_percent_income
from taxora.state_ma_schedules import surtax

_P = "Massachusetts Form 2"
SIGNED = ("3", "4")
ENTERED = ("1", "2", "3", "4", "5", "6", "8", "10", "12", "14", "15", "17", "19", "23", "24", "26", "28",
           "31", "32", "34", "36", "39", "40", "42", "43", "45", "48", "50", "51", "52", "53", "54", "55", "56", "59")


def compute_form2(*, lines=None, part_a_12_percent_net="0", optional_rate=False, reviewed=False):
    """lines: the entered lines above. part_a_12_percent_net: line 30 worksheet line 7 (net Part A 12% gain taxable to
    the fiduciary), only with collectibles."""
    require_state_package("MA")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if optional_rate:
        raise ValueError(f"{_P}: the optional 5.85% rate is not built.")
    given = dict(lines or {})
    extra = set(given) - set(ENTERED)
    if extra:
        raise ValueError(f"{_P}: unknown lines {sorted(extra)}.")
    out = {}
    for k in ENTERED:
        v = given.get(k)
        v = "0" if v in (None, "") else str(v)
        out[k] = signed(v) if k in SIGNED else nonneg(_P, f"line {k}", v)
    out["7"] = sum((out[k] for k in ("1", "2", "3", "4", "5", "6")), ZERO)
    out["9"] = out["7"] - out["8"]
    out["11"] = max(out["9"] - out["10"], ZERO)
    out["13"] = max(out["11"] - out["12"], ZERO)
    out["16"] = out["14"] + out["15"]
    out["18"] = max(out["16"] - out["17"], ZERO)
    out["20"] = max(out["18"] - out["19"], ZERO)
    out["21"] = out["13"] + out["20"]
    out["22"] = tax_on_5_percent_income(str(out["21"]))
    out["25"] = out["23"] + out["24"]
    out["27"] = max(out["25"] - out["26"], ZERO)
    out["29"] = max(out["27"] - out["28"], ZERO)
    twelve = nonneg(_P, "line 30 worksheet line 7", "0" if part_a_12_percent_net in (None, "") else str(part_a_12_percent_net))
    if twelve > out["29"]:
        raise ValueError(f"{_P}: the Part A 12% gain cannot be more than line 29.")
    out["30_12"] = whole(twelve * Decimal("0.12"))
    out["30_85"] = whole((out["29"] - twelve) * Decimal("0.085"))
    out["30"] = out["30_12"] + out["30_85"] if twelve else whole(out["29"] * Decimal("0.085"))
    out["33"] = out["31"] + out["32"]
    out["35"] = max(out["33"] - out["34"], ZERO)
    out["37"] = max(out["35"] - out["36"], ZERO)
    out["38"] = whole(out["37"] * Decimal("0.05"))
    out["41a"] = out["22"] + out["30"] + out["38"] + out["39"] + out["40"]
    s = surtax(out["21"], out["29"], out["37"])
    out["41b"] = s["7"] if s else ZERO
    out["41"] = out["41a"] + out["41b"]
    out["44"] = out["42"] + out["43"]
    if out["45"] > out["44"]:
        raise ValueError(f"{_P}: credits passed through to beneficiaries cannot be more than total credits.")
    out["46"] = out["44"] - out["45"]
    out["47"] = max(out["41"] - out["46"], ZERO)
    out["49"] = out["47"] + out["48"]
    out["57"] = sum((out[k] for k in ("50", "51", "52", "53", "54", "55", "56")), ZERO)
    out["58"] = max(out["57"] - out["49"], ZERO)
    if out["59"] > out["58"]:
        raise ValueError(f"{_P} line 59 cannot be more than the overpayment on line 58.")
    out["60"] = out["58"] - out["59"]
    out["61"] = max(out["49"] - out["57"], ZERO)
    return out
