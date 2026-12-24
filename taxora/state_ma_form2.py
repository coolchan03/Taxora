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
  Schedule B (2025 Form 2 Schedule B): 4 = 1 to 3; 8 = 5 + 6 + 7a + 7b; 9 = 4 - 8; 11 = 9 - 10; 15a = 12 to 14;
  15c = 15a - 15b, not below zero; 17 = 15c - 16; 21a = 17 - 18 - 19 - 20; 21c = 21a - 21b; with a loss on 21c:
  22 = the smaller of line 11, the loss and $2,000, 23 = 21c + 22, 25 = 23 + 24 (line 41 when a loss), 30 = 0;
  otherwise 26 = 21c, 28 = 26 - 27, 30 = 28 - 29; 31 = 11; 32 = 22; 33 = 31 - 32; 35 = 33 - 34 (at most $2,000);
  36 = 30 + 35, not below zero; 37c = 37a + 37b; 38 = 36 - 37c, not below zero; 39 = the smaller of 38 and 11
  (Form 2 line 14); 40 = 38 - 39 (Form 2 line 23).
Readings: whole dollars; line 47 not below zero (credits remaining with the fiduciary cannot make the tax negative).
Refused: unreviewed input; the optional 5.85% rate; a line 30 worksheet 12% amount above line 29; credits passed
  through (45) above total credits (44); line 59 above line 58; unknown lines.
Entered, not computed: Schedule B lines 24, 27, 29 and 34 (from Schedule D and the worksheets), Schedule H,
  Schedules D, D-IS, E, IDD (the income distribution deductions), the nonresident/charitable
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


SB_ENTERED = ("1", "2", "3", "5", "6", "7a", "7b", "10", "12", "13", "14", "15b", "16", "18", "19", "20", "21b",
              "24", "27", "29", "34", "37a", "37b")
SB_LOSSES = ("18", "19", "20")


def schedule_b(*, lines):
    """Form 2 Schedule B. Enter losses (18-20, 24, 27, 34) as positive amounts; 24, 27, 29 and 34 come from Schedule D
    and the worksheets in the instructions."""
    require_state_package("MA")
    given = dict(lines)
    extra = set(given) - set(SB_ENTERED)
    if extra:
        raise ValueError(f"{_P} Schedule B: unknown lines {sorted(extra)}.")
    b = {}
    for k in SB_ENTERED:
        v = given.get(k)
        b[k] = nonneg(_P, f"Schedule B line {k}", "0" if v in (None, "") else str(v))
    b["4"] = b["1"] + b["2"] + b["3"]
    b["8"] = b["5"] + b["6"] + b["7a"] + b["7b"]
    b["9"] = b["4"] - b["8"]
    b["11"] = b["9"] - b["10"]
    b["15a"] = b["12"] + b["13"] + b["14"]
    b["15c"] = max(b["15a"] - b["15b"], ZERO)
    b["17"] = b["15c"] - b["16"]
    b["21a"] = b["17"] - b["18"] - b["19"] - b["20"]
    b["21c"] = b["21a"] - b["21b"]
    if b["21c"] < 0:
        b["22"] = min(max(b["11"], ZERO), -b["21c"], Decimal(2000))
        b["23"] = b["21c"] + b["22"]
        b["25"] = b["23"] + b["24"]
        if b["25"] > 0:
            raise ValueError(f"{_P} Schedule B: line 24 can't be more than the short-term loss left on line 23.")
        b["26"] = b["28"] = b["30"] = ZERO
        for k in ("27", "29"):
            if b[k]:
                raise ValueError(f"{_P} Schedule B line {k} is omitted when line 21c is a loss.")
    else:
        b["22"] = b["23"] = b["25"] = ZERO
        if b["24"]:
            raise ValueError(f"{_P} Schedule B line 24 is only for a short-term loss on line 21c.")
        b["26"] = b["21c"]
        b["28"] = b["26"] - b["27"]
        if b["29"] and not (b["13"] > 0 and b["28"] > 0):
            raise ValueError(f"{_P} Schedule B line 29 needs amounts on lines 13 and 28.")
        b["30"] = max(b["28"] - b["29"], ZERO)
    b["31"] = b["11"]
    b["32"] = b["22"]
    b["33"] = b["31"] - b["32"]
    if b["34"] > Decimal(2000):
        raise ValueError(f"{_P} Schedule B line 34 is not more than $2,000.")
    b["35"] = b["33"] - b["34"]
    b["36"] = max(b["30"] + b["35"], ZERO)
    b["37c"] = b["37a"] + b["37b"]
    b["38"] = max(b["36"] - b["37c"], ZERO)
    b["39"] = b["11"] if b["38"] >= b["11"] else b["38"]
    b["40"] = max(b["38"] - b["39"], ZERO)
    b["41"] = -b["25"] if b["25"] < 0 else ZERO
    return b


def compute_form2(*, lines=None, schedule_b_lines=None, part_a_12_percent_net="0", optional_rate=False, reviewed=False):
    """lines: the entered lines above. part_a_12_percent_net: line 30 worksheet line 7 (net Part A 12% gain taxable to
    the fiduciary), only with collectibles."""
    require_state_package("MA")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if optional_rate:
        raise ValueError(f"{_P}: the optional 5.85% rate is not built.")
    given = dict(lines or {})
    if schedule_b_lines is not None:
        if "14" in given or "23" in given:
            raise ValueError(f"{_P}: lines 14 and 23 come from Schedule B when it is given.")
        sb = schedule_b(lines=schedule_b_lines)
        given["14"], given["23"] = str(sb["39"]), str(sb["40"])
    extra = set(given) - set(ENTERED)
    if extra:
        raise ValueError(f"{_P}: unknown lines {sorted(extra)}.")
    out = {f"B{k}": v for k, v in sb.items()} if schedule_b_lines is not None else {}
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
