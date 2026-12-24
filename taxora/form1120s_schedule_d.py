"""Schedule D (Form 1120-S) 2025 Parts I and II: net short-term and long-term capital gain (loss).

Sources (pinned in references/federal/irs/2025): Schedule D (Form 1120-S) 2025 (f1120ssd--2025.pdf,
SHA-256 in data/irs-2025-pdf-sha256.json) and the Instructions for Schedule D (Form 1120-S) (2025)
(i1120ssd--2025.pdf):
  - lines 1a, 1b, 2, 3 and 8a, 8b, 9, 10: column (h) = column (d) less column (e), combined with
    column (g) (printed column (h) caption); lines 1a and 8a carry no column (g) (they are for
    transactions "for which you have no adjustments");
  - line 6 and line 14: the built-in gains tax attributable to short-term and long-term capital gain,
    entered in parentheses (i1120ssd, Line 23: "Short-term capital gain as short-term capital loss on
    Schedule D, line 6"; "Long-term capital gain as long-term capital loss on Schedule D, line 14");
  - line 7 combines lines 1a through 6 and goes to Schedule K line 7 or 10; line 15 combines lines 8a
    through 14 and goes to Schedule K line 8a or 10. Instructions for Form 1120-S (2025), Line 7 and
    Line 8a: enter the part "that is portfolio income (loss)"; gain or loss from the disposition of
    nondepreciable personal property used in a trade or business goes on line 10, which the
    Schedule K-1 code list names code S, "Non-portfolio capital gain (loss)".
Line 13 capital gain distributions and lines 4, 5, 11 and 12 are entered from Forms 1099-DIV, 6252
and 8824. Form 8949 detail is outside this module: give its box totals.
"""
from decimal import Decimal

from taxora.individual_payroll import guided
from taxora.money import money

ZERO = Decimal("0.00")
ROWS_ST = ("1a", "1b", "2", "3")
ROWS_LT = ("8a", "8b", "9", "10")
SINGLE_ST = ("4", "5")
SINGLE_LT = ("11", "12", "13")
KEYS = set(ROWS_ST + ROWS_LT + SINGLE_ST + SINGLE_LT) | {"6", "14", "non_portfolio_7", "non_portfolio_15"}


def _fail(line, message, fix):
    raise guided("Schedule D (Form 1120-S)", line, message, fix)


def _money(line, value):
    if isinstance(value, Decimal):
        value = str(value)
    try:
        return money(value)
    except Exception:
        _fail(line, f"Line {line} must be an amount in dollars and cents.", f"Enter line {line} as an amount.")


def _row(line, given):
    allowed = {"d", "e"} if line in ("1a", "8a") else {"d", "e", "g"}
    if type(given) is not dict or set(given) - allowed or not {"d", "e"} <= set(given):
        _fail(line, f"Line {line} needs columns {', '.join(sorted(allowed))}.",
              f"Give line {line} as {{{', '.join(sorted(allowed))}}}" + (" (no column (g) on this line)." if line in ("1a", "8a") else "."))
    d, e = _money(line, given["d"]), _money(line, given["e"])
    g = _money(line, given.get("g", "0.00"))
    if d < 0 or e < 0:
        _fail(line, f"Line {line} proceeds and cost can't be negative.", "Enter zero or more in columns (d) and (e).")
    return {"d": d, "e": e, "g": g, "h": d - e + g}


def calculate(raw, *, line23b=None):
    """raw: rows 1a/1b/2/3/8a/8b/9/10 as {d, e, g}; lines 4, 5, 6, 11-14 as amounts; non_portfolio_7 and
    non_portfolio_15, the parts of lines 7 and 15 that aren't portfolio income. line23b: page 1 line 23b
    built-in gains tax, which lines 6 and 14 can't exceed together."""
    if type(raw) is not dict or set(raw) - KEYS:
        _fail("Parts I and II", "Schedule D input has unknown keys: " + ", ".join(sorted(set(raw) - KEYS if type(raw) is dict else [])) + ".",
              "Use the line numbers " + ", ".join(sorted(KEYS)) + ".")
    lines = {}
    for line in ROWS_ST + ROWS_LT:
        if line in raw:
            lines[line] = _row(line, raw[line])
    amounts = {line: _money(line, raw.get(line, "0.00")) for line in SINGLE_ST + SINGLE_LT + ("6", "14")}
    if amounts["13"] < 0:
        _fail("13", "Capital gain distributions can't be negative.", "Enter zero or more on line 13.")
    if amounts["4"] < 0 or amounts["11"] < 0:
        _fail("4", "Installment sale gain from Form 6252 can't be negative.", "Enter zero or more on lines 4 and 11.")
    for line in ("6", "14"):
        if amounts[line] < 0:
            _fail(line, f"Enter the line {line} tax as a positive amount; it is subtracted.", f"Enter line {line} as zero or more.")
    tax = amounts["6"] + amounts["14"]
    if tax and line23b is None:
        _fail("6", "Lines 6 and 14 come from the built-in gains tax on page 1 line 23b.",
              "Give the built-in gains inputs on page 1, or enter zero on lines 6 and 14.")
    if line23b is not None and tax > money(str(line23b)):
        _fail("6", f"Lines 6 and 14 ({tax}) are more than the built-in gains tax on line 23b ({line23b}).",
              "Enter only the part of the line 23b tax that is attributable to capital gains.")
    line7 = sum((lines[l]["h"] for l in ROWS_ST if l in lines), ZERO) + amounts["4"] + amounts["5"] - amounts["6"]
    line15 = (sum((lines[l]["h"] for l in ROWS_LT if l in lines), ZERO) + amounts["11"] + amounts["12"]
              + amounts["13"] - amounts["14"])
    np7 = _money("7", raw.get("non_portfolio_7", "0.00"))
    np15 = _money("15", raw.get("non_portfolio_15", "0.00"))
    for total, part, line in ((line7, np7, "7"), (line15, np15, "15")):
        if abs(part) > abs(total) or (part != 0 and (part > 0) != (total > 0)):
            _fail(line, f"The non-portfolio part of line {line} ({part}) can't be more than line {line} ({total}) "
                  "or have the other sign.", "Enter only the part of the line that isn't portfolio income.")
    return {"lines": lines, "amounts": amounts, "7": line7, "15": line15,
            "schedule_k": {"7": line7 - np7, "8a": line15 - np15, "10_code_S": np7 + np15},
            "source": "2025 Schedule D (Form 1120-S) Parts I-II; i1120ssd (2025); i1120s (2025) lines 7, 8a, 10"}
